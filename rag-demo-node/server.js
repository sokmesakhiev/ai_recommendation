// A local webpage for the product recommender (the Node.js version of ../app.py).
//
// Run:  node server.js      (or: npm start)  then open http://localhost:3000
// Build the database first with:  npm run step2
//
// The page (public/index.html) sends your search to POST /api/search below.
// This file runs the same three RAG steps as 04_rag_recommend.js.
import { fileURLToPath } from "node:url";

import express from "express";

import { buildFilter, buildPrompt, getModel, getTable, loadProducts, recommend, search } from "./rag_utils.js";

const PORT = Number(process.env.PORT) || 3000;
const app = express();
app.use(express.json());
app.use(express.static(fileURLToPath(new URL("./public", import.meta.url))));

const categories = [...new Set(loadProducts().map((p) => p.category))].sort();

app.get("/api/categories", (_req, res) => res.json(categories));

app.post("/api/search", async (req, res) => {
  const { query = "", maxPrice, category, inStock = true, n = 8, useClaude = true } = req.body ?? {};
  if (!query.trim()) return res.status(400).json({ error: "Type something to search for." });

  // Metadata filters (exact rules, not embedded), as a SQL WHERE clause for LanceDB
  const where = buildFilter({ maxPrice: maxPrice < 2500 ? maxPrice : null, category, inStock });

  try {
    // 1) RETRIEVE
    const hits = await search(query, { n: Math.min(Math.max(Number(n) || 8, 3), 20), where });
    // 2) AUGMENT
    const prompt = buildPrompt(query, hits);
    const result = { hits, where, prompt, recommendation: null, claudeError: null };

    // 3) GENERATE (optional, needs Claude credentials)
    if (useClaude && hits.length) {
      try {
        result.recommendation = await recommend(query, hits);
      } catch (e) {
        // show API errors on the page instead of crashing
        result.claudeError = e.message;
      }
    }
    res.json(result);
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// Load the embedding model and check the database before taking requests.
await getModel();
try {
  await getTable();
} catch (e) {
  console.error(`\n${e.message}\n`);
  process.exit(1);
}
app.listen(PORT, () => console.log(`\nProduct Recommender running at http://localhost:${PORT}`));
