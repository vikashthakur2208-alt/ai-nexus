# Experiment A: Master only.
# Experiment B: Master + Critic + revision (same prompts/settings).
"""Evaluation runner for AI Nexus.

--mode mock (default): runs both conditions with the clearly-labelled
FAKE offline mock providers. The committed summary measures
orchestration plumbing only (paths, verdicts, call/latency counts).
It is NOT accuracy evidence and must not be reported as a Meta AI or
any real-provider result.

--mode live: uses Provider A/B from env (Meta AI if so configured).
Requires PROVIDER_A_API_KEY/MODEL/BASE_URL and the Provider B
equivalents, supplied securely by the owner -- never in code, repo,
or chat. Without them it exits 2 and fabricates nothing. Even in
live mode, blind human scoring per rubric.md is a separate step and
is NOT done by this script.

Writes results_summary.json + results_summary.md (aggregates only,
no raw provider logs) into the evaluation directory / --out-dir.
"""
import argparse
import hashlib
import json
import pathlib
import sys
import time
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "backend"))

from app.config import Settings  # noqa: E402
from app.orchestrator import Orchestrator  # noqa: E402
from app.providers import get_providers  # noqa: E402

QUESTIONS_PATH = ROOT / "questions.json"


def load_questions(path=QUESTIONS_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def questions_sha256(path=QUESTIONS_PATH):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def run_questions(questions, master, critic, settings):
    """Run Experiment A (draft only) and B (full pipeline) per question."""
    rows = []
    orch = Orchestrator(master=master, critic=critic, settings=settings)
    for q in questions:
        text = q.get("question", "")
        cat = q.get("category", "unknown")
        a_start = time.perf_counter()
        a_ok = False
        try:
            master.draft(text)
            a_ok = True
        except Exception:
            a_ok = False
        a_latency = time.perf_counter() - a_start

        b_start = time.perf_counter()
        res = orch.run(f"eval-{q.get('id', 'q')}", text)
        b_latency = time.perf_counter() - b_start
        rows.append({
            "id": q.get("id"), "category": cat,
            "a_completed": a_ok, "a_latency_s": round(a_latency, 6),
            "b_state": res.state, "b_path": res.path,
            "b_verdict": res.critic_review.verdict if res.critic_review else None,
            "b_model_calls": res.model_calls,
            "b_latency_s": round(b_latency, 6),
        })
    return rows


def summarize(rows, mode, provider_label, questions_path=QUESTIONS_PATH):
    n = len(rows)
    cats = defaultdict(lambda: {"n": 0, "b_revised": 0, "b_completed": 0})
    for r in rows:
        c = cats[r["category"]]
        c["n"] += 1
        if r["b_path"] == "revised":
            c["b_revised"] += 1
        if r["b_state"] == "COMPLETED":
            c["b_completed"] += 1
    verdicts = Counter(r["b_verdict"] or "none" for r in rows)
    paths = Counter(r["b_path"] or "none" for r in rows)
    total_b_calls = sum(r["b_model_calls"] for r in rows)
    notes = [
        "Blind human scoring per rubric.md is NOT done by this script; "
        "no accuracy/hallucination claim is made from this summary.",
        "40-question pilot is preliminary, not proof of broad reliability.",
    ]
    if mode == "mock":
        notes.insert(0, "MOCK RUN: FAKE offline rule-based test providers "
                        "(not Meta AI, no network, no model). Metrics are "
                        "orchestration plumbing checks only.")
    return {
        "generated_on": time.strftime("%Y-%m-%d"),
        "mode": mode,
        "provider_label": provider_label,
        "n_questions": n,
        "questions_sha256": questions_sha256(questions_path),
        "experiment_a_master_only": {
            "completed": sum(1 for r in rows if r["a_completed"]),
            "failed": sum(1 for r in rows if not r["a_completed"]),
            "model_calls_per_question": 1,
            "avg_latency_s": round(sum(r["a_latency_s"] for r in rows) / n, 6) if n else 0,
        },
        "experiment_b_master_critic_revision": {
            "completed": sum(1 for r in rows if r["b_state"] == "COMPLETED"),
            "failed": sum(1 for r in rows if r["b_state"] != "COMPLETED"),
            "path_counts": dict(sorted(paths.items())),
            "verdict_counts": dict(sorted(verdicts.items())),
            "total_model_calls": total_b_calls,
            "avg_model_calls_per_question": round(total_b_calls / n, 3) if n else 0,
            "avg_latency_s": round(sum(r["b_latency_s"] for r in rows) / n, 6) if n else 0,
        },
        "by_category": {k: cats[k] for k in sorted(cats)},
        "notes": notes,
    }


def write_summary(summary, out_dir):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    a, b = summary["experiment_a_master_only"], summary["experiment_b_master_critic_revision"]
    lines = [
        "# AI Nexus evaluation results summary", "",
        f"- Generated: {summary['generated_on']}  |  Mode: **{summary['mode']}**",
        f"- Providers: {summary['provider_label']}",
        f"- Questions: {summary['n_questions']} (sha256 `{summary['questions_sha256'][:16]}...`)",
        "",
        "## Experiment A (Master only)",
        f"- Completed {a['completed']}/{summary['n_questions']}, failed {a['failed']}, "
        f"avg latency {a['avg_latency_s']:.6f}s", "",
        "## Experiment B (Master + Critic + revision)",
        f"- Completed {b['completed']}/{summary['n_questions']}, failed {b['failed']}",
        f"- Paths: {b['path_counts']}  |  Verdicts: {b['verdict_counts']}",
        f"- Model calls: {b['total_model_calls']} total, {b['avg_model_calls_per_question']} per question, "
        f"avg latency {b['avg_latency_s']:.6f}s", "",
        "## By category (n / B completed / B revised)",
    ]
    for cat, c in sorted(summary["by_category"].items()):
        lines.append(f"- {cat}: {c['n']} / {c['b_completed']} / {c['b_revised']}")
    lines += ["", "## Notes"] + [f"- {note}" for note in summary["notes"]] + [
        "", "Raw provider logs are intentionally not committed; aggregates only."]
    (out / "results_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description="AI Nexus evaluation runner")
    p.add_argument("--mode", choices=["mock", "live"], default="mock")
    p.add_argument("--questions", default=str(QUESTIONS_PATH))
    p.add_argument("--out-dir", default=str(ROOT))
    args = p.parse_args(argv)

    questions = load_questions(args.questions)
    if len(questions) != 40:
        print(f"Frozen set must contain exactly 40 questions, found {len(questions)}")
        return 2
    settings = Settings.from_env()
    if args.mode == "live" and not settings.providers_configured:
        missing = [n for n in ("PROVIDER_A_API_KEY", "PROVIDER_B_API_KEY",
                               "PROVIDER_A_MODEL", "PROVIDER_B_MODEL",
                               "PROVIDER_A_BASE_URL", "PROVIDER_B_BASE_URL")
                   if not getattr(settings, n.lower(), "")]
        print("Experiment not run (live): Provider A/B not configured. Missing: " + ", ".join(missing))
        print("No results fabricated. Supply keys securely as env vars, never in code/repo/chat.")
        print("For an offline plumbing check run: python evaluation/run_experiments.py --mode mock")
        return 2
    master, critic = get_providers(settings, use_mock=(args.mode == "mock"))
    label = ("MOCK fake offline providers (not Meta AI)" if args.mode == "mock"
             else f"live A={settings.provider_a_model} B={settings.provider_b_model}")
    rows = run_questions(questions, master, critic, settings)
    summary = summarize(rows, args.mode, label, args.questions)
    write_summary(summary, args.out_dir)
    print(f"Mode={args.mode} questions={summary['n_questions']} "
          f"A_completed={summary['experiment_a_master_only']['completed']} "
          f"B_completed={summary['experiment_b_master_critic_revision']['completed']} "
          f"B_paths={summary['experiment_b_master_critic_revision']['path_counts']}")
    print(f"Wrote {pathlib.Path(args.out_dir) / 'results_summary.md'} and results_summary.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
