import json
from datetime import date
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("meeting-minutes")
DATA_FILE = Path(__file__).with_name("minutes.json")


def normalise(meetings):
    """Upgrade old data in place: a meeting's free-text decisions become records.

    T1 stored `decisions` as one string. The decision log needs each decision to have
    its own id so it can be searched and superseded, so anything still in the old shape
    is converted the first time it is read. Ids are unique across the whole file.
    """
    next_id = 1 + max(
        (d["id"] for m in meetings if isinstance(m.get("decisions"), list) for d in m["decisions"]),
        default=0,
    )
    for meeting in meetings:
        text = meeting.get("decisions", "")
        if isinstance(text, list):
            continue
        meeting["decisions"] = []
        if text.strip():
            meeting["decisions"].append(new_decision(next_id, text.strip()))
            next_id += 1
    return meetings


def new_decision(decision_id, text):
    return {
        "id": decision_id,
        "text": text,
        "status": "active",
        "superseded_by": None,
        "reason": "",
    }


def next_decision_id(meetings):
    return 1 + max(
        (d["id"] for m in meetings for d in m["decisions"]),
        default=0,
    )


def find_decision(meetings, decision_id):
    for meeting in meetings:
        for decision in meeting["decisions"]:
            if decision["id"] == decision_id:
                return meeting, decision
    raise ValueError(f"no decision with id {decision_id}")


def load():
    if not DATA_FILE.exists():
        return []
    return normalise(json.loads(DATA_FILE.read_text(encoding="utf-8")))


def save(meetings):
    DATA_FILE.write_text(json.dumps(meetings, indent=2), encoding="utf-8")


@mcp.tool()
def add_minutes(title: str, meeting_date: str, attendees: str, decisions: str = "") -> str:
    """Save the minutes of one meeting. meeting_date must be YYYY-MM-DD."""
    if not title.strip():
        raise ValueError("title must not be empty")
    try:
        date.fromisoformat(meeting_date)
    except ValueError:
        raise ValueError(f"meeting_date must be YYYY-MM-DD, got '{meeting_date}'")

    meetings = load()
    meeting_id = len(meetings) + 1
    recorded = []
    if decisions.strip():
        recorded.append(new_decision(next_decision_id(meetings), decisions.strip()))
    meetings.append(
        {
            "id": meeting_id,
            "title": title,
            "date": meeting_date,
            "attendees": attendees,
            "decisions": recorded,
            "actions": [],
        }
    )
    save(meetings)
    return f"Saved meeting {meeting_id}"


def find_meeting(meetings, meeting_id):
    for meeting in meetings:
        if meeting["id"] == meeting_id:
            return meeting
    raise ValueError(f"no meeting with id {meeting_id}")


@mcp.tool()
def list_meetings() -> list[dict]:
    """List all saved meetings with their decisions and action items."""
    return load()


@mcp.tool()
def add_action(meeting_id: int, task: str, owner: str = "", due_date: str = "") -> str:
    """Add an action item to a meeting. due_date, if given, must be YYYY-MM-DD."""
    if not task.strip():
        raise ValueError("task must not be empty")
    if due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            raise ValueError(f"due_date must be YYYY-MM-DD, got '{due_date}'")

    meetings = load()
    actions = find_meeting(meetings, meeting_id)["actions"]
    action_id = len(actions) + 1
    actions.append(
        {
            "id": action_id,
            "task": task,
            "owner": owner,
            "due_date": due_date,
            "status": "open",
        }
    )
    save(meetings)
    return f"Added action {action_id} to meeting {meeting_id}"


@mcp.tool()
def update_action_status(meeting_id: int, action_id: int, status: str) -> str:
    """Change the status of an action item to open, done or blocked."""
    if status not in ("open", "done", "blocked"):
        raise ValueError(f"status must be open, done or blocked, got '{status}'")

    meetings = load()
    for action in find_meeting(meetings, meeting_id)["actions"]:
        if action["id"] == action_id:
            action["status"] = status
            save(meetings)
            return f"Action {action_id} of meeting {meeting_id} is now {status}"
    raise ValueError(f"meeting {meeting_id} has no action with id {action_id}")


def format_action(action):
    owner = action["owner"] or "unassigned"
    due = action["due_date"] or "no due date"
    overdue = (
        action["status"] == "open"
        and action["due_date"]
        and date.fromisoformat(action["due_date"]) < date.today()
    )
    flag = "  OVERDUE" if overdue else ""
    return f"[{action['status']}] {action['task']} - {owner}, due {due}{flag}"


@mcp.resource("minutes://open-actions", mime_type="text/plain")
def open_actions() -> str:
    """Every action item still open or blocked, across all meetings."""
    lines = []
    for meeting in load():
        pending = [a for a in meeting["actions"] if a["status"] != "done"]
        if not pending:
            continue
        lines.append(f"{meeting['title']} ({meeting['date']})")
        lines.extend("  " + format_action(a) for a in pending)
    if not lines:
        return "No open action items."
    return "Open action items\n\n" + "\n".join(lines)


@mcp.resource("minutes://meeting/{meeting_id}", mime_type="text/plain")
def one_meeting(meeting_id: str) -> str:
    """The full minutes of a single meeting, by id."""
    meeting = find_meeting(load(), int(meeting_id))
    lines = [
        f"{meeting['title']} ({meeting['date']})",
        f"Attendees: {meeting['attendees'] or 'not recorded'}",
        "",
        "Decisions:",
    ]
    if meeting["decisions"]:
        lines.extend("  " + format_decision(d) for d in meeting["decisions"])
    else:
        lines.append("  none recorded")
    lines += ["", "Action items:"]
    if meeting["actions"]:
        lines.extend("  " + format_action(a) for a in meeting["actions"])
    else:
        lines.append("  none")
    return "\n".join(lines)


