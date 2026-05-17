import { useMemo, useState, type CSSProperties } from "react";
import { Chat } from "./components/Chat";
import { GraphCanvas } from "./components/GraphCanvas";
import { CitationPanel } from "./components/CitationPanel";
import { useAgentStream } from "./hooks/useAgentStream";
import { deriveStreamArtifacts } from "./api/streamArtifacts";
import {
  DEFAULT_LAYOUT_WIDTHS,
  type LayoutPane,
  type LayoutWidths,
  normalizeLayoutWidths,
  resizeLayoutPane,
} from "./api/layout";

const BUILD_STAMP = "v0.3 · resizable-graph";
const LAYOUT_STORAGE_KEY = "lennygraph.layoutWidths";

function readStoredLayout(): LayoutWidths {
  try {
    const raw = window.localStorage.getItem(LAYOUT_STORAGE_KEY);
    return normalizeLayoutWidths(raw ? JSON.parse(raw) : null);
  } catch {
    return DEFAULT_LAYOUT_WIDTHS;
  }
}

export function App() {
  const [threadId] = useState(() => `t-${Date.now()}`);
  const [layoutWidths, setLayoutWidths] = useState(readStoredLayout);
  const [graphExpanded, setGraphExpanded] = useState(false);
  const stream = useAgentStream(threadId);

  // Derive citations + subgraph from streamed events. Wrapped to ensure a single
  // bad event can't crash the whole UI.
  const { citations, subgraph } = useMemo(() => {
    try {
      return deriveStreamArtifacts(stream.events);
    } catch (err) {
      console.warn("[lennygraph] subgraph derivation skipped:", err);
      return { citations: [], subgraph: null };
    }
  }, [stream.events]);

  function setAndStoreLayout(next: LayoutWidths) {
    setLayoutWidths(next);
    window.localStorage.setItem(LAYOUT_STORAGE_KEY, JSON.stringify(next));
  }

  function startResize(pane: LayoutPane, startX: number) {
    const startWidths = layoutWidths;

    function handlePointerMove(event: PointerEvent) {
      setAndStoreLayout(resizeLayoutPane(startWidths, pane, event.clientX - startX));
    }

    function handlePointerUp() {
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", handlePointerUp);
      document.body.classList.remove("resizing-layout");
    }

    document.body.classList.add("resizing-layout");
    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", handlePointerUp, { once: true });
  }

  function resetLayout() {
    setAndStoreLayout(DEFAULT_LAYOUT_WIDTHS);
  }

  return (
    <div
      className={`app ${graphExpanded ? "graph-focus" : ""}`}
      style={{
        "--chat-width": `${layoutWidths.chat}px`,
        "--citations-width": `${layoutWidths.citations}px`,
      } as CSSProperties}
    >
      <div className="topbar">
        <span>LennyGraph — context graph over Lenny's Podcast</span>
        <span className="build-stamp">{BUILD_STAMP}</span>
      </div>
      <Chat className="chat-pane" state={stream} onSend={stream.send} onStop={stream.stop} />
      <button
        type="button"
        className="layout-resizer left-resizer"
        aria-label="Resize chat and graph panes"
        title="Drag to resize. Double-click to reset."
        onPointerDown={(event) => {
          event.preventDefault();
          startResize("chat", event.clientX);
        }}
        onDoubleClick={resetLayout}
      />
      <GraphCanvas
        subgraph={subgraph}
        expanded={graphExpanded}
        onToggleExpanded={() => setGraphExpanded((expanded) => !expanded)}
      />
      <button
        type="button"
        className="layout-resizer right-resizer"
        aria-label="Resize graph and citations panes"
        title="Drag to resize. Double-click to reset."
        onPointerDown={(event) => {
          event.preventDefault();
          startResize("citations", event.clientX);
        }}
        onDoubleClick={resetLayout}
      />
      <CitationPanel className="citations-pane" citations={citations} />
    </div>
  );
}
