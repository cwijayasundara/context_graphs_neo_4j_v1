import { FormEvent, useEffect, useRef, useState } from "react";
import { StreamState } from "../hooks/useAgentStream";

export function Chat({
  state,
  onSend,
  onStop,
  className = "",
}: {
  state: StreamState;
  onSend: (message: string) => void;
  onStop?: () => void;
  className?: string;
}) {
  const [input, setInput] = useState("");
  const [history, setHistory] = useState<{ role: "user" | "assistant"; text: string }[]>([]);
  const listRef = useRef<HTMLDivElement | null>(null);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || state.streaming) return;
    setHistory((h) => [...h, { role: "user", text }]);
    onSend(text);
    setInput("");
  }

  // Auto-scroll on new content.
  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [state.answer, state.toolActivity.length, history.length]);

  const displayed = [...history];
  if (state.streaming || state.answer) {
    displayed.push({ role: "assistant", text: state.answer });
  }

  const lastToolBlock = (state.streaming || state.answer) ? (
    <div className="tool-activity">
      {state.toolActivity.length === 0 && state.streaming && !state.answer && (
        <span className="muted">Thinking…</span>
      )}
      {state.toolActivity.slice(-5).map((t, i) => (
        <span key={i} className={`tool-chip ${t.status}`}>
          {t.status === "running" ? "▸" : "✓"} {t.name}
        </span>
      ))}
    </div>
  ) : null;

  return (
    <div className={`pane ${className}`.trim()}>
      <div className="chat-list" ref={listRef}>
        {displayed.map((m, i) => (
          <div key={i} className={`chat-message ${m.role}`}>
            {m.text || (m.role === "assistant" && state.streaming ? "…" : "")}
          </div>
        ))}
        {lastToolBlock}
        {state.errorMessage && (
          <div className="chat-error">⚠ {state.errorMessage}</div>
        )}
        {!displayed.length && (
          <div className="muted">Ask about Lenny's Podcast — e.g. "What is a curiosity loop?"</div>
        )}
      </div>
      <form className="chat-input" onSubmit={handleSubmit}>
        <input
          placeholder="Ask the context graph…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={state.streaming}
        />
        {state.streaming && onStop ? (
          <button type="button" className="stop" onClick={onStop}>
            Stop
          </button>
        ) : (
          <button type="submit" disabled={state.streaming || !input.trim()}>
            Send
          </button>
        )}
      </form>
    </div>
  );
}
