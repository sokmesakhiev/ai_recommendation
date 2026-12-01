"""Shared helpers used by every step, so each script stays short and readable."""
import csv
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

HERE = Path(__file__).parent
PRODUCTS_FILE = HERE / "data" / "products.csv"
DB_DIR = HERE / "chroma_db"            # Chroma saves the vector database here, on disk
COLLECTION = "products"                # a "collection" is like a table in a normal database

# A small, free embedding model that runs on your own computer (about 90 MB, downloaded once).
# It turns any piece of text into a list of 384 numbers (a "vector").
EMBED_MODEL = "all-MiniLM-L6-v2"

_model = None


def get_model():
    """Load the embedding model once and reuse it."""
    global _model
    if _model is None:
        print(f"Loading embedding model '{EMBED_MODEL}' (first run downloads it)...")
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def embed(texts):
    """Text in, vectors out. normalize_embeddings=True makes cosine similarity easy to read (-1 to 1)."""
    return get_model().encode(texts, normalize_embeddings=True).tolist()


def load_products():
    """Read products.csv. CSV stores everything as text, so convert numbers, booleans and tags."""
    products = []
    with open(PRODUCTS_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["price"] = float(row["price"])
            row["rating"] = float(row["rating"])
            row["review_count"] = int(row["review_count"])
            row["in_stock"] = row["in_stock"] == "True"
            row["tags"] = row["tags"].split("|") if row["tags"] else []
            products.append(row)
    return products


def product_to_text(p):
    """The text we embed for each product. This choice matters a lot:
    only what's in this text can be 'understood' by semantic search."""
    return (f"{p['name']}. Category: {p['category']} > {p['subcategory']}. "
            f"{p['description']} Good for: {', '.join(p['tags'])}.")


def get_collection():
    client = chromadb.PersistentClient(path=str(DB_DIR))
    # cosine distance: 0 = same meaning, bigger = less similar
    # embedding_function=None: we compute vectors ourselves (see embed()) so you can see every step
    return client.get_or_create_collection(COLLECTION, embedding_function=None,
                                           metadata={"hnsw:space": "cosine"})


def search(query, n=5, where=None):
    """Embed the question, then ask Chroma for the n closest product vectors.
    `where` is an optional metadata filter, e.g. {"price": {"$lt": 100}}."""
    col = get_collection()
    res = col.query(query_embeddings=embed([query]), n_results=n, where=where)
    hits = []
    for meta, doc, dist in zip(res["metadatas"][0], res["documents"][0], res["distances"][0]):
        hits.append({**meta, "text": doc, "similarity": round(1 - dist, 3)})
    return hits


# ---------- RAG generation (used by 04_rag_recommend.py and app.py) ----------
LLM_MODEL = "claude-opus-5-5"


def build_prompt(query, hits):
    """AUGMENT: paste the retrieved products into the prompt as context."""
    context = "\n".join(
        f"- id={h['id']} | {h['name']} | ${h['price']} | rating {h['rating']} | {h['text']}" for h in hits
    )
    return f"""A shopper asked: "{query}"

Here are the products from our catalog that best match (from a vector search):
{context}

Recommend the 3 best products for this shopper, using ONLY the products listed above.
For each one give the name, price, and one or two sentences on why it fits their needs.
If the shopper mentioned a budget, respect it. If none of the products fit well, say so honestly."""


def recommend(query, hits):
    """GENERATE: Claude writes a recommendation grounded in the retrieved products."""
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from your environment
    response = client.beta.messages.create(
        model=LLM_MODEL,
        max_tokens=2000,
        system="You are a friendly, honest shopping assistant for an online store.",
        messages=[{"role": "user", "content": build_prompt(query, hits)}],
        output_config={"effort": "low"},  # a short recommendation doesn't need deep reasoning
        # If a request is ever declined by a safety check, retry automatically on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        return "(The model declined this request.)"
    return "".join(b.text for b in response.content if b.type == "text")
