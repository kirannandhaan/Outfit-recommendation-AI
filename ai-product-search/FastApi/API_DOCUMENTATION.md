# API Documentation

## GET `/products`
Returns all products.

## GET `/products/{id}`
Returns a product by ID, 404 if not found.

## POST `/products`
Creates a product.

Request body:
```json
{
  "name": "Linen Beach Shirt",
  "description": "Breathable shirt for coastal evenings",
  "category": "Beach",
  "price": 39.99,
  "image_filename": "beach-shirt.svg",
  "availability": true
}
```

## POST `/products/recommend`
Semantic recommendation endpoint.

Request body:
```json
{
  "prompt": "outfit for a temple visit",
  "top_k": 5,
  "category": null,
  "only_available": true
}
```

Response body (shape):
```json
{
  "query": "outfit for a temple visit",
  "normalized_query": "outfit for a temple visit",
  "model_version": "sentence-transformers/all-MiniLM-L6-v2",
  "latency_ms": 12.34,
  "results": [
    {
      "id": 5,
      "name": "Classic Kurta Set",
      "description": "Elegant kurta and pajama set for traditional visits.",
      "category": "Temple/Traditional",
      "price": 64.99,
      "availability": true,
      "image_url": "/static/images/traditional-kurta-set.svg",
      "similarity_score": 0.8123
    }
  ]
}
```
