# Design Decisions

## Embeddings
- Uses `sentence-transformers/all-MiniLM-L6-v2` for semantic retrieval.
- If model load fails, deterministic hash-vector fallback keeps local app functional.

## Retrieval Pipeline
1. Normalize user prompt.
2. Embed prompt with same model used for product indexing.
3. Compute cosine similarity to all product vectors.
4. Apply availability and optional category filters.
5. Return top-k (default 5) products with metadata and scores.

## Persistence
- Product catalog stored locally in `app/data/products.json`.
- Search history appended as JSON lines in `app/data/search_history.jsonl`.
