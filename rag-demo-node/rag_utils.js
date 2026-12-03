// Shared helpers used by every step, so each script stays short and readable.
// This is the Node.js twin of ../rag_utils.py.
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import Anthropic from "@anthropic-ai/sdk";
import { parse } from "csv-parse/sync";
import { pipeline } from "@huggingface/transformers";
import * as lancedb from "@lancedb/lancedb";

const HERE = path.dirname(fileURLToPath(import.meta.url));
// Reuse the same 1,000 products as the Python demo (one folder up).
export const PRODUCTS_FILE = path.join(HERE, "..", "data", "products.csv");
export const DB_DIR = path.join(HERE, "lancedb"); // LanceDB saves the vector database here, on disk
export const TABLE = "products"; // a "table" in LanceDB is like a "collection" in Chroma

// The same small, free embedding model as the Python demo, converted to run in JavaScript
// (ONNX format, about 90 MB, downloaded once into node_modules/@huggingface/transformers/.cache).
// It turns any piece of text into a list of 384 numbers (a "vector").
export const EMBED_MODEL = "Xenova/all-MiniLM-L6-v2";

let extractorPromise = null;

/** Load the embedding model once and reuse it. */
export function getModel() {
  if (!extractorPromise) {
    console.log(`Loading embedding model '${EMBED_MODEL}' (first run downloads it)...`);
    extractorPromise = pipeline("feature-extraction", EMBED_MODEL, { dtype: "fp32" });
  }
  return extractorPromise;
}

/**
 * Text in, vectors out.
 * pooling "mean" averages the per-word vectors into one vector per text (what sentence-transformers does).
 * normalize: true makes every vector length 1, so cosine similarity is easy to read (-1 to 1).
 */
export async function embed(texts) {
  const extractor = await getModel();
  const output = await extractor(texts, { pooling: "mean", normalize: true });
  return output.tolist(); // a plain JS array of arrays
}

/** Read products.csv. CSV stores everything as text, so convert numbers, booleans and tags. */
export function loadProducts() {
  const rows = parse(readFileSync(PRODUCTS_FILE, "utf-8"), { columns: true }); // one object per row
  return rows.map((row) => ({
    ...row,
    price: Number(row.price),
    rating: Number(row.rating),
    review_count: Number(row.review_count),
    in_stock: row.in_stock === "True",
    tags: row.tags ? row.tags.split("|") : [],
  }));
}

/** The text we embed for each product. This choice matters a lot:
 *  only what's in this text can be "understood" by semantic search. */
export function productToText(p) {
  return (
    `${p.name}. Category: ${p.category} > ${p.subcategory}. ` +
    `${p.description} Good for: ${p.tags.join(", ")}.`
  );
}

export async function connect() {
  return lancedb.connect(DB_DIR);
}

export async function getTable() {
  const db = await connect();
  if (!(await db.tableNames()).includes(TABLE)) {
    throw new Error("The vector database is empty. Run `npm run step2` (node 02_build_vector_db.js) first.");
  }
  return db.openTable(TABLE);
}

/**
 * Build a metadata filter. Chroma (Python) used a dict like {"$and": [...]};
 * LanceDB uses a plain SQL WHERE clause instead, e.g. "price <= 60 AND in_stock = true".
 */
export function buildFilter({ maxPrice, category, inStock } = {}) {
  const conditions = [];
  if (maxPrice != null) conditions.push(`price <= ${Number(maxPrice)}`);
  if (category) conditions.push(`category = '${String(category).replaceAll("'", "''")}'`);
  if (inStock) conditions.push("in_stock = true");
  return conditions.length ? conditions.join(" AND ") : null;
}

/**
 * Embed the question, then ask LanceDB for the n closest product vectors.
 * `where` is an optional SQL filter from buildFilter(). It is applied BEFORE the
 * vector search (a "pre-filter"), so you always get n results if n products match.
 */
export async function search(query, { n = 5, where = null } = {}) {
  const table = await getTable();
  const [queryVector] = await embed([query]);
  let q = table.search(queryVector).distanceType("cosine").limit(n); // cosine distance: 0 = same meaning
  if (where) q = q.where(where);
  const rows = await q.toArray();
  return rows.map((r) => ({
    id: r.id, name: r.name, category: r.category, subcategory: r.subcategory, brand: r.brand,
    price: r.price, rating: r.rating, in_stock: r.in_stock, color: r.color,
    text: r.text,
    similarity: Math.round((1 - r._distance) * 1000) / 1000, // LanceDB adds _distance to each result
  }));
}

// ---------- RAG generation (used by 04_rag_recommend.js and server.js) ----------
export const LLM_MODEL = "claude-opus-5-5";

/** AUGMENT: paste the retrieved products into the prompt as context. */
export function buildPrompt(query, hits) {
  const context = hits
    .map((h) => `- id=${h.id} | ${h.name} | $${h.price} | rating ${h.rating} | ${h.text}`)
    .join("\n");
  return `A shopper asked: "${query}"

Here are the products from our catalog that best match (from a vector search):
${context}

Recommend the 3 best products for this shopper, using ONLY the products listed above.
For each one give the name, price, and one or two sentences on why it fits their needs.
If the shopper mentioned a budget, respect it. If none of the products fit well, say so honestly.`;
}

let client = null;

/** GENERATE: Claude writes a recommendation grounded in the retrieved products. */
export async function recommend(query, hits) {
  // Reads your `ant auth login` sign-in, or ANTHROPIC_API_KEY from your environment.
  client ??= new Anthropic();
  const response = await client.beta.messages.create({
    model: LLM_MODEL,
    max_tokens: 2000,
    system: "You are a friendly, honest shopping assistant for an online store.",
    messages: [{ role: "user", content: buildPrompt(query, hits) }],
    output_config: { effort: "low" }, // a short recommendation doesn't need deep reasoning
    // If a request is ever declined by a safety check, retry automatically on a fallback model.
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
  });
  if (response.stop_reason === "refusal") return "(The model declined this request.)";
  return response.content.filter((b) => b.type === "text").map((b) => b.text).join("");
}