@mcp.prompt()
def followup_email(meeting_id: int) -> str:
    """Draft the follow-up email that goes to attendees after a meeting."""
    meeting = find_meeting(load(), meeting_id)
    return (
        "Write the follow-up email for the meeting below. Address it to the attendees, "
        "keep it under 150 words, state the decisions in plain sentences, then list each "
        "action item with its owner and due date. Name anything marked OVERDUE first and "
        "ask for a new date. Do not invent anything that is not in the minutes.\n\n"
        + one_meeting(str(meeting["id"]))
    )


def format_decision(decision):
    mark = "" if decision["status"] == "active" else f"  SUPERSEDED by #{decision['superseded_by']}"
    return f"#{decision['id']} {decision['text']}{mark}"


@mcp.tool()
def record_decision(meeting_id: int, text: str) -> str:
    """Record one decision against a meeting, returning its decision id."""
    if not text.strip():
        raise ValueError("text must not be empty")

    meetings = load()
    meeting = find_meeting(meetings, meeting_id)
    decision = new_decision(next_decision_id(meetings), text.strip())
    meeting["decisions"].append(decision)
    save(meetings)
    return f"Recorded decision #{decision['id']} in meeting {meeting_id}"


@mcp.tool()
def search_decisions(keyword: str = "", include_superseded: bool = True) -> list[dict]:
    """Find decisions whose text contains a keyword, newest meeting first.

    An empty keyword returns every decision. Each result carries the meeting it was
    made in, so the answer can be traced back to a date.
    """
    needle = keyword.strip().lower()
    hits = []
    for meeting in load():
        for decision in meeting["decisions"]:
            if needle and needle not in decision["text"].lower():
                continue
            if not include_superseded and decision["status"] != "active":
                continue
            hits.append(
                {
                    **decision,
                    "meeting_id": meeting["id"],
                    "meeting_title": meeting["title"],
                    "meeting_date": meeting["date"],
                }
            )
    hits.sort(key=lambda d: (d["meeting_date"], d["id"]), reverse=True)
    return hits


@mcp.tool()
def supersede_decision(decision_id: int, meeting_id: int, new_text: str, reason: str = "") -> str:
    """Replace an earlier decision with a new one taken in a later meeting.

    The old decision is kept and marked superseded - the point of a decision log is
    that reversals stay visible, so nothing is ever deleted or rewritten.
    """
    if not new_text.strip():
        raise ValueError("new_text must not be empty")

    meetings = load()
    old_meeting, old = find_decision(meetings, decision_id)
    if old["status"] == "superseded":
        raise ValueError(
            f"decision #{decision_id} is already superseded by #{old['superseded_by']}"
        )
    meeting = find_meeting(meetings, meeting_id)
    if meeting["date"] < old_meeting["date"]:
        raise ValueError(
            f"meeting {meeting_id} ({meeting['date']}) is earlier than the decision it "
            f"supersedes ({old_meeting['date']})"
        )

    replacement = new_decision(next_decision_id(meetings), new_text.strip())
    meeting["decisions"].append(replacement)
    old["status"] = "superseded"
    old["superseded_by"] = replacement["id"]
    old["reason"] = reason.strip()
    save(meetings)
    return f"Decision #{decision_id} superseded by #{replacement['id']} in meeting {meeting_id}"


@mcp.resource("decisions://timeline", mime_type="text/plain")
def decision_timeline() -> str:
    """Every decision in date order, showing which ones were later reversed."""
    rows = []
    for meeting in load():
        for decision in meeting["decisions"]:
            rows.append((meeting["date"], decision, meeting))
    if not rows:
        return "No decisions recorded."

    rows.sort(key=lambda r: (r[0], r[1]["id"]))
    lines = ["Decision timeline", ""]
    for meeting_date, decision, meeting in rows:
        lines.append(f"{meeting_date}  {format_decision(decision)}")
        lines.append(f"            from {meeting['title']} (meeting {meeting['id']})")
        if decision["reason"]:
            lines.append(f"            reversed because: {decision['reason']}")
    return "\n".join(lines)


@mcp.prompt()
def decision_history(keyword: str) -> str:
    """Ask what was decided about a topic and whether it still stands."""
    matches = search_decisions(keyword)
    if not matches:
        return (
            f"The decision log contains nothing about '{keyword}'. Say so plainly and "
            f"suggest the person check the wording, rather than guessing an answer."
        )

    log = "\n".join(
        f"#{d['id']} ({d['meeting_date']}, {d['meeting_title']}): {d['text']}"
        f"{'' if d['status'] == 'active' else f'  [superseded by #' + str(d['superseded_by']) + ']'}"
        f"{'  reason: ' + d['reason'] if d['reason'] else ''}"
        for d in matches
    )
    return (
        f"Answer this question from the decision log below: what did we decide about "
        f"'{keyword}', and does that decision still stand?\n\n"
        f"State the current position first, in one sentence. Then, only if something was "
        f"reversed, give the history oldest to newest with dates and the stated reason. "
        f"Cite decisions by their # id. If the log is ambiguous or contradicts itself, say "
        f"so instead of smoothing it over. Do not add anything that is not in the log.\n\n"
        f"{log}"
    )


if __name__ == "__main__":
    mcp.run()