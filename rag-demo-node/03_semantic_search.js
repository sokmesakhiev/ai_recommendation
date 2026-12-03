// STEP 3: Search by meaning (the "R" in RAG = Retrieval).
//
// Usage:
//   node 03_semantic_search.js "something to keep my coffee hot on a hike"
//   node 03_semantic_search.js "gift for a kid who likes robots" --max-price 60
//   node 03_semantic_search.js "comfy shoes for running" --category "Clothing & Shoes" --in-stock
//   node 03_semantic_search.js "desk lamp" -n 10
import { parseArgs } from "node:util";

import { buildFilter, loadProducts, search } from "./rag_utils.js";

const { values: args, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    n: { type: "string", short: "n", default: "5" }, // how many results
    "max-price": { type: "string" },
    category: { type: "string" },
    "in-stock": { type: "boolean", default: false },
  },
});
const query = positionals.join(" ") || "something to keep my coffee hot on a hike";

// A metadata filter, written as SQL for LanceDB, e.g. "price <= 60 AND in_stock = true"
const where = buildFilter({
  maxPrice: args["max-price"] != null ? Number(args["max-price"]) : null,
  category: args.category,
  inStock: args["in-stock"],
});

console.log(`\nSemantic search for: "${query}"` + (where ? `   filter: ${where}` : ""));
const hits = await search(query, { n: Number(args.n), where });
hits.forEach((h, i) => {
  console.log(`${i + 1}. [${h.similarity.toFixed(2)}] ${h.name}  $${h.price}  ${h.rating}★  (${h.subcategory})`);
});

// For comparison: a naive keyword search (every word in the query must appear).
const words = query.toLowerCase().split(/\s+/);
const keywordHits = loadProducts().filter((p) =>
  words.every((w) => `${p.name} ${p.description}`.toLowerCase().includes(w)),
);
console.log(`\nFor comparison, a plain keyword search finds ${keywordHits.length} products containing every word.`);
