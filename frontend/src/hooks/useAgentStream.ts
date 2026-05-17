import { useCallback, useRef, useState } from "react";
import type { AgentEvent } from "../api/sse";
import { parseSseBlock, splitSseBuffer } from "../api/sse";
import { resolveApiUrl } from "../api/url";

export type ToolActivity = {
  name: string;
  status: "running" | "done" | "error";
};

export type StreamState = {
  events: AgentEvent[];
  answer: string;
  streaming: boolean;
  toolActivity: ToolActivity[];
  errorMessage: string | null;
};

/**
 * Posts to /chat and consumes the SSE stream. Stays simple: collects events
 * verbatim and lets the page derive answer text + subgraph from them.
 */
export function useAgentStream(threadId: string) {
  const [state, setState] = useState<StreamState>({
    events: [],
    answer: "",
    streaming: false,
    toolActivity: [],
    errorMessage: null,
  });
  const aborter = useRef<AbortController | null>(null);

  const stop = useCallback(() => {
    aborter.current?.abort();
    setState((prev) => ({ ...prev, streaming: false }));
  }, []);

  const send = useCallback(
    async (message: string) => {
      aborter.current?.abort();
      const ac = new AbortController();
      aborter.current = ac;
      setState({
        events: [],
        answer: "",
        streaming: true,
        toolActivity: [],
        errorMessage: null,
      });
      console.log("[lennygraph] send →", message);
      try {
        const resp = await fetch(resolveApiUrl("/chat", import.meta.env.VITE_API_BASE_URL), {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
          body: JSON.stringify({ message, thread_id: threadId }),
          signal: ac.signal,
        });
        console.log("[lennygraph] response status", resp.status, "ct:", resp.headers.get("content-type"));
        if (!resp.ok || !resp.body) {
          throw new Error(`bad response ${resp.status}`);
        }

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let totalEvents = 0;
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          const next = splitSseBuffer(decoder.decode(value, { stream: true }), buffer);
          buffer = next.buffer;
          for (const block of next.blocks) {
            const ev = parseSseBlock(block);
            if (!ev) continue;
            totalEvents += 1;
            setState((prev) => {
              const next: StreamState = { ...prev, events: [...prev.events, ev] };
              const tokens = extractTokens(ev);
              if (tokens) next.answer = prev.answer + tokens;
              const toolUpdate = extractToolActivity(ev);
              if (toolUpdate) {
                next.toolActivity = applyToolUpdate(prev.toolActivity, toolUpdate);
              }
              if (ev.event === "error") {
                const msg =
                  (ev.data && typeof ev.data === "object" && (ev.data as any).message) ||
                  "Stream error";
                next.errorMessage = String(msg);
              }
              if (ev.event === "done") next.streaming = false;
              return next;
            });
          }
        }
        console.log("[lennygraph] stream end. events:", totalEvents);
      } catch (err) {
        if ((err as Error).name === "AbortError") {
          console.log("[lennygraph] aborted");
        } else {
          console.error("[lennygraph] stream failed:", err);
          setState((prev) => ({
            ...prev,
            errorMessage: (err as Error).message || "Network error",
          }));
        }
      } finally {
        setState((prev) => ({ ...prev, streaming: false }));
      }
    },
    [threadId],
  );

  return { ...state, send, stop };
}

function extractToolActivity(ev: AgentEvent): ToolActivity | null {
  if (ev.event !== "on_tool_start" && ev.event !== "on_tool_end") return null;
  const data = ev.data;
  if (!data || typeof data !== "object") return null;
  const name = (data as any)?.name;
  if (typeof name !== "string") return null;
  return { name, status: ev.event === "on_tool_start" ? "running" : "done" };
}

function applyToolUpdate(prev: ToolActivity[], update: ToolActivity): ToolActivity[] {
  if (update.status === "running") {
    return [...prev, update];
  }
  // Mark the most recent running invocation of this tool as done.
  const idx = [...prev].reverse().findIndex((t) => t.name === update.name && t.status === "running");
  if (idx === -1) return [...prev, update];
  const realIdx = prev.length - 1 - idx;
  const next = [...prev];
  next[realIdx] = { ...next[realIdx], status: "done" };
  return next;
}

function extractTokens(ev: AgentEvent): string | null {
  // Token deltas only land on on_chat_model_stream events from the final agent node.
  // Subagent (researcher/critic/synthesizer) chunks would otherwise flood the chat pane.
  if (ev.event !== "on_chat_model_stream") return null;
  const data = ev.data;
  if (!data || typeof data !== "object") return null;
  const node = data?.metadata?.langgraph_node;
  if (node && node !== "model") return null;
  const chunk = data?.data?.chunk;
  if (!chunk) return null;
  const content = typeof chunk === "string" ? chunk : chunk.content;
  if (typeof content === "string" && content.length > 0) return content;
  // Some providers stream content as an array of {type:"text", text:"..."} parts.
  if (Array.isArray(content)) {
    return content
      .map((part) => (typeof part === "string" ? part : part?.text ?? ""))
      .join("");
  }
  return null;
}
