// STEP 2: Build the vector database.
//
// For every product we:
//   1. build a text description   (rag_utils.productToText)
//   2. turn it into a vector       (embedding model)
//   3. store vector + text + metadata as one row in a LanceDB table
//
// Metadata (price, category, rating...) is NOT embedded. It's stored alongside
// so we can filter results later, e.g. "only in-stock items under $100".
//
// Run once: node 02_build_vector_db.js   (or: npm run step2; takes ~30-60 seconds on a laptop)
import { connect, embed, loadProducts, productToText, TABLE, DB_DIR } from "./rag_utils.js";

const products = loadProducts();
const rows = [];

const BATCH = 100; // embed in batches: faster than one at a time, lighter than all at once
for (let start = 0; start < products.length; start += BATCH) {
  const batch = products.slice(start, start + BATCH);
  const texts = batch.map(productToText);
  const vectors = await embed(texts);
  batch.forEach((p, i) => {
    rows.push({
      vector: vectors[i], // LanceDB searches the column named "vector" by default
      text: texts[i],
      id: p.id, name: p.name, category: p.category, subcategory: p.subcategory, brand: p.brand,
      price: p.price, rating: p.rating, in_stock: p.in_stock, color: p.color,
    });
  });
  console.log(`  embedded ${Math.min(start + BATCH, products.length)}/${products.length}`);
}

// mode "overwrite" replaces the table if it already exists, so re-running is safe.
// (Chroma used upsert; LanceDB stores each table as columnar files, so rewriting is quick for 1,000 rows.)
const db = await connect();
const table = await db.createTable(TABLE, rows, { mode: "overwrite" });

console.log(`\nDone. The table now holds ${await table.countRows()} products in ${DB_DIR}`);
console.log("Its columns:", (await table.schema()).fields.map((f) => `${f.name} (${f.type})`).join(", "));
