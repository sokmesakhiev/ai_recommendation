# Product recommender with RAG, in Node.js

This is the Node.js twin of the Python demo one folder up. Same 1,000 products
(`../data/products.csv`), same four learning steps, same webpage idea. Only the tools change:

| Job | Python demo | This Node.js demo |
|---|---|---|
| Embedding model (text to 384 numbers) | `sentence-transformers`, `all-MiniLM-L6-v2` | **Transformers.js**, `Xenova/all-MiniLM-L6-v2` (the same model, converted to ONNX) |
| Vector database | **Chroma** (`chroma_db/`) | **LanceDB** (`rag-demo-node/lancedb/`) |
| Metadata filter | a dict: `{"$and": [{"price": {"$lte": 60}}, ...]}` | a SQL clause: `price <= 60 AND in_stock = true` |
| Generation | `anthropic` Python SDK | `@anthropic-ai/sdk` (Claude Opus 5.5) |
| Webpage | Streamlit (`app.py`) | Express + one HTML page (`server.js`, `public/index.html`) |

Because both versions use the same embedding model, the similarity scores come out the same.
Everything runs on your own computer except step 4, which calls Claude.

---

## 1. Quick start

You need **Node.js 20 or newer**. Check with `node -v`. If it's missing or old, install the LTS
version from [nodejs.org](https://nodejs.org) (or `brew install node`).

```bash
cd ~/Projects/recommendation/rag-demo-node
npm install                 # one time: downloads the libraries into node_modules/
```

Then run the steps in order:

```bash
npm run step1               # what is an embedding?
npm run step2               # build the vector database (one time, under a minute)
npm run step3 -- "gift for a kid who likes robots" --max-price 60
npm run step4 -- "I'm starting to hike and want to stay dry, budget around \$150"
npm start                   # the webpage, at http://localhost:3000
```

The `--` after `npm run stepN` passes the rest of the line to the script. You can also run the
files directly, for example `node 03_semantic_search.js "comfy shoes" --in-stock`.

The first script you run downloads the embedding model (about 90 MB). It is saved inside
`node_modules/@huggingface/transformers/.cache/`, so later runs start in about a second.

### Signing in to Claude (only step 4 and the webpage need it)

```bash
ant auth login              # or: export ANTHROPIC_API_KEY=sk-ant-...
```

`ant auth login` opens your browser and signs you in to your Claude Console account, and the SDK
picks it up automatically, so there's no key to copy around. If you'd rather use an API key, create
one at [console.anthropic.com](https://console.anthropic.com) and export it in each new Terminal.
(If you use Claude Code and it warns that its own `/login` is expiring, run `/login` there first, so
Claude Code doesn't switch to this Console sign-in and bill your conversation to it.)

---

## 2. The steps, one by one

### Step 1. `01_what_is_an_embedding.js`

Turns four sentences into vectors and compares them. You should see roughly:

```
Similarity to: 'wireless earbuds with noise cancellation'
  0.574  <- 'bluetooth headphones that block outside sound'
  -0.069  <- 'a cast iron pan for searing steak'
  0.583  <- 'earbuds'
```

The headphones sentence shares almost no words with the earbuds sentence but scores high, while
the frying pan scores near zero. That gap is what semantic search is built on.

### Step 2. `02_build_vector_db.js`

For each product it builds a text (`productToText` in `rag_utils.js`), embeds it in batches of
100, and saves one row per product into a LanceDB table: the `vector`, the `text`, and the
metadata (price, category, rating, in_stock...). It prints the table's columns at the end:

```
vector (FixedSizeList[384]<Float32>), text (Utf8), id (Utf8), name (Utf8), ... price (Float64), in_stock (Bool) ...
```

That's the key idea of a vector database: an ordinary table with one extra column of numbers you
can search by closeness. Re-running is safe because it uses `mode: "overwrite"`.

You may see a `WARN ... No existing dataset ... it will be created` line the first time. That's
LanceDB saying hello, not an error.

### Step 3. `03_semantic_search.js`

```bash
node 03_semantic_search.js "something to keep my coffee hot on a hike"
node 03_semantic_search.js "gift for a kid who likes robots" --max-price 60
node 03_semantic_search.js "comfy shoes for running" --category "Clothing & Shoes" --in-stock -n 3
```

It embeds your question, asks LanceDB for the closest product vectors (cosine distance), and
applies your filters as SQL. Then it shows how many products a plain keyword search would find
(usually 0, which is the point).

### Step 4. `04_rag_recommend.js`

The full RAG loop: **Retrieve** 8 in-stock products, **Augment** a prompt with them
(`buildPrompt`), and **Generate** a recommendation with Claude (`recommend`). Uncomment the
`console.log(buildPrompt(...))` line to see exactly what Claude receives.

### The webpage: `npm start`

Open http://localhost:3000. The sidebar filters become a SQL `WHERE` clause; the left column
shows the retrieved products with their similarity scores and the text that was embedded; the
right column shows Claude's answer, the exact prompt, and the filter sent to LanceDB. Untick
"Ask Claude" to try retrieval on its own (no sign-in needed).

---

## 3. What each file does

| File | What it does |
|---|---|
| `rag_utils.js` | Shared helpers: `embed`, `loadProducts`, `productToText`, `buildFilter`, `search`, `buildPrompt`, `recommend` |
| `01_what_is_an_embedding.js` ... `04_rag_recommend.js` | The four learning steps |
| `server.js` | Express server: serves the page and runs the RAG steps at `POST /api/search` |
| `public/index.html` | The webpage (plain HTML and JavaScript, no build step) |
| `lancedb/` | The vector database, created by step 2 (ignored by git) |

---

## 4. Chroma vs LanceDB: what's different?

- **Storage.** Chroma keeps an HNSW index plus SQLite. LanceDB stores tables as columnar
  `.lance` files, like a spreadsheet saved on disk.
- **Search.** With only 1,000 rows, LanceDB compares your query against every vector (an exact,
  "brute force" search, which takes a few milliseconds). For millions of rows you'd add an index
  with `table.createIndex("vector")` to make it approximate and fast.
- **Filters.** LanceDB filters with SQL and applies them *before* the vector search, so you
  still get `n` results when `n` products match.
- **Results.** Each result row gets a `_distance` column. Similarity = 1 − distance.

---

## 5. Troubleshooting

- **`The vector database is empty`**: run `npm run step2` first.
- **`Could not resolve authentication method`** in step 4 or on the page: run `ant auth login`
  or export `ANTHROPIC_API_KEY`, then restart the script or `npm start`.
- **Model download fails**: you need internet the first time to reach huggingface.co. After
  that it works offline.
- **`Port 3000 is already in use`**: `PORT=3001 npm start`.
- **`npm install` errors about `@lancedb/lancedb`**: make sure `node -v` is 20 or newer. If you
  copied `node_modules/` from another computer, delete it and run `npm install` again.

---

## 6. Experiments to try

1. Change `productToText` in `rag_utils.js` (for example, drop the tags), re-run step 2, and see
   how the search results change.
2. Run the same query in the Python and Node versions and compare the similarity scores.
3. In step 3, try a query where keywords would win, like a brand name. Semantic search isn't
   always better.
4. Add a `minRating` option to `buildFilter` (hint: `rating >= 4.5`) and a slider for it on the page.
5. Change the prompt in `buildPrompt`, for example ask for a comparison table, and see how
   Claude's answer changes.
