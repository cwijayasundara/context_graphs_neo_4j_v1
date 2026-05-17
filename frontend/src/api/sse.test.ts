import assert from "node:assert/strict";
import { test } from "node:test";

import { parseSseBlock, splitSseBuffer } from "./sse.ts";

test("splits SSE frames with CRLF separators", () => {
  const result = splitSseBuffer('event: ping\r\ndata: {"ok": true}\r\n\r\n', "");

  assert.deepEqual(result.blocks, ['event: ping\ndata: {"ok": true}']);
  assert.equal(result.buffer, "");
});

test("parses SSE event data", () => {
  assert.deepEqual(parseSseBlock('event: ping\ndata: {"ok": true}'), {
    event: "ping",
    data: { ok: true },
  });
});
