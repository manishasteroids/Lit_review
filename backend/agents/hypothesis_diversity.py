"""
Hypothesis Diversity Pass
--------------------------
The designer is asked for several "distinct" hypotheses, but models still return
near-duplicates (the same idea with different wording or a different dataset).
Ranking six variants of one idea wastes the tournament and the reader's time.

This agent groups the candidate hypotheses by their CORE IDEA, names each group
as a short "direction", and keeps the single strongest member of each group. Only
the kept hypotheses go on to the critic, novelty check and ranking.

Conservative by design: it only merges hypotheses that make essentially the same
claim, and if the model's answer is unusable, nothing is dropped.
"""
import json

from agents.base import Agent


def plan_keep(result, n: int, cap: int) -> list[dict]:
    """Validate a model answer into [{"label", "keep", "members"}] covering
    each candidate index 0..n-1 exactly once. Anything missing becomes its own
    singleton direction, so a sloppy answer can never lose a hypothesis."""
    clusters, seen = [], set()
    raw = (result or {}).get("clusters") if isinstance(result, dict) else None
    for c in raw or []:
        if not isinstance(c, dict):
            continue
        members = []
        for m in c.get("members") or []:
            try:
                m = int(m)
            except (TypeError, ValueError):
                continue
            if 0 <= m < n and m not in seen:
                seen.add(m)
                members.append(m)
        if not members:
            continue
        try:
            keep = int(c.get("keep"))
        except (TypeError, ValueError):
            keep = members[0]
        if keep not in members:
            keep = members[0]
        clusters.append({"label": str(c.get("label") or "").strip()[:80], "keep": keep, "members": members})
    for i in range(n):
        if i not in seen:
            clusters.append({"label": "", "keep": i, "members": [i]})
    # Respect the cap: drop the trailing directions only if we're over it.
    clusters.sort(key=lambda c: c["keep"])
    return clusters[:cap]


class HypothesisDiversityAgent(Agent):
    name = "hypothesis_diversity"

    SYSTEM = (
        "You are curating a set of candidate research hypotheses so the researcher sees genuinely "
        "different directions, not variations of one idea. Group the candidates by their CORE IDEA: "
        "two hypotheses belong together only if they make essentially the same claim or test the "
        "same mechanism (different wording, dataset or parameter values does not make them "
        "different). Give each group a short plain 'direction' label (2-6 words). In each group, "
        "choose the single strongest member to keep: the clearest claim, best grounded in the "
        "papers, and most testable. Every candidate index must appear in exactly one group. "
        "Respond ONLY with JSON, no markdown: "
        '{"clusters":[{"label":"direction name","members":[indices],"keep":index,'
        '"reason":"one short sentence on why this one is kept"}]}'
    )

    def run(self, topic: str, hypotheses: list[dict], cap: int) -> list[dict]:
        n = len(hypotheses)
        if n < 2:
            return [{"label": "", "keep": i, "members": [i]} for i in range(n)]
        compact = [{"index": i, "hypothesis": h.get("hypothesis"), "rationale": h.get("rationale")}
                   for i, h in enumerate(hypotheses)]
        try:
            out = self.llm.call_json(
                user_text=f"Research topic: {topic}\n\nCandidates:\n{json.dumps(compact)}",
                system=self.SYSTEM, max_tokens=900 + 120 * n)
        except Exception:  # noqa: BLE001 - never lose hypotheses over a curation hiccup
            import traceback; traceback.print_exc()
            out = None
        return plan_keep(out, n, cap)
