// STEP 1: What is an embedding?
//
// An embedding model turns text into a vector (a list of numbers). Texts with
// similar MEANING get vectors that point in similar directions, even if they
// share no words. We measure that with cosine similarity (1.0 = same meaning).
//
// Run: node 01_what_is_an_embedding.js     (or: npm run step1)
import { embed } from "./rag_utils.js";

const sentences = [
  "wireless earbuds with noise cancellation", //       0
  "bluetooth headphones that block outside sound", //  1  same idea, different words
  "a cast iron pan for searing steak", //              2  totally different topic
  "earbuds", //                                        3  shares a word with 0
];

const vectors = await embed(sentences);
console.log(`Each sentence became a vector of ${vectors[0].length} numbers.`);
console.log(`First 8 numbers of sentence 0: [${vectors[0].slice(0, 8).map((x) => x.toFixed(3)).join(", ")}]\n`);

// Vectors are normalized (length 1), so cosine similarity is just the dot product.
const cosine = (a, b) => a.reduce((sum, x, i) => sum + x * b[i], 0);

console.log("Similarity to: 'wireless earbuds with noise cancellation'");
for (const i of [1, 2, 3]) {
  console.log(`  ${cosine(vectors[0], vectors[i]).toFixed(3)}  <- '${sentences[i]}'`);
}

console.log("\nNotice: sentence 1 scores high with almost no shared words. That's semantic search.");
console.log("A keyword search would have missed it completely.");
