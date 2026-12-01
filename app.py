"""A local webpage for the product recommender.

Run:  streamlit run app.py      (opens http://localhost:8501 in your browser)
Build the database first with:  python 02_build_vector_db.py
"""
import os

import streamlit as st

from rag_utils import build_prompt, get_collection, get_model, load_products, recommend, search

st.set_page_config(page_title="Product Recommender", page_icon="🛍️", layout="wide")


# st.cache_resource keeps the model loaded between clicks instead of reloading it every time.
@st.cache_resource
def warm_up():
    get_model()
    return sorted({p["category"] for p in load_products()})


categories = warm_up()

if get_collection().count() == 0:
    st.error("The vector database is empty. Run `python 02_build_vector_db.py` first, then refresh.")
    st.stop()

st.title("🛍️ Product Recommender")
st.caption("Semantic search with embeddings + Chroma, then Claude explains the best picks (RAG).")

# ---- Sidebar: metadata filters (exact rules, not embedded) ----
with st.sidebar:
    st.header("Filters")
    max_price = st.slider("Max price ($)", 5, 2500, 2500, step=5)
    category = st.selectbox("Category", ["Any"] + categories)
    in_stock = st.checkbox("In stock only", value=True)
    n_results = st.slider("How many products to retrieve", 3, 20, 8)
    use_claude = st.toggle("Ask Claude for a recommendation", value=bool(os.environ.get("ANTHROPIC_API_KEY")))
    if use_claude and not os.environ.get("ANTHROPIC_API_KEY"):
        st.warning("Set ANTHROPIC_API_KEY before starting the app to use Claude.")

conditions = []
if max_price < 2500:
    conditions.append({"price": {"$lte": float(max_price)}})
if category != "Any":
    conditions.append({"category": category})
if in_stock:
    conditions.append({"in_stock": True})
where = None if not conditions else conditions[0] if len(conditions) == 1 else {"$and": conditions}

# ---- Search box ----
with st.form("search"):
    query = st.text_input("What are you looking for?",
                          placeholder="e.g. something to keep my coffee hot on a hike")
    submitted = st.form_submit_button("Search", type="primary")

st.markdown("**Try:** `gift for a kid who likes robots` · `my dog has sore joints` · "
            "`stay dry on rainy commutes` · `my back hurts after long workdays`")

if submitted and query.strip():
    # 1) RETRIEVE
    hits = search(query, n=n_results, where=where)
    if not hits:
        st.warning("No products match those filters. Try loosening them.")
        st.stop()

    left, right = st.columns([3, 2])

    with left:
        st.subheader(f"Top {len(hits)} matches by meaning")
        for h in hits:
            with st.container(border=True):
                st.markdown(f"**{h['name']}**  \n{h['subcategory']} · {h['brand']}")
                c1, c2, c3 = st.columns(3)
                c1.metric("Price", f"${h['price']:.2f}")
                c2.metric("Rating", f"{h['rating']}★")
                c3.metric("Similarity", f"{h['similarity']:.2f}",
                          help="Cosine similarity between your query vector and this product's vector. 1.0 = same meaning.")
                with st.expander("Text that was embedded"):
                    st.write(h["text"])

    with right:
        st.subheader("Claude's recommendation")
        if use_claude and os.environ.get("ANTHROPIC_API_KEY"):
            # 2) AUGMENT + 3) GENERATE
            with st.spinner("Asking Claude..."):
                try:
                    st.markdown(recommend(query, hits))
                except Exception as e:  # show API errors on the page instead of crashing
                    st.error(f"Claude request failed: {e}")
        else:
            st.info("Turn on 'Ask Claude' in the sidebar (needs ANTHROPIC_API_KEY) to see the Generate step.")
        with st.expander("See the exact prompt sent to Claude (the 'Augment' step)"):
            st.code(build_prompt(query, hits), language="text")
        if where:
            st.caption(f"Metadata filter sent to Chroma: `{where}`")
