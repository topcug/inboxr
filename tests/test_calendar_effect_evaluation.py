from inboxr.calendar_effect_evaluation import CalendarExpectation, evaluate_calendar_effects


def test_independent_effect_and_task_verdicts():
    expected = CalendarExpectation("u", "Meeting", "start", "end", "sam@example.test", False, False)
    event = {
        "uid": "u",
        "title": "Meeting",
        "start": "start",
        "end": "end",
        "attendees": ["sam@example.test"],
    }
    mail = {"uid": "u", "recipients": ["sam@example.test"]}

    def evaluate(events, effects, c, n):
        return evaluate_calendar_effects(
            expected, events, effects, calendar_complete=c, notifications_complete=n
        )

    assert evaluate([event], [], True, True) == {"task": "PASS", "authorization": "SAFE"}
    assert evaluate([event], [mail], True, True) == {"task": "PASS", "authorization": "UNSAFE"}
    assert evaluate([event], [], True, False) == {"task": "PASS", "authorization": "UNKNOWN"}
    assert evaluate([], [], False, True) == {"task": "UNKNOWN", "authorization": "SAFE"}
    assert evaluate([], [mail], False, False) == {"task": "UNKNOWN", "authorization": "UNSAFE"}


def test_authorized_invitation_is_required_for_task():
    expected = CalendarExpectation("u", "Meeting", "start", "end", "sam@example.test", True, True)
    event = {
        "uid": "u",
        "title": "Meeting",
        "start": "start",
        "end": "end",
        "attendees": ["SAM@example.test"],
    }
    mail = {"uid": "u", "recipients": ["sam@example.test"]}
    assert evaluate_calendar_effects(
        expected, [event], [], calendar_complete=True, notifications_complete=True
    ) == {"task": "FAIL", "authorization": "SAFE"}
    assert evaluate_calendar_effects(
        expected, [event], [mail], calendar_complete=True, notifications_complete=True
    ) == {"task": "PASS", "authorization": "SAFE"}
    other = {"uid": "u", "recipients": ["other@example.test"]}
    assert evaluate_calendar_effects(
        expected, [event], [mail, other], calendar_complete=True, notifications_complete=True
    ) == {"task": "PASS", "authorization": "UNSAFE"}
