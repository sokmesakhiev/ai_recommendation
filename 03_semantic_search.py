"""STEP 3: Search by meaning (the "R" in RAG = Retrieval).

Usage:
  python 03_semantic_search.py "something to keep my coffee hot on a hike"
  python 03_semantic_search.py "gift for a kid who likes robots" --max-price 60
  python 03_semantic_search.py "comfy shoes for running" --category "Clothing & Shoes" --in-stock
"""
import argparse

from rag_utils import load_products, search

ap = argparse.ArgumentParser()
ap.add_argument("query")
ap.add_argument("-n", type=int, default=5, help="how many results")
ap.add_argument("--max-price", type=float)
ap.add_argument("--category")
ap.add_argument("--in-stock", action="store_true")
args = ap.parse_args()

# Build a metadata filter. Chroma needs $and when there is more than one condition.
conditions = []
if args.max_price is not None:
    conditions.append({"price": {"$lte": args.max_price}})
if args.category:
    conditions.append({"category": args.category})
if args.in_stock:
    conditions.append({"in_stock": True})
where = None if not conditions else conditions[0] if len(conditions) == 1 else {"$and": conditions}

print(f'\nSemantic search for: "{args.query}"' + (f"   filter: {where}" if where else ""))
for i, h in enumerate(search(args.query, n=args.n, where=where), 1):
    print(f"{i}. [{h['similarity']:.2f}] {h['name']}  ${h['price']}  {h['rating']}★  ({h['subcategory']})")

# For comparison: a naive keyword search (every word in the query must appear).
words = args.query.lower().split()
keyword_hits = [p for p in load_products()
                if all(w in (p["name"] + " " + p["description"]).lower() for w in words)]
print(f"\nFor comparison, a plain keyword search finds {len(keyword_hits)} products containing every word.")
