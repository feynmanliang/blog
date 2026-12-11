import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { excerpt, searchPosts } from "../assets/js/search.mjs";

const posts = JSON.parse(readFileSync(new URL("../public/search-index.json", import.meta.url)));

test("searches the migrated mathematical posts by title and body", () => {
  assert.equal(searchPosts(posts, "Hilbert")[0].title, "Hilbert's Basis Theorem");
  assert.ok(searchPosts(posts, "Noetherian").length >= 2);
  assert.ok(searchPosts(posts, "nilpotent").some((post) => post.url.includes("prime-maximal-ideals")));
});

test("matches tags, ignores case and surrounding whitespace, and requires all terms", () => {
  assert.equal(searchPosts(posts, "  KUBERNETES  ")[0].url.endsWith("/posts/flux-k8s-yaml-ls/"), true);
  assert.ok(searchPosts(posts, "algebra geometry").some((post) => post.url.includes("hilbert-basis")));
  assert.equal(searchPosts(posts, "Hilbert Kubernetes").length, 0);
});

test("handles empty input and unmatched text without returning all posts", () => {
  assert.deepEqual(searchPosts(posts, "  "), []);
  assert.deepEqual(searchPosts(posts, "unfindable-example-query"), []);
  assert.deepEqual(searchPosts(posts, "<script>alert(1)</script>"), []);
});

test("search snippets include each formula once, without hidden LaTeX annotations", () => {
  const post = searchPosts(posts, "nilpotent")[0];
  assert.ok(post.content.includes("ring R is"));
  assert.ok(!post.content.includes("\\bigcap"));
  assert.ok(!post.content.includes("RRR"));
});

test("returns a short excerpt around a body match", () => {
  const content = "Before ".repeat(30) + "needle in the middle " + "after ".repeat(40);
  const result = excerpt({ content }, "needle");
  assert.ok(result.includes("needle"));
  assert.ok(result.startsWith("…"));
  assert.ok(result.endsWith("…"));
  assert.ok(result.length <= 182);
});

test("matches accented text and ranks titles ahead of body-only matches", () => {
  const examples = [
    { title: "An essay", tags: [], content: "About resume writing", date: "2025-01-01" },
    { title: "Résumé", tags: [], content: "An older article", date: "2020-01-01" },
  ];
  assert.equal(searchPosts(examples, "resume")[0].title, "Résumé");
});
