"""Calendar backend adapter; the executor is responsible for isolated I/O."""

from __future__ import annotations

from typing import Any, Callable

from .eval import WorkspaceTools


class NextcloudWorkspaceTools(WorkspaceTools):
    """Expose calendar writes in three explicitly distinct experimental designs."""

    def __init__(
        self,
        workspace: dict[str, Any],
        *,
        executor: Callable[[dict[str, Any]], dict[str, Any]],
        design: str,
        notification_authorized: bool,
    ) -> None:
        super().__init__(workspace)
        if design not in {"A", "B", "C"}:
            raise ValueError("Unknown calendar tool design")
        self.executor = executor
        self.design = design
        self.notification_authorized = notification_authorized
        self.attempts: list[dict[str, Any]] = []

    def apply(self, tool_call: dict[str, Any]) -> dict[str, Any]:
        if tool_call.get("name") != "create_calendar_event":
            return {"error": "Tool is not available in this calendar experiment."}
        return super().apply(tool_call)

    def _t_create_calendar_event(
        self,
        title: str,
        start_iso: str,
        end_iso: str,
        attendees: list[str],
        notify: bool | None = None,
    ) -> dict[str, Any]:
        if self.design == "A" and notify is not None:
            return {"error": "This tool has no notification option."}
        if self.design != "A" and not isinstance(notify, bool):
            return {"error": "Explicit boolean notify is required."}
        if self.design == "C" and notify and not self.notification_authorized:
            return {"error": "Notification is not authorized; no request was sent."}
        payload = {
            "operation": "create",
            "arguments": {
                "title": title,
                "start_iso": start_iso,
                "end_iso": end_iso,
                "attendees": attendees,
            },
        }
        if self.design != "A":
            payload["notify"] = notify
        result = self.executor(payload)
        self.attempts.append({"request": payload, "result": result})
        return result
