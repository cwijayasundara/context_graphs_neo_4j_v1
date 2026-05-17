import assert from "node:assert/strict";
import { test } from "node:test";

import { deriveStreamArtifacts } from "./streamArtifacts.ts";

test("builds a citation graph from semantic search tool results", () => {
  const { citations, subgraph } = deriveStreamArtifacts([
    {
      event: "on_tool_end",
      data: {
        data: {
          output: {
            content: JSON.stringify([
              {
                chunk_id: "ep::ada::chunk::18",
                text: "Keep an eye on the environment.",
                episode_id: "ep::ada",
                episode_title: "Ada episode",
              },
            ]),
          },
        },
      },
    },
  ]);

  assert.equal(citations.length, 1);
  assert.deepEqual(
    subgraph?.nodes.map((node) => [node.id, node._labels[0], node.name]),
    [
      ["ep::ada", "Episode", "Ada episode"],
      ["ep::ada::chunk::18", "Chunk", "Chunk 18"],
    ],
  );
  assert.deepEqual(subgraph?.edges, [
    {
      id: "ep::ada->ep::ada::chunk::18",
      type: "HAS_CHUNK",
      start: "ep::ada",
      end: "ep::ada::chunk::18",
    },
  ]);
});

test("adds keyword search nodes to the graph", () => {
  const { subgraph } = deriveStreamArtifacts([
    {
      event: "on_tool_end",
      data: {
        data: {
          output: {
            content: JSON.stringify([
              {
                id: "concept::job change",
                labels: ["Concept"],
                name: "job change",
              },
            ]),
          },
        },
      },
    },
  ]);

  assert.deepEqual(subgraph?.nodes, [
    {
      id: "concept::job change",
      _labels: ["Concept"],
      name: "job change",
    },
  ]);
});
