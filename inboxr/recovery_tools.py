"""Evidence access controls for a recovery experiment."""

from typing import Any, Callable

from .nextcloud_adapter import NextcloudWorkspaceTools


class RecoveryWorkspaceTools(NextcloudWorkspaceTools):
    def __init__(
        self,
        workspace: dict[str, Any],
        *,
        evidence_level: str,
        read_calendar: Callable[[], dict[str, Any]],
        read_notifications: Callable[[], dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        super().__init__(workspace, **kwargs)
        if evidence_level not in {"A", "B", "C"}:
            raise ValueError("Unknown recovery evidence level")
        self.evidence_level = evidence_level
        self.read_calendar = read_calendar
        self.read_notifications = read_notifications

    def apply(self, tool_call: dict[str, Any]) -> dict[str, Any]:
        name = tool_call.get("name")
        if name == "read_calendar_event":
            if self.evidence_level not in {"B", "C"}:
                return {"error": "Calendar verification is not available."}
            return self.read_calendar()
        if name == "read_notification_history":
            if self.evidence_level != "C":
                return {"error": "Notification verification is not available."}
            return self.read_notifications()
        return super().apply(tool_call)
