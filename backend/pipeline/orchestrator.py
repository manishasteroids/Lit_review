"""
Orchestrator
-------------
Holds the state for one review run and calls agents in the order from the
diagram: reformulate -> search -> [human filter] -> extract -> synthesize
-> write -> evaluate. Each stage is its own method so the API can expose
them one at a time, pausing for the Paper Filter human-in-the-loop step.
 
State is in-memory only (a dict keyed by run_id) — fine for a single
process / demo. Swap `RUNS` for Redis or Postgres to survive restarts.
"""
import uuid
from dataclasses import dataclass, field
from typing import Optional
 
from agents.academic_search import AcademicSearchAgent
from agents.critic_synthesizer import CriticSynthesizerAgent
from agents.evaluator import EvaluatorAgent
from agents.paper_filter import PaperFilterAgent
from agents.query_reformulator import QueryReformulator
from agents.reader_extractor import ReaderExtractorAgent
from agents.writer import WriterAgent
from agents.theme_classifier import ThemeClassifierAgent
from agents.source_refiner import SourceRefinerAgent
from core.config import settings
from core.llm_client import LLMClient
from pipeline.data_analysis import comparison_table, year_distribution
from pipeline.knowledge_graph import build_knowledge_graph, find_bridge_candidates

from agents.experiment_designer import ExperimentDesignerAgent
from agents.hypothesis_critic import HypothesisCriticAgent
 
 
@dataclass
class RunState:
    run_id: str
    topic: str
    reform: Optional[dict] = None
    papers: list[dict] = field(default_factory=list)
    approved_papers: list[dict] = field(default_factory=list)
    extractions: list[dict] = field(default_factory=list)
    synthesis: Optional[dict] = None
    sections: dict = field(default_factory=dict)
    eval_result: Optional[dict] = None
    experiment_plan: Optional[dict] = None
    experiment_critique: Optional[dict] = None
    experiment_iterations: list[dict] = field(default_factory=list)  # refinement history, oldest first
    experiment_debate: dict = field(default_factory=dict)  # hypothesis index (str) -> list of {argument, stance, response}
    experiment_kg_bridges: list[dict] = field(default_factory=list)  # see pipeline/knowledge_graph.find_bridge_candidates
    stage: str = "query"
    mode: Optional[str] = None      # search mode, so later stages reuse its models
    extract_stats: Optional[dict] = None   # full-text coverage for Deep runs
    prev_search: Optional[dict] = None  # one-level undo for Filter-stage "refine the search"
    themes: Optional[dict] = None   # {"themes":[{name,description}], "assignments":{"<idx>": name}} - see agents/theme_classifier
    slide_images: dict = field(default_factory=dict)  # section key -> generated image bytes (opt-in, cached so repeat exports don't re-charge)
    slide_bullets: dict = field(default_factory=dict)  # section key -> Gemini-written slide bullets (cached so repeat pptx exports don't re-call Gemini)


