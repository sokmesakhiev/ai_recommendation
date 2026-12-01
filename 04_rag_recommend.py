"""STEP 4: Full RAG = Retrieve + Augment + Generate.

  Retrieve: find the most relevant products with vector search (step 3)
  Augment:  paste those products into the prompt as context   (rag_utils.build_prompt)
  Generate: ask Claude to recommend from ONLY those products   (rag_utils.recommend)

Why not just ask Claude directly? Claude doesn't know YOUR catalog, prices or
stock. Retrieval grounds the answer in your real data, and keeps the prompt
small (8 products instead of all 1,000).

Setup: export ANTHROPIC_API_KEY=sk-ant-...   (get one at console.anthropic.com)
Usage: python 04_rag_recommend.py "I'm starting to hike and want to stay dry, budget around $150"
"""
import sys

from rag_utils import build_prompt, recommend, search

query = " ".join(sys.argv[1:]) or "I work from home and my back hurts after long days"

# 1) RETRIEVE
hits = search(query, n=8, where={"in_stock": True})
print("Retrieved candidates:")
for h in hits:
    print(f"  [{h['similarity']:.2f}] {h['id']} {h['name']} ${h['price']}")

# 2) AUGMENT  -  uncomment to see exactly what Claude receives
# print(build_prompt(query, hits))

# 3) GENERATE
print("\nClaude's recommendation:\n")
print(recommend(query, hits))
