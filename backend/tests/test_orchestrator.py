from app.critic_schema import CriticReview
from app.orchestrator import Orchestrator


class FakeMaster:
    def __init__(self, draft_text="Draft answer.", revised_text="Revised answer."):
        self.draft_text = draft_text
        self.revised_text = revised_text
        self.revise_calls = []

    def draft(self, question):
        return self.draft_text

    def revise(self, question, draft_text, review):
        self.revise_calls.append((draft_text, review))
        return self.revised_text


class FailingMaster(FakeMaster):
    def draft(self, question):
        raise RuntimeError("provider down")


class FakeCritic:
    def __init__(self, review):
        self.review_value = review
        self.calls = 0

    def review(self, question, draft_text):
        self.calls += 1
        return self.review_value


class InvalidJsonCritic:
    def __init__(self):
        self.calls = 0

    def review(self, question, draft_text):
        self.calls += 1
        return "not json at all"


class TimeoutCritic:
    def __init__(self):
        self.calls = 0

    def review(self, question, draft_text):
        self.calls += 1
        raise TimeoutError("timed out")


ACCEPT = CriticReview(verdict="accept", issues=[], recommendations=[])
REVISE = CriticReview(
    verdict="revise",
    issues=[{"type": "missed_instruction", "description": "Missing part 2",
             "severity": "medium", "evidence": None}],
    recommendations=["Add part 2"],
)


def test_accept_path_two_calls():
    result = Orchestrator(FakeMaster(), FakeCritic(ACCEPT)).run("r1", "Q?")
    assert result.state == "COMPLETED"
    assert result.path == "master_only"
    assert result.final_text == "Draft answer."
    assert result.model_calls == 2


def test_revise_path_three_calls_one_revision():
    master = FakeMaster()
    result = Orchestrator(master, FakeCritic(REVISE)).run("r2", "Q?")
    assert result.state == "COMPLETED"
    assert result.path == "revised"
    assert result.final_text == "Revised answer."
    assert result.model_calls == 3
    assert len(master.revise_calls) == 1


def test_master_fails_first_draft_no_partial():
    result = Orchestrator(FailingMaster(), FakeCritic(ACCEPT)).run("r3", "Q?")
    assert result.state == "FAILED"
    assert result.final_text is None
    assert "Master failed" in (result.error or "")


def test_invalid_critic_json_retried_once_then_uncertain():
    critic = InvalidJsonCritic()
    result = Orchestrator(FakeMaster(), critic).run("r4", "Q?")
    assert result.state == "COMPLETED"
    assert result.path == "master_only"
    assert result.final_text == "Draft answer."
    assert "inconclusive" in result.disagreement_note
    assert critic.calls == 2
    assert result.model_calls == 3


def test_critic_timeout_retried_once_then_draft_returned():
    critic = TimeoutCritic()
    result = Orchestrator(FakeMaster(), critic).run("r5", "Q?")
    assert result.state == "COMPLETED"
    assert result.final_text == "Draft answer."
    assert "unavailable" in result.disagreement_note
    assert critic.calls == 2


def test_empty_question_failed():
    result = Orchestrator(FakeMaster(), FakeCritic(ACCEPT)).run("r6", "  ")
    assert result.state == "FAILED"
    assert result.model_calls == 0
