import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any, Optional

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SEED_FILE = DATA_DIR / "products_seed.json"
PRODUCTS_FILE = DATA_DIR / "products.json"
SEARCH_HISTORY_FILE = DATA_DIR / "search_history.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
FALLBACK_VECTOR_SIZE = 384
ENABLE_TRANSFORMER = os.getenv("ENABLE_TRANSFORMER_MODEL", "0") == "1"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("outfit-ai")


class ProductCreate(BaseModel):
    name: str = Field(min_length=2)
    description: str = Field(min_length=5)
    category: str = Field(min_length=2)
    price: float = Field(gt=0)
    image_filename: str = Field(min_length=3)
    availability: bool = True


class RecommendRequest(BaseModel):
    prompt: str = Field(min_length=2)
    top_k: int = Field(default=5, ge=1, le=20)
    category: Optional[str] = None
    only_available: bool = True


class SemanticSearchService:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self.encoder = self._load_encoder()
        self.products: list[dict[str, Any]] = []
        self.product_vectors = np.empty((0, FALLBACK_VECTOR_SIZE), dtype=np.float32)

    def _load_encoder(self):
        if not ENABLE_TRANSFORMER:
            logger.info("Transformer model disabled; using fallback embeddings.")
            return None
        try:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", self.model_name)
            # Avoid long startup stalls when model files are not cached locally.
            return SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
        except Exception as exc:
            logger.warning("Embedding model load failed (%s); using fallback embeddings.", exc)
            return None

    def normalize(self, text: str) -> str:
        return re.sub(r"\s+", " ", text.strip().lower())

    def _fallback_embed_one(self, text: str) -> np.ndarray:
        vec = np.zeros(FALLBACK_VECTOR_SIZE, dtype=np.float32)
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            vec[hash(token) % FALLBACK_VECTOR_SIZE] += 1.0
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        if self.encoder is not None:
            emb = self.encoder.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
            return np.asarray(emb, dtype=np.float32)
        return np.vstack([self._fallback_embed_one(t) for t in texts]).astype(np.float32)

    def build_index(self, products: list[dict[str, Any]]) -> None:
        self.products = products
        corpus = [
            f"{p['name']}. {p['description']}. Category: {p['category']}. Price: {p['price']}"
            for p in products
        ]
        self.product_vectors = (
            self.embed_texts(corpus)
            if corpus
            else np.empty((0, FALLBACK_VECTOR_SIZE), dtype=np.float32)
        )

    def recommend(
        self,
        prompt: str,
        top_k: int = 5,
        category: Optional[str] = None,
        only_available: bool = True,
    ) -> tuple[list[dict[str, Any]], str, float]:
        if not self.products:
            return [], self.normalize(prompt), 0.0

        started = time.perf_counter()
        normalized_query = self.normalize(prompt)
        query_vec = self.embed_texts([normalized_query])[0]

        dot = np.dot(self.product_vectors, query_vec)
        product_norm = np.linalg.norm(self.product_vectors, axis=1)
        query_norm = np.linalg.norm(query_vec)
        sims = dot / (product_norm * query_norm + 1e-12)

        ranked: list[dict[str, Any]] = []
        for idx, score in enumerate(sims.tolist()):
            p = self.products[idx]
            if only_available and not p.get("availability", True):
                continue
            if category and p.get("category", "").lower() != category.lower():
                continue
            ranked.append(
                {
                    "id": p["id"],
                    "name": p["name"],
                    "description": p["description"],
                    "category": p["category"],
                    "price": p["price"],
                    "availability": p.get("availability", True),
                    "image_url": f"/static/images/{p['image_filename']}",
                    "similarity_score": round(float(score), 4),
                }
            )

        ranked.sort(key=lambda item: item["similarity_score"], reverse=True)
        latency_ms = (time.perf_counter() - started) * 1000.0
        return ranked[:top_k], normalized_query, latency_ms


def load_catalog() -> list[dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if PRODUCTS_FILE.exists():
        return json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))
    products = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    PRODUCTS_FILE.write_text(json.dumps(products, indent=2), encoding="utf-8")
    return products


def save_catalog(products: list[dict[str, Any]]) -> None:
    PRODUCTS_FILE.write_text(json.dumps(products, indent=2), encoding="utf-8")


def append_search_history(item: dict[str, Any]) -> None:
    with SEARCH_HISTORY_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(item) + "\n")


app = FastAPI(title="AI Outfit Recommendation Platform", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
search = SemanticSearchService(MODEL_NAME)


@app.on_event("startup")
def startup() -> None:
    products = load_catalog()
    search.build_index(products)
    logger.info("Indexed %d products", len(products))


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/cart", response_class=HTMLResponse)
def cart(request: Request):
    return templates.TemplateResponse("cart.html", {"request": request})


@app.get("/products")
def get_products():
    return search.products


@app.get("/products/{product_id}")
def get_product(product_id: int):
    for p in search.products:
        if p["id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Product not found")


@app.post("/products")
def add_product(payload: ProductCreate):
    products = list(search.products)
    new_id = max((p["id"] for p in products), default=0) + 1
    product = {"id": new_id, **payload.model_dump()}
    products.append(product)
    save_catalog(products)
    search.build_index(products)
    return product


@app.post("/products/recommend")
def recommend(payload: RecommendRequest):
    results, normalized_query, latency_ms = search.recommend(
        prompt=payload.prompt,
        top_k=payload.top_k,
        category=payload.category,
        only_available=payload.only_available,
    )
    history_item = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "query": payload.prompt,
        "normalized_query": normalized_query,
        "model_version": search.model_name,
        "latency_ms": round(latency_ms, 3),
        "similarity_scores": [r["similarity_score"] for r in results],
    }
    append_search_history(history_item)
    logger.info(
        "query=%s model=%s latency_ms=%.3f scores=%s",
        payload.prompt,
        search.model_name,
        latency_ms,
        history_item["similarity_scores"],
    )
    return {
        "query": payload.prompt,
        "normalized_query": normalized_query,
        "model_version": search.model_name,
        "latency_ms": round(latency_ms, 3),
        "results": results,
    }
