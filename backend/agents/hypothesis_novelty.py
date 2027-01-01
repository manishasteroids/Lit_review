"""
Hypothesis Novelty Verifier
----------------------------
Diagram node: "Prior-art check against the broader literature"

The Critic's "novelty" score only compares a hypothesis with the small corpus it
was generated from. A hypothesis can score high there while something close
already exists in the wider literature, simply because that paper wasn't one of
the sources. This agent checks the broader literature.

How (changed from the first version):
  1. `make_queries` turns the hypothesis into 3 short, searchable queries. The
     old code searched on the hypothesis sentence, which is too long for keyword
     APIs, so the search silently fell back to the review's topic and returned a
     handful of generic papers.
  2. The caller runs those queries against the real databases (a much wider pool).
  3. `run` asks a skeptical LLM for a verdict AND the closest existing papers,
     each with a one-line statement of how the hypothesis differs.

The wording is deliberate: this never certifies a hypothesis as "novel". The most
it says is "no close match found among N papers searched" - a limited search can
miss things, and independent evaluations of AI-scientist tools found their novelty
checks often labelled known ideas as new.

Being in the same research area is NOT prior art; testing the same specific
mechanism or claim is, and a false "prior art found" would wrongly kill a good
hypothesis, so the prompt requires a substantive match for that verdict.
"""
import json

from agents.base import Agent

MAX_CLOSEST = 3


class HypothesisNoveltyAgent(Agent):
    name = "hypothesis_novelty"

    QUERY_SYSTEM = (
        "Turn a research hypothesis into 3 short academic search queries (3-8 words each) that "
        "would find the closest existing papers: one on the core claim or mechanism, one on the "
        "method or approach, one using alternative terminology a different field might use. "
        'Respond ONLY with JSON: {"queries":["...","...","..."]}'
    )

    SYSTEM = (
        "You are checking whether a proposed research hypothesis already exists in the published "
        "literature. You are given the hypothesis and candidate papers (title/year/venue/abstract) "
        "from a live search. Two jobs. "
        "(1) Decide whether any candidate already proposes or tests essentially the same core "
        "claim or mechanism - not merely the same topic. Sharing a topic is NOT prior art. Be "
        "skeptical of keyword matches; when in doubt, prefer prior_art_found:false. "
        "(2) Pick up to 3 candidates that are CLOSEST to the hypothesis (even if none is a true "
        "match) and for each say how it relates and, in one plain sentence, what the hypothesis "
        "adds or does differently. Use only the candidates given; never invent papers. "
        'Respond ONLY with JSON (no markdown): {"prior_art_found":true or false,'
        '"closest_papers":[{"index":<candidate index>,"relation":"same idea" or "overlaps" or '
        '"related background","difference":"one sentence: what this hypothesis does differently"}],'
        '"novelty_note":"1-2 plain sentences: what is still distinct here, or what the closest '
        'work already covers. Never call the hypothesis novel outright."}'
    )

    def make_queries(self, hypothesis: dict) -> list[str]:
        """3 searchable queries for this hypothesis; [] on any failure (the caller
        then falls back to the hypothesis text)."""
        try:
            out = self.llm.call_json(
                user_text=json.dumps({"hypothesis": hypothesis.get("hypothesis"),
                                      "summary": hypothesis.get("summary")}),
                system=self.QUERY_SYSTEM, max_tokens=200)
            qs = (out or {}).get("queries") if isinstance(out, dict) else None
            return [str(q).strip() for q in (qs or []) if str(q).strip()][:3]
        except Exception:  # noqa: BLE001
            return []

    def run(self, topic: str, hypothesis: dict, candidates: list[dict]) -> dict:
        """Returns {"prior_art_found", "closest_match", "closest_papers":[{title,year,
        url,relation,difference}], "novelty_note", "searched"}. `searched` is how many
        candidate papers the search returned (0 = the search itself came up empty)."""
        if not candidates:
            return {
                "prior_art_found": False, "closest_match": None, "closest_papers": [],
                "novelty_note": "The literature search returned no closely related papers to "
                                "check against, so this is unchecked rather than confirmed new.",
                "searched": 0,
            }
        compact = [
            {"index": i, "title": c.get("title"), "year": c.get("year"), "venue": c.get("venue"),
             "abstract": (c.get("abstract") or "")[:500]}
            for i, c in enumerate(candidates)
        ]
        try:
            out = self.llm.call(
                user_text=(
                    f"Research topic: {topic}\n\n"
                    f"Proposed hypothesis:\n"
                    f"{json.dumps({'hypothesis': hypothesis.get('hypothesis'), 'rationale': hypothesis.get('rationale')})}\n\n"
                    f"Candidate papers from a live literature search:\n{json.dumps(compact)}"
                ),
                system=self.SYSTEM,
                max_tokens=900,
            )
            result = self.llm.parse_json(out)
            if not (isinstance(result, dict) and "prior_art_found" in result):
                raise ValueError("no verdict in model output")
            papers = []
            for cp in (result.get("closest_papers") or [])[:MAX_CLOSEST]:
                try:
                    c = candidates[int(cp.get("index"))]
                except (TypeError, ValueError, IndexError, AttributeError):
                    continue
                papers.append({
                    "title": c.get("title"), "year": c.get("year"), "url": c.get("url"),
                    "relation": str(cp.get("relation") or "related background")[:40],
                    "difference": str(cp.get("difference") or "")[:300],
                })
            found = bool(result.get("prior_art_found")) and bool(papers)
            return {
                "prior_art_found": found,
                # kept for older saved runs / the legacy badge: the single closest paper
                "closest_match": ({"title": papers[0]["title"], "year": papers[0]["year"],
                                   "url": papers[0]["url"], "why_similar": papers[0]["difference"]}
                                  if found else None),
                "closest_papers": papers,
                "novelty_note": str(result.get("novelty_note") or "")[:500],
                "searched": len(candidates),
            }
        except Exception as e:  # noqa: BLE001
            import traceback; traceback.print_exc()
            return {
                "prior_art_found": False, "closest_match": None, "closest_papers": [],
                "novelty_note": f"Novelty check could not be completed: {e}",
                "searched": len(candidates),
            }
