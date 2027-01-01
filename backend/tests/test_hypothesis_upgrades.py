from agents.experiment_designer import kind_guidance
from agents.hypothesis_diversity import HypothesisDiversityAgent, plan_keep
from agents.hypothesis_novelty import HypothesisNoveltyAgent


class FakeLLM:
    def __init__(self, json_out=None, text=""):
        self.json_out, self.text = json_out, text
        self.parse = None

    def call_json(self, **kw):
        if isinstance(self.json_out, Exception):
            raise self.json_out
        return self.json_out

    def call(self, **kw):
        return self.text

    def parse_json(self, t):
        import json
        return json.loads(t)


def test_kind_guidance_picks_the_right_framing():
    assert "conceptual" in kind_guidance("conceptual").lower()
    assert "Do NOT name algorithms" in kind_guidance("conceptual")
    assert "Never force" in kind_guidance("auto")          # auto warns against forcing maths
    assert "Never force" in kind_guidance("bogus")          # unknown -> auto
    g = kind_guidance("empirical", "  no new data collection  ")
    assert "no new data collection" in g and "hard limits" in g


def test_plan_keep_never_loses_a_hypothesis():
    out = plan_keep({"clusters": [{"label": "A", "members": [0, 2], "keep": 2},
                                  {"label": "B", "members": [2, 9, "x"], "keep": 7}]}, 4, cap=6)
    kept = sorted(c["keep"] for c in out)
    assert kept == [1, 2, 3]            # 0 merged into 2; B had no valid members; 1,3 added back
    assert plan_keep("garbage", 3, cap=6) and len(plan_keep("garbage", 3, cap=6)) == 3


def test_plan_keep_respects_cap():
    out = plan_keep({"clusters": [{"label": str(i), "members": [i], "keep": i} for i in range(8)]}, 8, cap=6)
    assert len(out) == 6


def test_diversity_failure_keeps_everything():
    agent = HypothesisDiversityAgent(FakeLLM(RuntimeError("down")))
    hyps = [{"hypothesis": f"h{i}"} for i in range(4)]
    assert len(agent.run("t", hyps, cap=6)) == 4


CANDS = [{"title": f"Paper {i}", "year": 2020, "url": f"http://x/{i}", "abstract": "a"} for i in range(5)]


def test_novelty_reports_closest_papers_and_never_says_novel():
    import json
    verdict = {"prior_art_found": False,
               "closest_papers": [{"index": 3, "relation": "overlaps", "difference": "adds X"},
                                  {"index": 99, "relation": "same idea", "difference": "bad index"}],
               "novelty_note": "Nothing competes."}
    agent = HypothesisNoveltyAgent(FakeLLM(text=json.dumps(verdict)))
    r = agent.run("topic", {"hypothesis": "h"}, CANDS)
    assert r["searched"] == 5 and r["prior_art_found"] is False and r["closest_match"] is None
    assert [p["title"] for p in r["closest_papers"]] == ["Paper 3"]      # invalid index dropped
    assert r["closest_papers"][0]["difference"] == "adds X"


def test_novelty_prior_art_sets_legacy_closest_match():
    import json
    verdict = {"prior_art_found": True,
               "closest_papers": [{"index": 0, "relation": "same idea", "difference": "same test"}],
               "novelty_note": "Already done."}
    r = HypothesisNoveltyAgent(FakeLLM(text=json.dumps(verdict))).run("t", {"hypothesis": "h"}, CANDS)
    assert r["prior_art_found"] and r["closest_match"]["title"] == "Paper 0"


def test_novelty_empty_search_is_unchecked_not_confirmed():
    r = HypothesisNoveltyAgent(FakeLLM()).run("t", {"hypothesis": "h"}, [])
    assert r["searched"] == 0 and "unchecked" in r["novelty_note"]


def test_novelty_queries_fallback_on_failure():
    assert HypothesisNoveltyAgent(FakeLLM(RuntimeError("x"))).make_queries({"hypothesis": "h"}) == []
    assert HypothesisNoveltyAgent(FakeLLM({"queries": ["a b c", " ", "d e f"]})).make_queries({}) == ["a b c", "d e f"]


def test_meta_review_prompt_is_plain_and_has_argument_field():
    from agents.hypothesis_meta_review import HypothesisMetaReviewAgent as M
    for prompt in (M.SYSTEM, M.DISPUTE_SYSTEM):
        assert "WRITING RULES" in prompt and "technical_notes" in prompt
    assert '"argument"' in M.SYSTEM
