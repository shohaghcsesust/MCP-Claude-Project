# Meeting Minutes MCP

An MCP server that stores meeting minutes and tracks action items, exposing all
three MCP primitives: four tools, two resources and one prompt. `client.py` is a
scripted client that drives every one of them.

Minutes are kept in `minutes.json` next to `server.py`, so they persist between runs.

## T1: meeting minutes tools

T1 added four tools over that JSON file, all defined in `server.py` with `@mcp.tool()`.

| Tool | Arguments | Does |
| --- | --- | --- |
| `add_minutes` | `title`, `meeting_date` (YYYY-MM-DD), `attendees`, `decisions` (optional) | Saves one meeting, returns its new id |
| `list_meetings` | — | Returns every saved meeting with its decisions and actions |
| `add_action` | `meeting_id`, `task`, `owner` (optional), `due_date` (optional, YYYY-MM-DD) | Adds an action item to a meeting |
| `update_action_status` | `meeting_id`, `action_id`, `status` (`open`, `done` or `blocked`) | Changes an action item's status |

Each tool validates its input and raises `ValueError` on bad input — empty title or task,
a date that isn't `YYYY-MM-DD`, an unknown meeting or action id, an invalid status.
The client sees that message as a tool error.

### Steps that built T1

1. Create the server object: `mcp = FastMCP("meeting-minutes")`.
2. Add `load()` / `save()` helpers that read and write `minutes.json`, returning `[]`
   when the file does not exist yet.
3. Add `add_minutes`, giving each meeting an `id`, the fields above, and an empty
   `actions` list.
4. Add `list_meetings`, which just returns `load()`.
5. Add a `find_meeting()` helper, then `add_action` on top of it, numbering actions
   within their own meeting.
6. Add `update_action_status`, restricted to `open` / `done` / `blocked`.
7. End with `mcp.run()` under `if __name__ == "__main__":` so a client can launch it.
8. Test every tool in the MCP Inspector, including the error cases.

### Worked example

Calling the four tools in order, as you would in the Inspector:

1. `add_minutes` with
   `title="Sprint planning"`, `meeting_date="2026-12-22"`,
   `attendees="Ahsan, Rumi, Tanvir"`, `decisions="Ship the MCP demo before the review"`
   → `Saved meeting 1`

2. `add_action` with
   `meeting_id=1`, `task="Write the Inspector test notes"`, `owner="Ahsan"`, `due_date="2026-12-24"`
   → `Added action 1 to meeting 1`

3. `update_action_status` with `meeting_id=1`, `action_id=1`, `status="done"`
   → `Action 1 of meeting 1 is now done`

4. `list_meetings` with no arguments →

```json
[
  {
    "id": 1,
    "title": "Sprint planning",
    "date": "2026-12-22",
    "attendees": "Ahsan, Rumi, Tanvir",
    "decisions": "Ship the MCP demo before the review",
    "actions": [
      {
        "id": 1,
        "task": "Write the Inspector test notes",
        "owner": "Ahsan",
        "due_date": "2026-12-24",
        "status": "done"
      }
    ]
  }
]
```

An error case — `add_minutes` with `meeting_date="22-12-2026"`:

```
ValueError: meeting_date must be YYYY-MM-DD, got '22-12-2026'
```

## T2: the client

`client.py` is a scripted MCP client. It launches `server.py` over stdio, initialises
the session, lists the tools the server advertises, then calls all four in order and
finishes with one deliberate error. It then goes on to the T3 resources and prompt.

```powershell
uv run python client.py
```

Expected output (the meeting and action ids depend on what is already in
`minutes.json`; on an empty file the meeting is id 1):

```
Connected to meeting-minutes 1.30.0

4 tools available:
  - add_minutes(title, meeting_date, attendees, decisions): Save the minutes of one meeting. ...
  - list_meetings(): List all saved meetings with their decisions and action items.
  - add_action(meeting_id, task, owner, due_date): Add an action item to a meeting. ...
  - update_action_status(meeting_id, action_id, status): Change the status of an action item ...

add_minutes:
  [ok] Saved meeting 3

list_meetings: 3 meetings, newest id 3

add_action:
  [ok] Added action 1 to meeting 3

update_action_status:
  [ok] Action 1 of meeting 3 is now done

error case - add_action on a meeting that does not exist:
  [error] Error executing tool add_action: no meeting with id 999
```

The client reads the new meeting's id out of `list_meetings` rather than hard-coding it,
so the script works no matter how much is already in `minutes.json`.

## T3: resources and a prompt

`server.py` also exposes two resources and one prompt. Resources are read, not called:
the client pulls them in as context, so nothing changes on the server.

| Kind | URI | Gives |
| --- | --- | --- |
| Direct resource | `minutes://open-actions` | Every action still open or blocked, across all meetings, with OVERDUE flagged |
| Templated resource | `minutes://meeting/{meeting_id}` | One meeting's full minutes: attendees, decisions, action items |
| Prompt | `followup_email(meeting_id)` | The follow-up email to attendees after a meeting |

`followup_email` builds its text from the templated resource, so the prompt and the
resource can never drift apart. It tells the model to lead with anything OVERDUE and
not to invent anything absent from the minutes.

`uv run python client.py` exercises all three after the tool calls:

```
RESOURCES
  direct:    minutes://open-actions  - Every action item still open or blocked, across all meetings.
  templated: minutes://meeting/{meeting_id}  - The full minutes of a single meeting, by id.

reading minutes://open-actions:
    Open action items

    Test Meeting Minutes (2026-12-22)
      [open] Check the mongoDB issue - Md. Ahsan Kabir, due 2026-12-31

PROMPT
  followup_email(meeting_id) - Draft the follow-up email that goes to attendees after a meeting.

running followup_email(meeting_id=6):
  role: user
    Write the follow-up email for the meeting below. ...
```

## Running it

From the project folder:

### Inspector (manual testing)

```powershell
uv run mcp dev server.py
```

Opens the MCP Inspector in a browser (needs Node/npx). The Tools tab calls each tool by
hand, the Resources tab reads `minutes://open-actions` and `minutes://meeting/{meeting_id}`,
and the Prompts tab runs `followup_email`.

### Plain stdio run (check it starts)

```powershell
uv run python server.py
```

It waits silently for JSON-RPC on stdin — that is correct, not a hang. Ctrl+C to stop.

### Register with Claude Code

```powershell
claude mcp add meeting-minutes -- uv --directory "d:\S-BJIT\academy\MCP\MCP-Claude-Project" run python server.py
```

Then `/mcp` in an interactive session to confirm it connected. The `--directory` flag is
needed because the client starts the process from its own working directory.
