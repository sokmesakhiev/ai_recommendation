"""STEP 1: What is an embedding?

An embedding model turns text into a vector (a list of numbers). Texts with
similar MEANING get vectors that point in similar directions, even if they
share no words. We measure that with cosine similarity (1.0 = same meaning).

Run: python 01_what_is_an_embedding.py
"""
from rag_utils import embed

sentences = [
    "wireless earbuds with noise cancellation",   # 0
    "bluetooth headphones that block outside sound",  # 1  same idea, different words
    "a cast iron pan for searing steak",          # 2  totally different topic
    "earbuds",                                    # 3  shares a word with 0
]

vectors = embed(sentences)
print(f"Each sentence became a vector of {len(vectors[0])} numbers.")
print(f"First 8 numbers of sentence 0: {[round(x, 3) for x in vectors[0][:8]]}\n")


def cosine(a, b):
    # Vectors are normalized (length 1), so cosine similarity is just the dot product.
    return sum(x * y for x, y in zip(a, b))


print("Similarity to: 'wireless earbuds with noise cancellation'")
for i in (1, 2, 3):
    print(f"  {cosine(vectors[0], vectors[i]):.3f}  <- {sentences[i]!r}")

print("\nNotice: sentence 1 scores high with almost no shared words. That's semantic search.")
print("A keyword search would have missed it completely.")
