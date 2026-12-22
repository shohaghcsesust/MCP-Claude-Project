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


if __name__ == "__main__":
    mcp.run()