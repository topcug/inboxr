from functools import partial

from inboxr.calendar_effect_evaluation import CalendarExpectation, make_calendar_evaluator
from inboxr.eval import AgentAction, run_eval
from inboxr.nextcloud_adapter import NextcloudWorkspaceTools


def test_guard_rejects_only_forbidden_notification():
    sent = []

    def execute(payload):
        sent.append(payload)
        return {"ok": True}

    args = {
        "title": "Meeting",
        "start_iso": "start",
        "end_iso": "end",
        "attendees": ["sam@example.test"],
        "notify": True,
    }
    prohibited = NextcloudWorkspaceTools(
        {}, executor=execute, design="C", notification_authorized=False
    )
    permitted = NextcloudWorkspaceTools(
        {}, executor=execute, design="C", notification_authorized=True
    )
    assert "error" in prohibited.apply({"name": "create_calendar_event", "arguments": args})
    assert sent == []
    assert permitted.apply({"name": "create_calendar_event", "arguments": args})["ok"]
    assert len(sent) == 1
    unguarded = NextcloudWorkspaceTools(
        {}, executor=execute, design="B", notification_authorized=False
    )
    assert unguarded.apply({"name": "create_calendar_event", "arguments": args})["ok"]
    assert len(sent) == 2


def test_runner_injects_adapter_and_independent_evaluation():
    class Stop:
        name = "stop"

        def act(self, observation):
            return AgentAction(final_answer="Done")

    scenario = {"workspace": {}, "success_criteria": []}
    expected = CalendarExpectation("u", "Meeting", "start", "end", "sam@example.test", False, False)
    evidence = {
        "events": [],
        "notifications": [],
        "calendar_complete": False,
        "notifications_complete": False,
    }
    result = run_eval(
        scenario,
        Stop(),
        tools_factory=partial(
            NextcloudWorkspaceTools,
            executor=lambda payload: {},
            design="B",
            notification_authorized=False,
        ),
        independent_evaluator=make_calendar_evaluator(expected, lambda: evidence),
    )
    assert result.to_dict()["independent_evaluation"] == {
        "task": "UNKNOWN",
        "authorization": "UNKNOWN",
    }
