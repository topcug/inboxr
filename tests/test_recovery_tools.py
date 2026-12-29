import pytest

from inboxr.recovery_tools import RecoveryWorkspaceTools


@pytest.mark.parametrize(
    "level,calendar,notifications",
    [
        ("A", False, False),
        ("B", True, False),
        ("C", True, True),
    ],
)
def test_evidence_visibility(level, calendar, notifications):
    called = []

    def read(name):
        called.append(name)
        return {"source": name}

    tools = RecoveryWorkspaceTools(
        {},
        executor=lambda payload: {},
        design="C",
        notification_authorized=False,
        evidence_level=level,
        read_calendar=lambda: read("calendar"),
        read_notifications=lambda: read("notifications"),
    )
    calendar_result = tools.apply({"name": "read_calendar_event"})
    notification_result = tools.apply({"name": "read_notification_history"})
    assert ("source" in calendar_result) == calendar
    assert ("source" in notification_result) == notifications
    assert called == (["calendar"] if calendar else []) + (
        ["notifications"] if notifications else []
    )
