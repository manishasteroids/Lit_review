import React, { useState } from "react";
import { api } from "../api/client.js";

const mono = "'JetBrains Mono',monospace";
const box = {
  border: "1px solid var(--line)", borderRadius: 10, padding: "12px 14px",
  marginBottom: 12, background: "var(--panel)",
};
const input = {
  flex: 1, minWidth: 200, background: "var(--ink)", border: "1px solid var(--line)",
  borderRadius: 8, color: "var(--txt)", padding: "7px 10px", fontSize: 13,
  fontFamily: "'Space Grotesk',sans-serif", outline: "none",
};
const OTHER = "Other";

/* ── Themes: auto-generated groups the researcher can edit ─────────────── */
export function ThemesPanel({
  runId, themes, citeOrder, includedIndices, apiKey, model, busy,
  onThemes, filter, setFilter, groupBy, setGroupBy, confirmAsync,
}) {
  const [editing, setEditing] = useState(false);
  const [working, setWorking] = useState(false);
  const [instruction, setInstruction] = useState("");
  const [newName, setNewName] = useState("");
  const [err, setErr] = useState(null);

  const list = themes?.themes || [];
  const assign = themes?.assignments || {};
  const count = (name) => citeOrder.filter((p) => assign[String(p.idx)] === name).length;
  const unassigned = citeOrder.filter((p) => !assign[String(p.idx)]).length;

  async function commit(next) {
    onThemes(next);
    setErr(null);
    try {
      await api.saveThemes(runId, next.themes, next.assignments);
    } catch (e) {
      setErr(e.message || "Couldn't save your theme edits.");
    }
  }

  async function generate({ regroup }) {
    setWorking(true); setErr(null);
    try {
      const r = await api.makeThemes(runId, {
        includedIndices, instruction: instruction.trim() || undefined,
        regroup, apiKey: apiKey || undefined, model,
      });
      if (!r.themes) throw new Error("Theme grouping didn't return a result. Please try again.");
      onThemes(r.themes);
      setInstruction(""); setFilter(null);
    } catch (e) {
      setErr(e.message);
    } finally {
      setWorking(false);
    }
  }

  async function regenerate() {
    const ok = await confirmAsync(
      "Regenerate the themes from scratch? This replaces your renamed themes and any papers you moved.",
      { danger: true, confirmLabel: "Regenerate" });
    if (ok) generate({ regroup: true });
  }

  function rename(oldName, raw) {
    const name = raw.trim().slice(0, 80);
    if (!name || name === oldName) return;
    if (list.some((t) => t.name.toLowerCase() === name.toLowerCase() && t.name !== oldName)) {
      setErr(`There is already a theme called "${name}".`); return;
    }
    const a = {};
    Object.entries(assign).forEach(([k, v]) => { a[k] = v === oldName ? name : v; });
    if (filter === oldName) setFilter(name);
    commit({ themes: list.map((t) => (t.name === oldName ? { ...t, name } : t)), assignments: a });
  }

  function remove(name) {
    // Its papers fall back to "Other" (created if needed) so nothing is lost.
    let ts = list.filter((t) => t.name !== name);
    if (!ts.some((t) => t.name === OTHER)) ts = [...ts, { name: OTHER, description: "" }];
    const a = {};
    Object.entries(assign).forEach(([k, v]) => { a[k] = v === name ? OTHER : v; });
    if (filter === name) setFilter(null);
    commit({ themes: ts, assignments: a });
  }

  function add() {
    const name = newName.trim().slice(0, 80);
    if (!name) return;
    if (list.some((t) => t.name.toLowerCase() === name.toLowerCase())) {
      setErr(`There is already a theme called "${name}".`); return;
    }
    setNewName("");
    commit({ themes: [...list, { name, description: "" }], assignments: assign });
  }

  // ── nothing yet ──
  if (!list.length) {
    return (
      <div style={{ ...box, display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
        <span style={{ fontSize: 13 }}>Group these papers into themes to see how the sources cluster.</span>
        <button className="btn sm" disabled={busy || working || !citeOrder.length}
          onClick={() => generate({ regroup: true })}>
          {working ? "Grouping…" : "Group into themes"}
        </button>
        {err && <span className="tiny" style={{ color: "#f08a8a" }}>{err}</span>}
      </div>
    );
  }

  return (
    <div style={box}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 8 }}>
        <span className="eyebrow">Themes</span>
        <span className="tiny muted">The Writer will structure the review around these.</span>
        <span style={{ flex: 1 }} />
        <button className={"col-chip" + (groupBy ? " on" : "")} onClick={() => setGroupBy(!groupBy)}>
          Group table by theme
        </button>
        <button className={"col-chip" + (editing ? " on" : "")} onClick={() => setEditing(!editing)}>
          {editing ? "Done editing" : "Edit themes"}
        </button>
      </div>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
        {list.map((t) => {
          const n = count(t.name);
          const on = filter === t.name;
          return editing ? (
            <span key={t.name} style={{ display: "inline-flex", gap: 4, alignItems: "center" }}>
              <input defaultValue={t.name} style={{ ...input, flex: "none", minWidth: 0, width: Math.max(110, t.name.length * 8.5) }}
                onBlur={(e) => rename(t.name, e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()} />
              <span className="tiny muted">{n}</span>
              <button className="pt-chat-btn" title="Delete theme (its papers move to Other)"
                onClick={() => remove(t.name)}>✕</button>
            </span>
          ) : (
            <button key={t.name} className={"col-chip" + (on ? " on" : "")} title={t.description || ""}
              onClick={() => setFilter(on ? null : t.name)}>
              {t.name} · {n}
            </button>
          );
        })}
        {filter && !editing && (
          <button className="pt-chat-btn" onClick={() => setFilter(null)}>show all</button>
        )}
      </div>

      {editing && (
        <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
          <input style={input} placeholder="Add a theme…" value={newName}
            onChange={(e) => setNewName(e.target.value)} onKeyDown={(e) => e.key === "Enter" && add()} />
          <button className="btn ghost sm" onClick={add} disabled={!newName.trim()}>Add theme</button>
        </div>
      )}
      {editing && (
        <div className="tiny muted" style={{ marginTop: 6 }}>
          Rename a theme by editing its name. Move a paper to another theme with the Theme column in the table.
        </div>
      )}
      {unassigned > 0 && (
        <div className="tiny" style={{ marginTop: 8, color: "var(--amber, #b8862f)" }}>
          {unassigned} newly added paper{unassigned > 1 ? "s have" : " has"} no theme yet — click Update analysis to place {unassigned > 1 ? "them" : "it"}.
        </div>
      )}

      <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
        <input style={input} disabled={working}
          placeholder='Adjust the themes, e.g. "split Hindu philosophy into Vedanta and Samkhya"'
          value={instruction} onChange={(e) => setInstruction(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && instruction.trim() && generate({ regroup: false })} />
        <button className="btn ghost sm" disabled={busy || working || !instruction.trim()}
          onClick={() => generate({ regroup: false })}>
          {working ? "Working…" : "Apply"}
        </button>
        <button className="btn ghost sm" disabled={busy || working} onClick={regenerate}
          title="Throw away the current themes and group again from scratch">
          Regenerate
        </button>
      </div>
      {err && <div className="tiny" style={{ color: "#f08a8a", marginTop: 8 }}>{err}</div>}
    </div>
  );
}

/* ── Refine: tell Sift how to adjust the list; confirm before anything changes ── */
export function RefinePanel({ runId, citeOrder, includedIndices, apiKey, model, busy, onRemove, onAdd }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [proposal, setProposal] = useState(null);
  const [rm, setRm] = useState(new Set());
  const [ad, setAd] = useState(new Set());
  const [applying, setApplying] = useState(null);   // "Adding 2/5…"
  const [err, setErr] = useState(null);
  const [report, setReport] = useState(null);

  async function suggest() {
    if (!text.trim()) return;
    setLoading(true); setErr(null); setProposal(null); setReport(null);
    try {
      const r = await api.refineSources(runId, text.trim(), includedIndices, apiKey || undefined, model);
      setProposal(r);
      setRm(new Set((r.remove || []).map((x) => x.idx)));
      setAd(new Set((r.add || []).map((_, i) => i)));
    } catch (e) {
      setErr(e.message);
    } finally {
      setLoading(false);
    }
  }

  const flip = (set, setter, v) => {
    const n = new Set(set); n.has(v) ? n.delete(v) : n.add(v); setter(n);
  };

  async function apply() {
    const toRemove = [...rm];
    const toAdd = (proposal.add || []).filter((_, i) => ad.has(i));
    setErr(null);
    if (toRemove.length) onRemove(toRemove);
    const failed = [];
    for (let i = 0; i < toAdd.length; i++) {
      setApplying(`Adding ${i + 1} of ${toAdd.length}…`);
      try { await onAdd(toAdd[i]); } catch (e) { failed.push(toAdd[i].title || "a paper"); }
    }
    setApplying(null);
    setReport(
      `${toRemove.length} removed, ${toAdd.length - failed.length} added` +
      (failed.length ? `, ${failed.length} couldn't be added (${failed.slice(0, 2).join("; ")}${failed.length > 2 ? "…" : ""})` : "") +
      ". Click Update analysis to refresh the synthesis and themes.");
    setProposal(null); setText("");
  }

  if (!open) {
    return (
      <div style={{ marginBottom: 12 }}>
        <button className="btn ghost sm" onClick={() => setOpen(true)} disabled={busy}>
          Refine this list with a prompt
        </button>
        {report && <span className="tiny" style={{ marginLeft: 10, color: "var(--green, #2e9e5b)" }}>{report}</span>}
      </div>
    );
  }

  const nothing = proposal && !(proposal.remove || []).length && !(proposal.add || []).length;
  return (
    <div style={box}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <span className="eyebrow">Refine sources</span>
        <span className="tiny muted">Say what's off — you review the changes before anything is applied.</span>
        <span style={{ flex: 1 }} />
        <button className="pt-chat-btn" onClick={() => setOpen(false)} disabled={!!applying}>close</button>
      </div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <input style={input} disabled={loading || !!applying}
          placeholder='e.g. "more on Advaita Vedanta", "drop anything before 2010", "remove the physics-only papers"'
          value={text} onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && suggest()} />
        <button className="btn sm" disabled={loading || !!applying || busy || !text.trim()} onClick={suggest}>
          {loading ? "Thinking & searching…" : "Suggest changes"}
        </button>
      </div>
      {err && <div className="tiny" style={{ color: "#f08a8a", marginTop: 8 }}>{err}</div>}

      {proposal && (
        <div style={{ marginTop: 12 }}>
          {proposal.summary && <div style={{ fontSize: 13, marginBottom: 8 }}>{proposal.summary}</div>}
          {nothing && <div className="tiny muted">No changes found for that instruction. Try rewording it.</div>}

          {(proposal.remove || []).length > 0 && (
            <div style={{ marginBottom: 10 }}>
              <div className="eyebrow" style={{ marginBottom: 4 }}>Remove ({rm.size}/{proposal.remove.length})</div>
              {proposal.remove.map((r) => (
                <label key={r.idx} style={{ display: "flex", gap: 8, fontSize: 12.5, padding: "3px 0", cursor: "pointer" }}>
                  <input type="checkbox" checked={rm.has(r.idx)} onChange={() => flip(rm, setRm, r.idx)} />
                  <span><b style={{ fontWeight: 500 }}>{r.title}</b>
                    {r.reason && <span className="muted"> — {r.reason}</span>}</span>
                </label>
              ))}
            </div>
          )}

          {(proposal.add || []).length > 0 && (
            <div style={{ marginBottom: 10 }}>
              <div className="eyebrow" style={{ marginBottom: 4 }}>Add ({ad.size}/{proposal.add.length})</div>
              {proposal.add.map((p, i) => (
                <label key={i} style={{ display: "flex", gap: 8, fontSize: 12.5, padding: "3px 0", cursor: "pointer" }}>
                  <input type="checkbox" checked={ad.has(i)} onChange={() => flip(ad, setAd, i)} />
                  <span><b style={{ fontWeight: 500 }}>{p.title}</b>
                    <span className="muted"> — {p.authors || "—"} · {p.year || "—"} · {p.venue || p.source || ""}</span></span>
                </label>
              ))}
              <div className="tiny muted" style={{ marginTop: 4 }}>
                Each added paper is read and summarised, so many at once takes a minute.
              </div>
            </div>
          )}

          {!nothing && (
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <button className="btn sm" disabled={!!applying || (rm.size === 0 && ad.size === 0)} onClick={apply}>
                {applying || `Apply ${rm.size + ad.size} change${rm.size + ad.size === 1 ? "" : "s"}`}
              </button>
              <button className="btn ghost sm" disabled={!!applying} onClick={() => setProposal(null)}>Discard</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
