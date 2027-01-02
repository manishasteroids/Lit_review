import { useState } from "react";

// Keeps the original prompt visible once a run has started (the input form
// is hidden after "Run pipeline"), so users can always confirm what was asked.
export default function PromptBanner({ topic }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const text = (topic || "").trim();
  if (!text) return null;
  const long = text.length > 220 || text.includes("\n");

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch { /* clipboard unavailable */ }
  };

  return (
    <div
      style={{
        marginBottom: 16, padding: "10px 14px", borderRadius: 10,
        background: "var(--panel, rgba(255,255,255,.04))",
        border: "1px solid var(--line, rgba(255,255,255,.12))",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 4 }}>
        <span className="muted tiny" style={{ textTransform: "uppercase", letterSpacing: ".06em" }}>
          Your prompt
        </span>
        <span style={{ display: "flex", gap: 6 }}>
          {long && (
            <button className="btn ghost sm" onClick={() => setOpen((o) => !o)}>
              {open ? "Show less" : "Show full prompt"}
            </button>
          )}
          <button className="btn ghost sm" onClick={copy}>{copied ? "Copied" : "Copy"}</button>
        </span>
      </div>
      <div
        style={{
          fontSize: 13.5, lineHeight: 1.5, whiteSpace: "pre-wrap", overflowWrap: "anywhere",
          ...(long && !open ? { display: "-webkit-box", WebkitLineClamp: 3, WebkitBoxOrient: "vertical", overflow: "hidden" } : {}),
        }}
      >
        {text}
      </div>
    </div>
  );
}
