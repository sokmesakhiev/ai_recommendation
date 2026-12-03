// STEP 4: Full RAG = Retrieve + Augment + Generate.
//
//   Retrieve: find the most relevant products with vector search (step 3)
//   Augment:  paste those products into the prompt as context   (rag_utils.buildPrompt)
//   Generate: ask Claude to recommend from ONLY those products   (rag_utils.recommend)
//
// Why not just ask Claude directly? Claude doesn't know YOUR catalog, prices or
// stock. Retrieval grounds the answer in your real data, and keeps the prompt
// small (8 products instead of all 1,000).
//
// Setup: ant auth login     (or: export ANTHROPIC_API_KEY=sk-ant-...)
// Usage: node 04_rag_recommend.js "I'm starting to hike and want to stay dry, budget around $150"
import { buildPrompt, recommend, search } from "./rag_utils.js";

const query = process.argv.slice(2).join(" ") || "I work from home and my back hurts after long days";

// 1) RETRIEVE
const hits = await search(query, { n: 8, where: "in_stock = true" });
console.log("Retrieved candidates:");
for (const h of hits) console.log(`  [${h.similarity.toFixed(2)}] ${h.id} ${h.name} $${h.price}`);

// 2) AUGMENT  -  uncomment to see exactly what Claude receives
// console.log(buildPrompt(query, hits));

// 3) GENERATE
console.log("\nClaude's recommendation:\n");
console.log(await recommend(query, hits));
