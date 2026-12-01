"""STEP 2: Build the vector database.

For every product we:
  1. build a text description   (rag_utils.product_to_text)
  2. turn it into a vector       (embedding model)
  3. store vector + text + metadata in Chroma

Metadata (price, category, rating...) is NOT embedded. It's stored alongside
so we can filter results later, e.g. "only in-stock items under $100".

Run once: python 02_build_vector_db.py   (takes ~30-60 seconds on a laptop)
"""
from rag_utils import embed, get_collection, load_products, product_to_text

products = load_products()
col = get_collection()

BATCH = 100  # embed in batches: faster than one at a time, lighter than all at once
for start in range(0, len(products), BATCH):
    batch = products[start:start + BATCH]
    texts = [product_to_text(p) for p in batch]
    col.upsert(  # upsert = insert, or update if the id already exists, so re-running is safe
        ids=[p["id"] for p in batch],
        documents=texts,
        embeddings=embed(texts),
        metadatas=[{
            "id": p["id"], "name": p["name"], "category": p["category"],
            "subcategory": p["subcategory"], "brand": p["brand"], "price": p["price"],
            "rating": p["rating"], "in_stock": p["in_stock"], "color": p["color"],
        } for p in batch],
    )
    print(f"  stored {min(start + BATCH, len(products))}/{len(products)}")

print(f"\nDone. The collection now holds {col.count()} products in ./chroma_db")
