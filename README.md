# Product recommender with RAG: a beginner's guide

This project recommends products from a catalog of 1,000 sample items. You type what you want in plain words ("something to keep my coffee hot on a hike"), and it finds matching products by **meaning**, then asks Claude to explain the best picks.

It's built to teach three ideas, one small file at a time:

1. **Embeddings**: turning text into numbers that capture meaning.
2. **A vector database** (Chroma): storing those numbers and finding the closest ones fast.
3. **RAG** (Retrieval-Augmented Generation): giving Claude your real products so its answer is grounded in your data.

---

## 1. Quick start (copy and paste)

Run these from inside this folder (`~/Projects/recommendation`) in Terminal.

### Step A. Create a Python 3.12 virtual environment (one time)

Use **Python 3.12**. Newer versions (3.13, 3.14) can fail to install some of the machine-learning libraries this project needs.

```bash
brew install python@3.12                 # skip if you already have it
python3.12 -m venv .venv                 # creates the .venv folder
source .venv/bin/activate                # do this every time you open a new Terminal
python --version                         # should print Python 3.12.x
```

After `activate`, your prompt starts with `(.venv)`. That means `python` now points to this project's own Python.

### Step B. Install the libraries (one time)

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Why `python -m pip` instead of plain `pip`? It guarantees the libraries go into the Python you just activated, not some other Python on your Mac.

### Step C. Build the vector database (one time, about a minute)

```bash
python 02_build_vector_db.py
```

This reads `data/products.csv`, turns every product into a vector and saves them in the `chroma_db/` folder. **You must do this before opening the webpage**, otherwise the app says "The vector database is empty". The first run also downloads the embedding model (about 90 MB).

### Step D. Set your Claude API key (every new Terminal)

Only needed for Claude's written recommendation. Search works without it.

```bash
export ANTHROPIC_API_KEY=sk-ant-...      # get one at console.anthropic.com
```

### Step E. Open the webpage

```bash
python -m streamlit run app.py
```

Your browser opens at http://localhost:8501. Stop it with **Ctrl+C**.

Again, `python -m streamlit` (not plain `streamlit`) makes sure the app runs with the `.venv` Python that has all the libraries installed.

### Every time after the first

```bash
cd ~/Projects/recommendation
source .venv/bin/activate
export ANTHROPIC_API_KEY=sk-ant-...
python -m streamlit run app.py
```

You only need to rerun `02_build_vector_db.py` if you change the product data or the `product_to_text()` function.

---

## 2. How it works: the big picture

```
          BUILD ONCE  (02_build_vector_db.py)
 products.csv ─► product text ─► embedding model ─► vectors ─► Chroma (chroma_db/)
                                                                     │
          EVERY SEARCH  (03, 04, app.py)                             │
 "keep my coffee hot on a hike"                                      │
        │                                                            │
        └─► embedding model ─► query vector ─► find nearest vectors ◄┘
                                                     │
                                  top 8 matching products     1. RETRIEVE
                                                     │
                                  pasted into a prompt        2. AUGMENT
                                                     │
                                  Claude writes the answer    3. GENERATE
```

There are two phases:

- **Indexing (once):** every product is converted to a vector and stored.
- **Querying (every search):** your question is converted to a vector the same way, Chroma finds the products whose vectors are closest, and Claude turns those into a friendly recommendation.

---

## 3. The four pieces, explained

### Piece 1. Embedding: text becomes a list of numbers

An **embedding model** reads a piece of text and outputs a **vector**, here 384 numbers. Texts with similar meaning get vectors that point in similar directions.

So "bluetooth headphones that block outside sound" ends up close to "wireless earbuds with noise cancellation" even though they share almost no words. That's the whole trick behind semantic search.

- Model: `all-MiniLM-L6-v2`, small, free, runs on your Mac (no API key).
- Code: `embed()` and `get_model()` in `rag_utils.py`.
- What gets embedded for each product: `product_to_text()` in `rag_utils.py`, which joins name, category, description and tags. **Only what's in this text can be "understood" by search.**
- Try it: `python 01_what_is_an_embedding.py`

### Piece 2. Storage: the vector database (Chroma)

Chroma stores, for each product:

| What | Example | Used for |
|---|---|---|
| the **vector** | `[0.021, -0.113, ...]` (384 numbers) | finding similar meaning |
| the **document** | the text that was embedded | showing what was compared |
| the **metadata** | price, category, rating, in_stock | exact filters like "under $60" |

Metadata is **not** embedded. It's for hard rules. The word "cheap" in a query barely changes the vector, but a price filter enforces it exactly. Combining "similar meaning" with "exact rules" is the main thing a vector database gives you.

- Saved on disk in `chroma_db/` (a "collection" called `products`, like a table).
- Code: `get_collection()` in `rag_utils.py`, and `02_build_vector_db.py` which fills it in batches of 100.

### Piece 3. Retrieval: finding the closest products

When you search:

