# AI-Powered Outfit Recommendation Platform

Local FastAPI app for outfit discovery using semantic search over a product catalog.

## Features
- Product APIs: `GET /products`, `GET /products/{id}`, `POST /products`
- AI recommendation API: `POST /products/recommend`
- Semantic search with `sentence-transformers` and cosine similarity
- Jinja2 frontend with static local images
- Query, model version, latency, and similarity score logging
- Local search history persisted to JSONL

## Run Locally
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Visit `http://localhost:8000`
