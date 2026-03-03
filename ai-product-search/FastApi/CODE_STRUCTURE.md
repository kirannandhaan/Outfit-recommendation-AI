# Code Structure

```text
FastApi/
├── README.md
├── CODE_STRUCTURE.md
├── DESIGN_DECISIONS.md
├── API_DOCUMENTATION.md
├── requirements.txt
└── app/
    ├── __init__.py
    ├── main.py
    ├── data/
    │   ├── products_seed.json
    │   ├── products.json            # generated on first run
    │   └── search_history.jsonl     # append-only search logs
    ├── static/
    │   ├── css/style.css
    │   ├── js/cart.js
    │   └── images/
    └── templates/
        ├── base.html
        ├── index.html
        └── cart.html
```