1. Your question is embedded with the **same model** (it must be the same, or the numbers won't be comparable).
2. Chroma compares that query vector with all 1,000 product vectors using **cosine similarity** and returns the top N.
3. Optional metadata filters (`where`) remove products that break the rules, such as price or stock.

The **similarity score** goes from about 0 (unrelated) to 1.0 (same meaning). If even the top score is low, the catalog probably doesn't have what you asked for.

- Code: `search()` in `rag_utils.py`.
- Try it: `python 03_semantic_search.py "gift for a kid who likes robots" --max-price 60 --in-stock`

### Piece 4. Generation: Claude writes the recommendation

Claude doesn't know your catalog, prices or stock. So we:

- **Augment**: paste the retrieved products into the prompt (`build_prompt()` in `rag_utils.py`), with an instruction to use **only** those products.
- **Generate**: send that prompt to Claude (`recommend()` in `rag_utils.py`, model `claude-opus-5-5`), which picks the best 3 and explains why.

This keeps the answer grounded in real products and keeps the prompt small (8 products, not 1,000). Each question costs a fraction of a cent.

- Try it: `python 04_rag_recommend.py "I want to stay dry while hiking, budget around \$150"`

---

## 4. What each file does

| File | Role | Piece |
|---|---|---|
| `data/products.csv` | The 1,000 sample products (fictional brands) | data |
| `rag_utils.py` | Shared helpers used by everything: `load_products`, `product_to_text`, `embed`, `get_collection`, `search`, `build_prompt`, `recommend` | all |
| `01_what_is_an_embedding.py` | Turns 4 sentences into vectors and compares them | 1 |
| `02_build_vector_db.py` | Embeds all products and stores them in Chroma. **Run before the app.** | 1, 2 |
| `03_semantic_search.py` | Command-line search with price, category and stock filters | 3 |
| `04_rag_recommend.py` | Full RAG in the terminal: retrieve, then Claude answers | 3, 4 |
| `app.py` | The webpage (Streamlit): search box, filters, results, Claude's pick | 3, 4 |
| `requirements.txt` | The libraries: chromadb, sentence-transformers, anthropic, streamlit | setup |
| `generate_products.py`, `types_spec.py` | How the sample data was made. Re-running gives the same data. | data |
| `chroma_db/` | Created by step 02. The saved vector database. Safe to delete and rebuild. | 2 |
| `.venv/` | Your Python 3.12 environment. Don't edit by hand. | setup |

### Using the webpage

- Type a request and press **Search**. Try `my dog has sore joints` or `stay dry on rainy commutes`.
- The **sidebar filters** (max price, category, in stock) are metadata filters, applied as exact rules.
- "How many products to retrieve" changes N, the number of products passed to Claude.
- Each result shows its **similarity score**. Open "Text that was embedded" to see exactly what the model compared.
- "See the exact prompt sent to Claude" shows the Augment step.
- Edit `app.py` or `rag_utils.py` and save: the page offers to rerun with your change.

---

## 5. Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| "The vector database is empty" | `chroma_db/` hasn't been built | `python 02_build_vector_db.py`, then refresh the page |
| `ModuleNotFoundError: No module named 'chromadb'` (or streamlit, etc.) | Running a different Python than `.venv` | `source .venv/bin/activate`, then use `python -m streamlit run app.py` |
| `pip install` fails building torch / numpy / onnx | Python 3.13 or 3.14 | Delete `.venv`, recreate it with `python3.12 -m venv .venv` |
| `streamlit: command not found` | `.venv` not activated, or streamlit not installed in it | Activate, then `python -m pip install -r requirements.txt` |
| Claude section says to set the API key | `ANTHROPIC_API_KEY` not set in **this** Terminal | `export ANTHROPIC_API_KEY=...` then restart the app |
| `authentication_error` from Claude | Key is wrong or expired | Create a new key at console.anthropic.com |
| Results got worse after editing `product_to_text()` | The database still has the old vectors | Rerun `python 02_build_vector_db.py` |

Check which Python you're using any time with `which python` (it should end in `recommendation/.venv/bin/python`).

---

## 6. Experiments to try (this is where the learning happens)

1. **Semantic vs keyword.** Step 3 prints how many products a plain keyword search would find. Try queries with no catalog words ("stuff for my pup's sore joints") and compare.
2. **Change what you embed.** Make `product_to_text()` return only the product name, rebuild with step 02, and search again. Results get worse because the model can only understand what you give it.
3. **Filters vs meaning.** Search "cheap running shoes" with and without a max price. The filter does what the word "cheap" can't.
4. **Watch the similarity scores.** Ask for something not in the catalog ("a sofa"). The top score drops. A real app would set a threshold and say "no good match".
5. **Remove the R from RAG.** In `build_prompt()`, remove the product list and ask Claude directly. It invents products that don't exist. That's why retrieval matters.
6. **Retrieve more or fewer.** Change N. Too few and Claude has no choice; too many and the prompt gets noisy and costs more.
7. **Bigger embedding model.** Change `EMBED_MODEL` in `rag_utils.py` to `all-mpnet-base-v2`, delete `chroma_db/`, rebuild, and compare results.
