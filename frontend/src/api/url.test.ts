import assert from "node:assert/strict";
import { test } from "node:test";

import { resolveApiUrl } from "./url.ts";

test("keeps relative API paths when no base URL is configured", () => {
  assert.equal(resolveApiUrl("/chat"), "/chat");
});

test("joins configured API base URLs with paths", () => {
  assert.equal(resolveApiUrl("/chat", "http://localhost:8000"), "http://localhost:8000/chat");
  assert.equal(resolveApiUrl("chat", "http://localhost:8000/"), "http://localhost:8000/chat");
});
