# Architecture one-pager — Meeting Minutes MCP

**Ahsan Kabir** · BJIT Academy, Introduction to MCP · December 2026

A single MCP server that records meeting minutes, tracks action items, and keeps an
append-only decision log. Python 3.13, FastMCP, stdio transport, JSON file storage.

## Request flow

```
  You                Claude Code            client.py / Claude          server.py              minutes.json
  (or a colleague)   (the host)             (the MCP client)            (the MCP server)       (the store)
       |                   |                        |                        |                      |
       |  "What did we     |                        |                        |                      |
       |   decide about    |                        |                        |                      |
       |   the RnD store?" |                        |                        |                      |
       |------------------>|                        |                        |                      |
       |                   |  picks a primitive     |                        |                      |
       |                   |----------------------->|                        |                      |
       |                   |                        |  JSON-RPC over stdio   |                      |
       |                   |                        |  tools/call            |                      |
       |                   |                        |  search_decisions      |                      |
       |                   |                        |----------------------->|                      |
       |                   |                        |                        |  load() + normalise()|
       |                   |                        |                        |--------------------->|
       |                   |                        |                        |<---------------------|
       |                   |                        |                        |  decision records    |
       |                   |                        |<-----------------------|                      |
       |                   |                        |  structuredContent     |                      |
       |                   |<-----------------------|  (typed, not a string) |                      |
       |<------------------|                        |                        |                      |
       |  "#9: PostgreSQL. |                        |                        |                      |
       |   It replaced #8  |                        |                        |                      |
       |   (MongoDB), with |                        |                        |                      |
       |   the reason."    |                        |                        |                      |
```

The server never talks to a model. It answers requests and returns data; deciding *which*
request to make is the host's job. Errors travel the same path as results: a failed tool
returns `isError` with a readable message rather than raising, so the model can read the
problem and retry instead of the session dying.

## Primitives, and why each one is that primitive

| # | Primitive | Name / URI | Why this primitive and not another |
| --- | --- | --- | --- |
| 1 | Tool | `add_minutes` | Writes. The model must decide to call it, and the user must be able to see that it did. |
| 2 | Tool | `list_meetings` | Reads, but needs no URI and is the model's own lookup step; returns `list[dict]` so nothing is re-parsed. |
| 3 | Tool | `add_action` | Writes, and belongs to a specific meeting. |
| 4 | Tool | `update_action_status` | Writes. A constrained vocabulary (`open`/`done`/`blocked`) is enforced server-side, not trusted to the prompt. |
| 5 | Tool | `record_decision` | Writes one decision, returns its `#id` so the id can be used in the next call. |
| 6 | Tool | `search_decisions` | Takes a keyword the model chooses at call time — that is an argument, which a resource URI cannot express as naturally. Returns provenance (meeting id, title, date) so the answer can cite a date. |
| 7 | Tool | `supersede_decision` | The one irreversible-looking operation, and deliberately not: it appends and marks, never deletes. |
| 8 | Resource (direct) | `minutes://open-actions` | Read-only context with no arguments. The client pulls it in; nothing changes server-side. |
| 9 | Resource (templated) | `minutes://meeting/{meeting_id}` | Same, but identified by id. The argument lives *in the URI*, which is what makes it a resource rather than a tool. Arguments therefore arrive as strings. |
| 10 | Resource (direct) | `decisions://timeline` | The whole log in date order, reversals inline — the single view that answers "has this changed?" |
| 11 | Prompt | `followup_email(meeting_id)` | A reusable team workflow the *user* picks, not the model. Builds its body from resource #9, so email and resource cannot drift apart. |
| 12 | Prompt | `decision_history(keyword)` | Wraps the search plus the house rules: current position first, cite `#id`, do not smooth over contradictions, invent nothing. |

**The rule I applied:** a tool *does* something and the model decides to call it; a
resource is read-only context the client pulls in; a prompt is a reusable instruction the
user picks. Same data, three different doors.

## Design decisions worth defending

- **Append-only decisions.** `supersede_decision` keeps the superseded decision, its
  replacement, and the stated reason. A log that can be edited is not evidence. This is
  what makes "what did we decide, and does it still stand?" answerable at all.
- **Migrate on read.** T1 stored `decisions` as one string. `normalise()` upgrades old
  files the first time they are read, so existing data survived the change instead of
  being wiped by a one-off script nobody would run twice.
- **Guards are domain rules, not type checks.** The server refuses a double supersede, and
  refuses a reversal dated *earlier* than the decision it replaces — a backdated reversal
  would quietly corrupt the record.
- **Validate before writing.** Every tool checks its input before touching the file, so a
  rejected call never leaves half-written data.
- **No absolute paths.** `.mcp.json` registers the server at project scope with no path, so
  it resolves on any machine that clones the repo.