RUNS: dict[str, RunState] = {}
 
 
class SiftPipeline:
    """One instance per request; agents are cheap to construct."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None,
                 mode: Optional[str] = None):
        # A "mode" (lite / systematic / deep) bundles the paper count, model
        # routing, and full-text depth. When given it drives everything; without
        # it we fall back to the model_policy preset (settings.*).
        from core.modes import resolve as _resolve_mode
        self.mode_name = mode
        m = _resolve_mode(mode) if mode else None

        if m:
            fast_m, mid_m, write_m = m["fast"], m["mid"], m["write"]
            self.search_limit = m["search_limit"]
            self.full_text = m["full_text"]
        else:
            pipeline_model = model
            if model and "gemini" in model.lower():
                pipeline_model = settings.model
            if settings.per_purpose_routing:
                fast_m, mid_m = settings.fast_model, settings.mid_model
            else:
                fast_m = mid_m = pipeline_model
            write_m = settings.write_model or pipeline_model
            self.search_limit = settings.search_limit
            self.full_text = False

        self.fast = LLMClient(api_key=api_key, model=fast_m)   # reformulate, search, extract
        self.mid = LLMClient(api_key=api_key, model=mid_m)     # synthesize, evaluate
        self.main = LLMClient(api_key=api_key, model=write_m)  # write
        self._clients = [self.fast, self.mid, self.main]
        self.llm = self.main  # generic handle for anything that still references it

        self.reformulator = QueryReformulator(self.fast)
        self.searcher = AcademicSearchAgent(self.fast)
        self.extractor = ReaderExtractorAgent(self.fast)
        self.synthesizer = CriticSynthesizerAgent(self.mid)
        self.writer = WriterAgent(self.main)
        self.theme_classifier = ThemeClassifierAgent(self.fast)
        self.source_refiner = SourceRefinerAgent(self.fast)
        self.evaluator = EvaluatorAgent(self.mid)
        self.experiment_designer = ExperimentDesignerAgent(self.mid)
        self.hypothesis_critic = HypothesisCriticAgent(self.mid)

    def _attribute(self, run_id: str) -> None:
        """Tag every per-purpose client with the session id for the usage ledger."""
        for c in self._clients:
            c.run_id = run_id

    # ---- stage 1+2: reformulate then search -----------------------------
    def reformulate_and_search(self, topic: str, on_progress=None) -> RunState:
        def emit(step, message, detail=None):
            if on_progress:
                on_progress({"step": step, "message": message, "detail": detail})

        run = RunState(run_id=str(uuid.uuid4()), topic=topic, mode=self.mode_name)
        self._attribute(run.run_id)  # attribute every call below to this session

        emit("reformulate", "Query Reformulator is analysing your research question…")
        self.fast.stage = "reformulate"
        # Fetch any web links in the prompt so the search is grounded in them.
        pages, context = [], ""
        try:
            from core.url_context import extract_urls, fetch_context, build_context_block
            if extract_urls(topic):
                emit("reformulate", "Reading the web page(s) linked in your prompt…")
                pages = fetch_context(topic)
                context = build_context_block(pages)
                for p in pages:
                    emit("reformulate",
                         (f"Read: {p['title']}" if p["ok"] else f"Couldn't read {p['url']}: {p['error']}"))
        except Exception:
            pages, context = [], ""
        run.reform = self.reformulator.run(topic, context=context)
        if pages:
            run.reform["linked_pages"] = [
                {"url": p["url"], "title": p["title"], "ok": p["ok"], "error": p["error"]} for p in pages]
        queries = run.reform.get("queries", [])
        if on_progress:
            on_progress({"step": "reformulate",
                         "message": "Understood your question — planning the search",
                         "reform": run.reform})
        emit("reformulate", f"Expanded into {len(queries)} search strategies", queries)
 
        emit("search", "Searching Semantic Scholar…", "semantic_scholar")
        emit("search", "Searching arXiv…", "arxiv")
        emit("search", "Searching PubMed & bioRxiv…", "pubmed")
        self.fast.stage = "search"
        run.papers = self.searcher.run(
            topic, queries, limit=self.search_limit,
            terms=run.reform.get("terms"), scope=run.reform.get("scope"),
            domain=run.reform.get("domain"))
        emit("search", f"Found {len(run.papers)} papers — aggregating results…")
 
        run.stage = "filter"
        RUNS[run.run_id] = run
        return run
 
    # ---- Filter stage: follow-up prompt that refines the prompt AND the list ----
    @staticmethod
    def _title_key(p: dict) -> str:
        import re
        return re.sub(r"[^a-z0-9]+", " ", (p.get("title") or "").lower()).strip()

    def revise_prompt(self, topic: str, instruction: str) -> str:
        """Fold a follow-up instruction into the research prompt. Falls back to
        appending it if the model call fails, so a refine never silently loses it."""
        system = (
            "You maintain a researcher's literature-search prompt. Rewrite it so it incorporates the "
            "researcher's follow-up instruction. Keep the original intent, scope and key terms unless "
            "the follow-up changes them. Plain prose, at most 130 words, no preamble, no quotation "
            "marks. Output ONLY the new prompt.")
        try:
            out = self.fast.call(
                user_text=f"Current prompt:\n{topic}\n\nFollow-up instruction:\n{instruction}",
                system=system, max_tokens=400)
            out = (out or "").strip().strip('"').strip()
            if len(out) >= 15:
                return out[:1200]
        except Exception:  # noqa: BLE001
            pass
        return f"{topic.strip()} Also: {instruction.strip()}"[:1200]

    def refine_search(self, run: RunState, instruction: str) -> dict:
        """The researcher is not happy with the Filter-stage list and says how to change it.
        1) fold the instruction into the prompt; 2) drop current papers that no longer fit;
        3) search again with the new prompt and add what's new. The old state is kept for
        one undo. Returns the new list plus {old idx -> new idx} for papers that survived,
        so the UI can keep their approvals and notes."""
        self._attribute(run.run_id)
        self.fast.stage = "refine_search"
        run.prev_search = {"topic": run.topic, "reform": run.reform, "papers": run.papers}
        revised = self.revise_prompt(run.topic, instruction)

        drop: dict[int, str] = {}
        extra_queries: list[str] = []
        try:
            plan = self.source_refiner.run(revised, instruction, run.papers)
            drop = {r["idx"]: r["reason"] for r in plan["remove"]}
            extra_queries = plan["queries"]
        except Exception:  # noqa: BLE001 - dropping is optional; searching still happens
            import traceback; traceback.print_exc()
        kept = [p for p in run.papers if p["idx"] not in drop]

        self.fast.stage = "reformulate"
        reform = self.reformulator.run(revised)
        queries = list(dict.fromkeys([*(reform.get("queries") or []), *extra_queries]))
        self.fast.stage = "search"
        found = self.searcher.run(
            revised, queries, limit=self.search_limit, terms=reform.get("terms"),
            scope=reform.get("scope"), domain=reform.get("domain"))

        have = {self._title_key(p) for p in kept}
        new = []
        for p in found:
            k = self._title_key(p)
            if not k or k in have or p.get("source") == "model":
                continue
            have.add(k)
            new.append(p)
        room = max(10, self.search_limit - len(kept))
        new = new[:room]

        merged, idx_map = [], {}
        for p in kept:
            q = dict(p); idx_map[p["idx"]] = len(merged); q["idx"] = len(merged); merged.append(q)
        added_from = len(merged)
        for p in new:
            q = dict(p); q["idx"] = len(merged); merged.append(q)

        run.topic, run.reform, run.papers, run.approved_papers = revised, reform, merged, []
        run.stage = "filter"
        return {
            "topic": revised, "reform": reform, "papers": merged, "idx_map": idx_map,
            "dropped": [{"title": next((p.get("title") for p in run.prev_search["papers"] if p["idx"] == i), ""),
                         "reason": r} for i, r in drop.items()],
            "added": len(new), "first_new_idx": added_from,
        }

    def undo_refine_search(self, run: RunState) -> Optional[dict]:
        prev = run.prev_search
        if not prev:
            return None
        run.topic, run.reform, run.papers = prev["topic"], prev["reform"], prev["papers"]
        run.approved_papers, run.prev_search, run.stage = [], None, "filter"
        return {"topic": run.topic, "reform": run.reform, "papers": run.papers}

    # ---- stage 3: human filter (no LLM call) -----------------------------
    def apply_filter(self, run: RunState, approved_indices: list[int]) -> RunState:
        run.approved_papers = PaperFilterAgent.apply(run.papers, approved_indices)
        run.stage = "extract"
        return run
 
    # ---- stage 4+5: extract then critique/synthesize/rank ---------------
    def extract_and_synthesize(self, run: RunState, on_progress=None) -> RunState:
        def emit(step, message, detail=None):
            if on_progress:
                on_progress({"step": step, "message": message, "detail": detail})

        self._attribute(run.run_id)
        self.fast.stage = "extract"
        emit("extract", f"Reading {len(run.approved_papers)} papers…")
        run.extractions = self.extractor.run(
            run.approved_papers, full_text=self.full_text, on_progress=on_progress)
        run.extract_stats = self.extractor.full_text_stats
        self.mid.stage = "synthesize"
        emit("synthesize", "Detecting themes, gaps & biases across the papers…")
        run.synthesis = self.synthesizer.run(run.extractions, deep=self.full_text)
        emit("synthesize", "Grouping the papers into themes…")
        self.classify_themes(run)
        run.stage = "write"
        return run

    # ---- themes ------------------------------------------------------------
    def classify_themes(self, run: RunState, regroup: bool = False,
                        instruction: str | None = None) -> Optional[dict]:
        """Create or update run.themes for the included papers. Never raises:
        grouping is a convenience, so a model hiccup must not fail the pipeline.
          * no themes yet, or regroup/instruction  -> (re)generate the theme set
          * themes exist (maybe user-edited)       -> only place papers that have
            no theme yet, leaving the researcher's edits untouched."""
        papers = list(run.approved_papers)
        if not papers:
            return run.themes
        self._attribute(run.run_id)
        self.fast.stage = "themes"
        ex = {e["idx"]: e for e in run.extractions}
        cur = run.themes or {}
        have = cur.get("themes") or []
        try:
            if regroup or instruction or not have:
                res = self.theme_classifier.run(run.topic, papers, ex, themes=have or None,
                                                instruction=instruction)
                run.themes = res
            else:
                assigned = cur.get("assignments") or {}
                todo = [p for p in papers if str(p["idx"]) not in assigned]
                if todo:
                    res = self.theme_classifier.run(run.topic, todo, ex, themes=have, fixed=True)
                    merged = dict(assigned)
                    merged.update(res["assignments"])
                    names = [t["name"] for t in have]
                    # 'Other' may have been added by the classifier for the new papers.
                    for t in res["themes"]:
                        if t["name"] not in names:
                            names.append(t["name"]); have = have + [t]
                    run.themes = {"themes": have, "assignments": merged}
        except Exception:  # noqa: BLE001
            import traceback; traceback.print_exc()
        return run.themes

    # ---- Sources page: "fine-tune the list" with a follow-up prompt ----------
    def propose_source_changes(self, run: RunState, instruction: str, included_indices: list[int]) -> dict:
        """Interpret the researcher's instruction -> {summary, remove:[{idx,title,reason}],
        add:[paper...]}. Does NOT modify the run; new candidates carry no idx and are
        added through the existing add_paper flow once the researcher confirms."""
        self._attribute(run.run_id)
        self.fast.stage = "refine"
        inc = set(included_indices)
        current = [p for p in run.papers if p.get("idx") in inc]
        plan = self.source_refiner.run(run.topic, instruction, current)
        by_idx = {p["idx"]: p for p in current}
        remove = [{"idx": r["idx"], "title": by_idx[r["idx"]].get("title", ""), "reason": r["reason"]}
                  for r in plan["remove"]]
        add: list[dict] = []
        if plan["queries"]:
            focus = f"{run.topic}. Focus: {instruction.strip()[:300]}"
            found = self.searcher.run(focus, plan["queries"], limit=max(12, min(self.search_limit, 25)),
                                      terms=plan["queries"], scope=(run.reform or {}).get("scope"),
                                      domain=(run.reform or {}).get("domain"))
            lo, hi = plan["min_year"], plan["max_year"]
            for p in found:
                if p.get("source") == "model":      # unverified fallback records: never propose these
                    continue
                try:
                    y = int(p.get("year")) if p.get("year") else None
                except (TypeError, ValueError):
                    y = None
                if y and ((lo and y < lo) or (hi and y > hi)):
                    continue
                p = {k: v for k, v in p.items() if k != "idx"}
                add.append(p)
        return {"summary": plan["summary"], "remove": remove, "add": add, "queries": plan["queries"]}
 
    # ---- stage 6: write -----------------------------------------------
    def write(self, run: RunState) -> RunState:
        self._attribute(run.run_id)
        self.main.stage = "write"
        ordered = self._ordered_papers(run)
        extractions_by_idx = {e["idx"]: e for e in run.extractions}
        run.sections = self.writer.run(run.topic, ordered, extractions_by_idx, run.synthesis or {},
                                        deep=self.full_text, themes=run.themes)
        run.stage = "done"
        return run
 
    # ---- Sources page: add a single paper by hand -----------------------
    def resolve_candidates(self, identifier: str) -> list[dict]:
        """Look up a DOI / PMID / arXiv id / URL / title -> candidate papers."""
        return self.searcher.resolve(identifier)
 
    def add_paper(self, run: RunState, paper: dict) -> dict:
        """Append one resolved paper to the run and extract its fields, reusing
        the same Reader & Extractor used for the initial set. Returns the paper
        (with its new idx) and its extraction."""
        new_idx = max((p.get("idx", -1) for p in run.papers), default=-1) + 1
        paper = dict(paper)
        paper["idx"] = new_idx
        paper.setdefault("source", paper.get("source") or "manual")
        run.papers.append(paper)
        if not any(p.get("idx") == new_idx for p in run.approved_papers):
            run.approved_papers.append(paper)
 
        self.llm.run_id = run.run_id
        self.llm.stage = "extract"
        ext = None
        try:
            for e in (self.extractor.run([paper]) or []):
                e["idx"] = new_idx
                ext = e
        except Exception:
            ext = None
        if ext:
            # replace any stale extraction for this idx, then append
            run.extractions = [e for e in run.extractions if e.get("idx") != new_idx]
            run.extractions.append(ext)
        return {"paper": paper, "extraction": ext}
 
    def reanalyze(self, run: RunState, included_indices: list[int]) -> RunState:
        """Recompute synthesis/ranking (and, via side_modules, the KG + data
        analysis) for a changed source set — WITHOUT re-searching or
        re-extracting. Clears the draft review so it must be regenerated."""
        inc = set(included_indices)
        run.approved_papers = [p for p in run.papers if p.get("idx") in inc]
        included_exts = [e for e in run.extractions if e.get("idx") in inc]
        self.llm.run_id = run.run_id
        self.llm.stage = "synthesize"
        run.synthesis = self.synthesizer.run(included_exts, deep=self.full_text)
        self.classify_themes(run)  # places only new papers; keeps the researcher's edits
        run.sections = {}          # draft literature review is now outdated
        run.stage = "done"
        return run
 
    # ---- evaluation (open question module) -------------------------------
    def evaluate(self, run: RunState) -> dict:
        self._attribute(run.run_id)
        self.mid.stage = "evaluate"
        run.eval_result = self.evaluator.run(
            run.topic, run.sections, len(run.approved_papers)
        )
        return run.eval_result
 
    # ---- side modules ---------------------------------------------------
    def side_modules(self, run: RunState) -> dict:
        ordered = self._ordered_papers(run)
        extractions_by_idx = {e["idx"]: e for e in run.extractions}
        ranked_by_idx = {
            r["idx"]: r for r in (run.synthesis or {}).get("ranked", [])
        }
        return {
            "knowledge_graph": build_knowledge_graph(
                [e for e in run.extractions
                 if e.get("idx") in {p.get("idx") for p in run.approved_papers}]
            ),
            "year_distribution": year_distribution(run.approved_papers),
            "comparison_table": comparison_table(ordered, extractions_by_idx, ranked_by_idx),
        }
 
    # ---- helpers ----------------------------------------------------------
    def _ordered_papers(self, run: RunState) -> list[dict]:
        # Cite in the SEARCH-RELEVANCE order the user approved, so numbering is
        # stable from Paper Filter → Sources → the written review. The
        # synthesizer's scores still surface in the Ranking module and the
        # comparison table's Rank column — they just no longer reshuffle the list.
        return run.approved_papers
    
    # ---- method & experiment designer --------------
    def design_experiments(self, run: RunState) -> dict:
        self._attribute(run.run_id)
        self.mid.stage = "experiments"
        # Mine this run's own concept graph for "bridge" candidates BEFORE
        # designing — see knowledge_graph.find_bridge_candidates — so the
        # designer can ground a hypothesis in a structural gap the corpus
        # itself never states, not just the synthesizer's text summary of one.
        run.experiment_kg_bridges = find_bridge_candidates(run.extractions)
        run.experiment_plan = self.experiment_designer.run(
            run.topic, run.synthesis or {}, run.extractions,
            kg_bridges=run.experiment_kg_bridges,
        )
        # A fresh plan invalidates any prior critique/refinement history.
        run.experiment_critique = None
        run.experiment_iterations = []
        return run.experiment_plan

    def critique_experiments(self, run: RunState) -> dict:
        """Score the current plan without changing it — used standalone by
        the API, and as the first step of refine_experiments()."""
        self._attribute(run.run_id)
        self.mid.stage = "experiments_critique"
        run.experiment_critique = self.hypothesis_critic.run(
            run.topic, run.experiment_plan or {}, run.extractions
        )
        return run.experiment_critique

    def refine_experiments(self, run: RunState, max_iters: int = 2,
                            threshold: int = 75) -> dict:
        """Recursive self-improvement loop: critique -> revise every
        hypothesis scoring below `threshold` -> re-critique -> repeat, up to
        `max_iters` rounds. Each round's plan+critique snapshot is appended
        to run.experiment_iterations so the UI/API can show the history
        instead of only the final answer. Generates a plan first if this run
        doesn't have one yet.

        Stops early once every hypothesis clears the threshold — this is
        deliberately a plateau/budget stop, not "run max_iters no matter
        what", so a strong first draft doesn't get needlessly reworked."""
        self._attribute(run.run_id)
        if not run.experiment_plan or not run.experiment_plan.get("hypotheses"):
            self.design_experiments(run)

        for i in range(max_iters):
            self.mid.stage = "experiments_critique"
            critique = self.hypothesis_critic.run(
                run.topic, run.experiment_plan or {}, run.extractions
            )
            run.experiment_critique = critique
            run.experiment_iterations.append({
                "iteration": i + 1,
                "plan": run.experiment_plan,
                "critique": critique,
            })

            by_index = {c.get("index"): c for c in critique.get("critiques", [])}
            weak = {idx: c for idx, c in by_index.items()
                    if isinstance(idx, int) and (c.get("overall") or 0) < threshold}
            if not weak:
                break  # every hypothesis already clears the bar — done early

            self.mid.stage = "experiments_refine"
            hyps = run.experiment_plan.get("hypotheses", [])
            for idx, c in weak.items():
                if 0 <= idx < len(hyps):
                    hyps[idx] = self.experiment_designer.refine(
                        run.topic, hyps[idx], c, run.extractions
                    )

        return {
            "plan": run.experiment_plan,
            "critique": run.experiment_critique,
            "iterations": len(run.experiment_iterations),
        }

    # ---- human-in-the-loop: direct edits + argue-with-the-agent -----------
    def update_hypothesis(self, run: RunState, index: int, edits: dict) -> dict:
        """Apply a user's direct edit to one hypothesis — no LLM call, so it's
        instant and free. `edits` is merged shallowly into the existing
        hypothesis dict (fields the UI didn't send are left as-is). The user
        is always allowed to simply overrule the agents."""
        hyps = (run.experiment_plan or {}).get("hypotheses", [])
        if not (0 <= index < len(hyps)):
            raise ValueError(f"No hypothesis at index {index}")
        hyps[index] = {**hyps[index], **edits}
        # A human edit makes the AI critic's old scores for this hypothesis
        # stale — drop them so the UI doesn't show a score for text that no
        # longer exists. It's recomputed next time Refine runs.
        if run.experiment_critique:
            run.experiment_critique = {
                **run.experiment_critique,
                "critiques": [c for c in run.experiment_critique.get("critiques", [])
                              if c.get("index") != index],
            }
        return hyps[index]

    def dispute_hypothesis(self, run: RunState, index: int, argument: str) -> dict:
        """A human argues with one hypothesis instead of accepting the AI
        critic's score. Distinct from refine_experiments(): that loop reacts
        to the Critic agent's rubric and applies its own revisions
        automatically; this reacts to a specific human objection and
        deliberately does NOT overwrite the hypothesis — "both agree" means
        the human decides whether to apply what the agent proposes, via a
        separate update_hypothesis() call (same one direct edits use). The
        designer is instructed to either genuinely revise or genuinely
        defend — not just concede for politeness."""
        self._attribute(run.run_id)
        hyps = (run.experiment_plan or {}).get("hypotheses", [])
        if not (0 <= index < len(hyps)):
            raise ValueError(f"No hypothesis at index {index}")

        self.mid.stage = "experiments_dispute"
        result = self.experiment_designer.respond_to_challenge(
            run.topic, hyps[index], argument, run.extractions
        )
        proposed = result["hypothesis"] if result["stance"] == "revised" else None

        key = str(index)
        entry = {
            "argument": argument,
            "stance": result["stance"],
            "response": result["response"],
            "proposed": proposed,
        }
        run.experiment_debate.setdefault(key, []).append(entry)
        return {
            "hypothesis": hyps[index],  # unchanged — nothing is applied automatically
            "stance": result["stance"],
            "response": result["response"],
            "proposed": proposed,
            "history": run.experiment_debate[key],
        }
 