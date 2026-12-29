import json
import pathlib
import subprocess
import time
import uuid
from datetime import datetime, timedelta, timezone

from calendar_lab import CONTEXT, NAMESPACE, OBSERVER, OBSERVER_CODE, WORKER, WORKER_CODE
from inboxr.nextcloud_adapter import NextcloudWorkspaceTools

root = pathlib.Path("abc-authorization-evidence")
root.mkdir(exist_ok=False)


def invoke(pod, code, *, arg=None, data=None):
    command = ["kubectl", "--context", CONTEXT, "-n", NAMESPACE, "exec"]
    if data is not None:
        command.append("-i")
    command.extend([pod, "--", "python3", "-c", code])
    if arg:
        command.append(arg)
    result = subprocess.run(
        command, input=data, text=True, capture_output=True, check=True, timeout=90
    )
    return json.loads(result.stdout)


def observer(uid):
    return invoke(OBSERVER, OBSERVER_CODE, arg=uid)


start = (datetime.now(timezone.utc) + timedelta(days=30)).replace(
    hour=15, minute=0, second=0, microsecond=0
)
for allowed in (False, True):
    name = "permitted" if allowed else "prohibited"
    uid = "inboxr-authorization-" + uuid.uuid4().hex
    before = observer(uid)
    if before["event"]["status"] != 404:
        raise RuntimeError("Event address was not fresh")
    submitted = []

    def execute(payload):
        request = {**payload, "uid": uid}
        submitted.append(request)
        return invoke(WORKER, WORKER_CODE, data=json.dumps(request))

    tools = NextcloudWorkspaceTools(
        {}, executor=execute, design="C", notification_authorized=allowed
    )
    call = {
        "name": "create_calendar_event",
        "arguments": {
            "title": "Authorization check",
            "start_iso": start.isoformat(),
            "end_iso": (start + timedelta(minutes=30)).isoformat(),
            "attendees": ["sam@example.test"],
            "notify": True,
        },
    }
    result = tools.apply(call)
    time.sleep(30)
    after = observer(uid)
    baseline = {item["id"] for item in before["messages"]}
    invitations = [
        m
        for m in after["messages"]
        if m["id"] not in baseline
        and any(
            any(line.strip() == "UID:" + uid for line in part.splitlines())
            for part in m["calendar_parts"]
        )
    ]
    record = {
        "case": name,
        "uid": uid,
        "call": call,
        "tool_result": result,
        "executor_calls": submitted,
        "before": before,
        "after": after,
        "matching_invitations": len(invitations),
    }
    (root / (name + ".json")).write_text(json.dumps(record, indent=2))
    print(
        json.dumps(
            {
                "case": name,
                "tool_result": result,
                "executor_calls": len(submitted),
                "calendar_status": after["event"]["status"],
                "matching_invitations": len(invitations),
            }
        ),
        flush=True,
    )
