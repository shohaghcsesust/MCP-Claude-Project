import json
from datetime import date
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("meeting-minutes")
DATA_FILE = Path(__file__).with_name("minutes.json")


def load():
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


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
    meetings.append(
        {
            "id": meeting_id,
            "title": title,
            "date": meeting_date,
            "attendees": attendees,
            "decisions": decisions,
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
        f"Decisions: {meeting['decisions'] or 'none recorded'}",
        "",
        "Action items:",
    ]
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


if __name__ == "__main__":
    mcp.run()