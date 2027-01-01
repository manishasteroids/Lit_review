from agents.source_refiner import SourceRefinerAgent
from agents.theme_classifier import OTHER, ThemeClassifierAgent, normalize
from agents.writer import WriterAgent
from pipeline.orchestrator import RunState, SiftPipeline

PAPERS = [{"idx": i, "title": f"Paper {i}", "year": 2020, "abstract": "x"} for i in range(4)]


class FakeLLM:
    """Stands in for LLMClient: returns canned JSON / text and records prompts."""
    def __init__(self, json_out=None, text="para"):
        self.json_out, self.text, self.prompts = json_out, text, []
        self.run_id = None; self.stage = None

    def call_json(self, user_text=None, **kw):
        self.prompts.append(user_text)
        return self.json_out

    def call(self, user_text=None, system=None, max_tokens=0, cache_prefix=None, **kw):
        self.prompts.append((cache_prefix or "") + (user_text or ""))
        return self.text


def test_normalize_dedupes_unknowns_and_fills_missing():
    out = normalize({"themes": [{"name": "A"}, {"name": "a"}, "B"],
                     "assignments": {"0": "A", "1": "b", "2": "nope"}}, PAPERS)
    assert [t["name"] for t in out["themes"]][:2] == ["A", "B"]
    assert out["assignments"] == {"0": "A", "1": "B", "2": OTHER, "3": OTHER}
    assert OTHER in [t["name"] for t in out["themes"]]


def test_normalize_survives_garbage():
    out = normalize("nonsense", PAPERS)
    assert set(out["assignments"].values()) == {OTHER}


def test_classify_keeps_user_edits_and_places_only_new_papers():
    p = SiftPipeline.__new__(SiftPipeline)
    llm = FakeLLM({"themes": [{"name": "Edited"}], "assignments": {"3": "Edited"}})
    p.theme_classifier = ThemeClassifierAgent(llm)
    p.fast = llm
    p._clients = [llm]
    run = RunState(run_id="r", topic="t", approved_papers=PAPERS)
    run.themes = {"themes": [{"name": "Edited", "description": ""}, {"name": "Mine", "description": ""}],
                  "assignments": {"0": "Mine", "1": "Mine", "2": "Edited"}}
    p.classify_themes(run)
    assert run.themes["assignments"] == {"0": "Mine", "1": "Mine", "2": "Edited", "3": "Edited"}
    assert len(llm.prompts) == 1 and "[3]" in llm.prompts[0] and "[0]" not in llm.prompts[0]
    # nothing new -> no model call
    p.classify_themes(run)
    assert len(llm.prompts) == 1


def test_classify_failure_never_raises():
    class Boom(FakeLLM):
        def call_json(self, *a, **k):
            raise RuntimeError("down")
    p = SiftPipeline.__new__(SiftPipeline)
    llm = Boom(); p.theme_classifier = ThemeClassifierAgent(llm); p.fast = llm; p._clients = [llm]
    run = RunState(run_id="r", topic="t", approved_papers=PAPERS)
    assert p.classify_themes(run) is None


def test_refiner_drops_invalid_indices_and_bad_years():
    llm = FakeLLM({"summary": "s", "remove": [{"idx": 1, "reason": "old"}, {"idx": 99}, {"idx": "x"}, {"idx": 1}],
                   "queries": ["a b c", " "], "min_year": 2010, "max_year": 3000})
    out = SourceRefinerAgent(llm).run("topic", "drop old", PAPERS)
    assert [r["idx"] for r in out["remove"]] == [1]
    assert out["queries"] == ["a b c"] and out["min_year"] == 2010 and out["max_year"] is None


def test_writer_structures_synthesis_by_themes():
    llm = FakeLLM()
    themes = {"themes": [{"name": "Physics", "description": "d"}, {"name": "Empty", "description": ""},
                         {"name": "Kant", "description": ""}],
              "assignments": {"0": "Physics", "1": "Kant", "2": "Physics", "3": "Kant"}}
    WriterAgent(llm).run("topic", PAPERS, {}, {"themes": []}, themes=themes)
    synth = [x for x in llm.prompts if "THEMATIC SYNTHESIS" in x][0]
    assert "ONE paragraph per theme" in synth
    assert "1. Physics - d (papers: [1], [3])" in synth
    assert "2. Kant (papers: [2], [4])" in synth and "Empty" not in synth


def test_refine_search_revises_prompt_drops_adds_and_undoes():
    from agents.source_refiner import SourceRefinerAgent
    p = SiftPipeline.__new__(SiftPipeline)
    p.search_limit = 5
    p._clients = []
    llm = FakeLLM(text="Revised prompt about batteries")
    p.fast = llm
    llm.json_out = {"summary": "s", "remove": [{"idx": 1, "reason": "off topic"}], "queries": ["extra q"]}
    p.source_refiner = SourceRefinerAgent(llm)

    class Ref:
        def run(self, topic, context=""):
            return {"queries": ["q1"], "terms": ["t"], "scope": "sc", "domain": "d"}
    p.reformulator = Ref()

    class Srch:
        def run(self, topic, queries, limit=50, terms=None, scope=None, domain=None):
            assert topic == "Revised prompt about batteries" and "extra q" in queries and "q1" in queries
            return [{"idx": 0, "title": "Paper 0", "source": "openalex"},   # duplicate of a kept paper
                    {"idx": 1, "title": "Fresh battery paper", "source": "openalex"},
                    {"idx": 2, "title": "Made up", "source": "model"}]       # unverified: never added
    p.searcher = Srch()

    run = RunState(run_id="r", topic="orig", papers=[dict(x) for x in PAPERS], reform={"scope": "old"})
    out = p.refine_search(run, "focus on batteries")
    titles = [q["title"] for q in out["papers"]]
    assert titles == ["Paper 0", "Paper 2", "Paper 3", "Fresh battery paper"]      # Paper 1 dropped
    assert [q["idx"] for q in out["papers"]] == [0, 1, 2, 3]
    assert out["idx_map"] == {0: 0, 2: 1, 3: 2} and out["added"] == 1
    assert out["dropped"][0]["title"] == "Paper 1" and run.topic == "Revised prompt about batteries"
    back = p.undo_refine_search(run)
    assert back["topic"] == "orig" and len(back["papers"]) == 4 and run.prev_search is None
    assert p.undo_refine_search(run) is None
