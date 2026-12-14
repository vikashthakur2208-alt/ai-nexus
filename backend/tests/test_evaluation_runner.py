import importlib.util
import json
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "run_experiments", REPO / "evaluation" / "run_experiments.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_load_questions_frozen_40():
    questions = mod.load_questions()
    assert len(questions) == 40
    assert len({q["id"] for q in questions}) == 40
    assert {q["category"] for q in questions} == {
        "factual", "multi-part instruction", "ambiguous request", "false premise"}


def test_run_mock_summary_small_subset(tmp_path):
    questions = mod.load_questions()[:4]
    from app.config import Settings
    from app.providers import get_providers
    settings = Settings()
    master, critic = get_providers(settings, use_mock=True)
    rows = mod.run_questions(questions, master, critic, settings)
    summary = mod.summarize(rows, "mock", "test mock", mod.QUESTIONS_PATH)
    assert summary["n_questions"] == 4
    assert summary["mode"] == "mock"
    assert summary["experiment_a_master_only"]["completed"] == 4
    assert summary["experiment_b_master_critic_revision"]["completed"] == 4
    assert "not Meta AI" in summary["notes"][0]
    mod.write_summary(summary, tmp_path)
    md = (tmp_path / "results_summary.md").read_text(encoding="utf-8")
    js = json.loads((tmp_path / "results_summary.json").read_text(encoding="utf-8"))
    assert "MOCK RUN" in md and "not Meta AI" in md
    assert js["n_questions"] == 4
