"""
Source Refiner
---------------
Turns a researcher's follow-up instruction about the paper list ("drop anything
before 2010", "I need more on Advaita Vedanta", "remove the physics-only ones")
into a concrete proposal: which current papers to drop, and which new search
queries to run for papers to add. Nothing is applied here - the caller shows the
proposal and the researcher confirms.
"""
from agents.base import Agent


class SourceRefinerAgent(Agent):
    name = "source_refiner"

    SYSTEM = (
        "You help a researcher fine-tune the list of papers for a literature review. Given the "
        "research question, the current papers, and the researcher's instruction, decide (a) which "
        "CURRENT papers should be removed to satisfy the instruction and (b) which new academic "
        "search queries would find papers to ADD. Only remove papers the instruction clearly "
        "implies; when it only asks for more, remove nothing. Queries are 3-8 word phrases "
        "searchable in Semantic Scholar/OpenAlex/arXiv/PubMed, at most 4, empty if nothing should "
        "be added. Respond ONLY with JSON, no markdown: "
        '{"summary":"one sentence on what you will do","remove":[{"idx":number,"reason":"short"}],'
        '"queries":["..."],"min_year":number or null,"max_year":number or null}. '
        "min_year/max_year apply only to NEW papers and only if the instruction states a date range."
    )

    def run(self, topic: str, instruction: str, papers: list[dict]) -> dict:
        lines = [f"[{p['idx']}] {p.get('title', '')} ({p.get('year', '?')})" for p in papers]
        prompt = (f"Research question: {topic}\n\nCurrent papers:\n" + "\n".join(lines) +
                  f"\n\nResearcher's instruction: {instruction.strip()[:800]}")
        out = self.llm.call_json(user_text=prompt, system=self.SYSTEM,
                                 max_tokens=700 + 25 * len(papers))
        out = out if isinstance(out, dict) else {}
        valid = {p["idx"] for p in papers}
        remove, seen = [], set()
        for r in out.get("remove") or []:
            try:
                i = int(r.get("idx"))
            except (TypeError, ValueError, AttributeError):
                continue
            if i in valid and i not in seen:
                seen.add(i)
                remove.append({"idx": i, "reason": str(r.get("reason") or "")[:160]})

        def _year(v):
            try:
                y = int(v)
                return y if 1500 <= y <= 2100 else None
            except (TypeError, ValueError):
                return None

        queries = [str(q).strip() for q in (out.get("queries") or []) if str(q).strip()][:4]
        return {"summary": str(out.get("summary") or "")[:300], "remove": remove, "queries": queries,
                "min_year": _year(out.get("min_year")), "max_year": _year(out.get("max_year"))}
