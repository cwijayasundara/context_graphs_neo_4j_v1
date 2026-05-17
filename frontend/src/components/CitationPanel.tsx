import type { Citation } from "../api/client";

export function CitationPanel({
  citations,
  className = "",
}: {
  citations: Citation[];
  className?: string;
}) {
  return (
    <div className={`pane ${className}`.trim()}>
      <div className="citations">
        {!citations.length && <div className="muted">Citations referenced by the answer appear here.</div>}
        {citations.map((c) => (
          <div className="citation" key={c.chunk_id}>
            <div className="ep">
              {c.episode_title} — chunk {c.chunk_id.split("::").pop()}
            </div>
            <div>{c.text.slice(0, 240)}{c.text.length > 240 ? "…" : ""}</div>
            {c.episode_url && (
              <a className="muted" href={c.episode_url} target="_blank" rel="noreferrer">
                Open episode
              </a>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
