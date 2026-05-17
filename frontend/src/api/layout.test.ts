import assert from "node:assert/strict";
import { test } from "node:test";

import {
  DEFAULT_LAYOUT_WIDTHS,
  clampLayoutWidth,
  resizeLayoutPane,
} from "./layout.ts";

test("clamps pane widths to their configured bounds", () => {
  assert.equal(clampLayoutWidth("chat", 180), 260);
  assert.equal(clampLayoutWidth("chat", 720), 560);
  assert.equal(clampLayoutWidth("citations", 200), 240);
  assert.equal(clampLayoutWidth("citations", 700), 520);
});

test("resizes the chat pane from the left divider movement", () => {
  assert.deepEqual(
    resizeLayoutPane(DEFAULT_LAYOUT_WIDTHS, "chat", 80),
    { chat: 440, citations: 320 },
  );
  assert.deepEqual(
    resizeLayoutPane(DEFAULT_LAYOUT_WIDTHS, "chat", -200),
    { chat: 260, citations: 320 },
  );
});

test("resizes the citations pane opposite to right divider movement", () => {
  assert.deepEqual(
    resizeLayoutPane(DEFAULT_LAYOUT_WIDTHS, "citations", -60),
    { chat: 360, citations: 380 },
  );
  assert.deepEqual(
    resizeLayoutPane(DEFAULT_LAYOUT_WIDTHS, "citations", 200),
    { chat: 360, citations: 240 },
  );
});
