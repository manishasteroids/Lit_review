"""
Theme Classifier
-----------------
Groups the papers in a review into a few named themes (e.g. "Quantum physics &
ontology", "Kantian / Aristotelian frameworks", "Vedanta").

Three modes, one prompt family:
  * generate  - no themes yet: propose 3-7 themes from the research question and
                the papers, then assign every paper to one.
  * regroup   - themes exist, user typed an instruction ("split Hindu philosophy
                into Vedanta and Samkhya"): revise the theme set and reassign.
  * assign    - themes are fixed (user edited them): only place the papers that
                don't have a theme yet (newly added sources).

Output shape (stored on the run and in the saved session):
  {"themes": [{"name": str, "description": str}], "assignments": {"<idx>": "<theme name>"}}
"""
from agents.base import Agent

OTHER = "Other"
MAX_THEMES = 12


def _snippet(p: dict, e: dict) -> str:
    text = (p.get("abstract") or e.get("finding") or e.get("contribution") or "").strip()
    return text[:240].replace("\n", " ")


def normalize(result: dict | None, papers: list[dict]) -> dict:
    """Coerce a model answer into the stored shape: unique theme names and every
    paper assigned to a known theme (unknown/missing -> 'Other')."""
    result = result if isinstance(result, dict) else {}
    themes, seen = [], set()
    for t in result.get("themes") or []:
        if isinstance(t, str):
            t = {"name": t}
        name = str((t or {}).get("name") or "").strip()[:80]
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        themes.append({"name": name, "description": str((t or {}).get("description") or "").strip()[:300]})
        if len(themes) >= MAX_THEMES:
            break
    names = {t["name"].lower(): t["name"] for t in themes}
    raw = result.get("assignments") or {}
    assignments: dict[str, str] = {}
    for p in papers:
        key = str(p["idx"])
        canon = names.get(str(raw.get(key) or "").strip().lower())
        assignments[key] = canon or OTHER
    if any(v == OTHER for v in assignments.values()) and OTHER.lower() not in names:
        themes.append({"name": OTHER, "description": "Papers that don't fit the other themes."})
    return {"themes": themes, "assignments": assignments}


class ThemeClassifierAgent(Agent):
    name = "theme_classifier"

    SYSTEM = (
        "You organise the papers of a literature review into themes a researcher would use as "
        "section headings. Themes must be specific to THIS research question (not generic like "
        "'Methods'), mutually distinct, and each should hold at least 2 papers where possible. "
        "Theme names are short (2-6 words). Respond ONLY with JSON, no markdown: "
        '{"themes":[{"name":"...","description":"one sentence on what belongs here"}],'
        '"assignments":{"<paper idx>":"<exact theme name>"}}. '
        "Every paper idx given must appear in assignments, with exactly one theme."
    )

    def run(self, topic: str, papers: list[dict], extractions_by_idx: dict | None = None,
            themes: list[dict] | None = None, instruction: str | None = None,
            fixed: bool = False) -> dict:
        extractions_by_idx = extractions_by_idx or {}
        lines = [
            f"[{p['idx']}] {p.get('title', '')} ({p.get('year', '?')}) - "
            f"{_snippet(p, extractions_by_idx.get(p['idx'], {}))}"
            for p in papers
        ]
        parts = [f"Research question: {topic}", "Papers:", *lines]
        if themes:
            listing = "; ".join(f"{t['name']}" + (f" ({t['description']})" if t.get("description") else "")
                                for t in themes)
            if fixed:
                parts.append(f"Use ONLY these themes, exactly as named: {listing}. "
                             f"If a paper truly fits none, use \"{OTHER}\".")
            else:
                parts.append(f"Current themes: {listing}. Revise them as instructed below, keeping "
                             "names that still make sense.")
        if instruction:
            parts.append(f"Researcher's instruction (follow it): {instruction.strip()[:600]}")
        budget = 700 + 45 * len(papers)
        out = self.llm.call_json(user_text="\n".join(parts), system=self.SYSTEM,
                                 max_tokens=min(budget, 6000))
        return normalize(out, papers)
