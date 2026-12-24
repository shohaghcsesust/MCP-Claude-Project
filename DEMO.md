# Demo runbook — 5 minutes

Deliverable 3: the deliverables run with Claude using the server. Max 5 minutes.
Everything that matters is created live on camera, so nothing has to be taken on trust.

## Before you record

- [ ] `claude` in the project folder, approve the project-scoped **meeting-minutes** server.
- [ ] `/mcp` shows it **connected**. If it does not, the demo cannot start.
- [ ] Font size up. One terminal window, nothing else on screen.
- [ ] Have `ARCHITECTURE.md` open in a second tab for the closing shot.
- [ ] Know today's date; you will type it as `YYYY-MM-DD`.
- [ ] Test-record 20 seconds and play it back. Check the text is legible.

> **The wording in this script is chosen, not arbitrary.** The data file still holds
> `Client smoke test` meetings from building the client, including decisions about an
> "RnD store". The demo therefore talks about the **Aton reporting store** instead, so
> every search and every answer returns only the records you create on camera. Keep that
> phrase exactly as written. The script also never dumps the full timeline.
>
> If a test entry does appear, say what it is in four words — "those are my test runs"
> — and move on. Do not apologise twice.

## The script

### 0:00 — 0:30 · What this is

> "This is an MCP server I wrote. It keeps meeting minutes, tracks action items, and
> holds a decision log. Claude is connected to it — seven tools, three resources, two
> prompts. Nothing here is a mock-up; it is reading and writing a real file."

Show `/mcp` listing **meeting-minutes** as connected. Keep it on screen two seconds.

### 0:30 — 1:30 · Tools: write real data

Type into Claude:

```
Using the meeting-minutes server, save minutes for today's Aton DEV sync.
Attendees were me and the backend team. The decision was to keep the Aton
reporting store on MongoDB for now.
```

Say while it runs:

> "Claude picked the tool itself. I did not name `add_minutes` — it read the description
> off the function and decided."

Then:

```
Add an action: I need to check the MongoDB downtime logs by the end of the week.
```

**Point out the meeting id it returns.** You need it in a moment.

### 1:30 — 2:15 · Resources: read-only context

```
Show me everything still open across all meetings.
```

> "That is a resource, not a tool. A tool *does* something; a resource is read-only
> context the client pulls in. Nothing changed on the server when it read that."

If you have time, show that overdue items are flagged.

### 2:15 — 3:45 · The decision log — the part that is mine

> "Here is the piece I built that is not from the course."

```
We have changed our minds. Supersede that decision: we are moving the Aton
reporting store to PostgreSQL, because MongoDB kept going down in DEV.
```

Then, the line the whole demo exists for:

```
What have we decided about the Aton reporting store, and does it still stand?
```

Say over the answer:

> "The old decision was not edited and it was not deleted. It is marked superseded, it
> keeps the reason, and both are still in the log with their dates. That is deliberate:
> a log you can quietly rewrite is not evidence. This is what makes *'why are we on this
> database?'* a lookup instead of an argument."

### 3:45 — 4:30 · The prompt, and a guard

> "That answer came from a prompt I wrote, not from Claude improvising. It tells it to
> give the current position first, cite the decision ids, and invent nothing."

Then show the server refusing something:

```
Now supersede that same MongoDB decision again.
```

> "It refuses. You cannot supersede a decision twice, and you cannot backdate a reversal
> to a meeting earlier than the decision it replaces. Those are domain rules in the
> server, not instructions in a prompt — the model cannot talk its way past them."

### 4:30 — 5:00 · Close

Switch to `ARCHITECTURE.md`, the primitive table on screen.

> "Twelve primitives. Each one is a tool, a resource or a prompt for a stated reason:
> tools write and the model chooses them, resources are context pulled in by the client,
> prompts are workflows the user picks. The repository has all four tasks, the run steps,
> and the reasoning."

Stop recording.

## If it goes wrong

| Problem | Do this |
| --- | --- |
| Claude answers from memory instead of calling a tool | Say "use the meeting-minutes server" in the prompt. Prepared, not flustered. |
| It calls the wrong tool | Let it. Then say what you expected and ask again precisely. Assessors have seen this. |
| Server shows disconnected | `/mcp` to reconnect. If it fails, fall back to `uv run python client.py`, which drives every primitive without Claude. Say you are showing the scripted client instead. |
| A `Client smoke test` entry appears | "Those are my test runs." Move on. |
| You overrun | Cut the guard demo at 3:45. Never cut the supersede. |

## Questions to expect

- **"Why is `search_decisions` a tool and not a resource?"** The keyword is chosen at call
  time. A resource is identified by a URI; an argument the model picks per call belongs in
  a tool.
- **"Why do templated resource arguments arrive as strings?"** They come out of the URI,
  not from a typed schema. Hence the `int()` in `one_meeting`.
- **"What happens to old data when you changed the shape?"** `normalise()` upgrades
  string-shaped `decisions` on read, so existing files keep working.
- **"What happens when a tool fails?"** It returns `isError` with a message rather than
  raising, so the model can read the problem and retry instead of the session dying.
- **"What would you do differently?"** Have an answer ready. The honest one is the data
  model: decisions should have been records from T1.
