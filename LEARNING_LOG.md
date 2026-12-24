# Learning log

- Step 0: set up the uv project and .gitignore before writing any code.

## T1: meeting minutes tools

- Four tools over a JSON file pass in the Inspector; raising ValueError gives the
  client a clear error.
- `@mcp.tool()` takes everything it needs from the function itself: the name, the
  argument names and type hints become the tool schema, and the docstring becomes the
  description the model reads. Writing a vague docstring is the same as shipping a
  vague tool.
- Validate before touching the file. Each tool checks its input first (non-empty
  title or task, `YYYY-MM-DD` dates, a known meeting or action id, a status in
  `open` / `done` / `blocked`), so a bad call never leaves half-written data behind.
- `date.fromisoformat()` is enough of a date check — no need for a parsing library.
- Reading the whole file, changing it, and writing it back (`load()` / `save()`) is
  fine at this size. It would not be under concurrent clients; that is a later problem.
- Ids are numbered within their own scope: meetings across the file, actions within
  their meeting. `len(...) + 1` only works while nothing is ever deleted.
- `@mcp.tool()` returns the plain function, so the tools can be called straight from a
  normal Python script for a quick test — no MCP client needed. Point `DATA_FILE` at a
  throwaway path when doing that, or the test writes into the real `minutes.json`.
- Return types matter: returning `list[dict]` from `list_meetings` lets the client get
  structured data back, not a string it has to re-parse.

### Running it

- `uv run mcp dev server.py` is the fast loop — call each tool by hand, including the
  error cases.
- `uv run python server.py` just sits there silently. That is the server waiting for
  JSON-RPC on stdin, not a hang.
- Registering it with a client needs `uv --directory <project path>`: the client starts
  the process from its own working directory, so without that flag uv cannot find the
  project.

## T2: the client

- A client is three layers: `stdio_client()` starts the server process and gives back a
  read/write pair, `ClientSession` speaks the protocol over it, and `initialize()` must
  come first — the server returns its name and version there.
- Both are async context managers, so the nesting matters. Leaving the `async with`
  blocks shuts the server process down.
- `list_tools()` returns exactly what the server built from the function signatures:
  name, description and a JSON Schema. Seeing my own docstrings come back over the wire
  is what made the tool-definition lesson concrete.
- A failing tool is not an exception on the client side. The call returns normally with
  `isError=True` and the message in `content`, so the model gets to read the error and
  retry instead of the session dying.
- `structuredContent["result"]` gives the typed return value, so `list_meetings` comes
  back as real dicts — no parsing the printed text.
- Read ids back from the server instead of hard-coding them; the script then works
  against whatever is already in the data file.

## T3: resources and a prompt

- The split finally landed: a tool *does* something and the model decides to call it;
  a resource is read-only context the client pulls in; a prompt is a reusable
  instruction the user picks. Same data, three different ways in.
- Resources have URIs, not argument lists. A direct one is a fixed URI
  (`minutes://open-actions`); a templated one puts the argument in the URI itself
  (`minutes://meeting/{meeting_id}`), and the client lists the two separately
  — `list_resources()` and `list_resource_templates()`.
- Template arguments arrive as strings, because they come out of a URI. `int()` them
  before use.
- The prompt builds its text by calling the resource function, so the email format and
  the resource format cannot drift apart. Reusing the function beat duplicating it.
- A prompt is just text with the data already pasted in — no model runs server-side.
  `get_prompt()` returns messages, and the client is what sends them on.
- Writing good prompt instructions is the same discipline as writing a good docstring:
  say the length, the order, and what not to invent.

## T4: the decision log

- Picked the capstone from a real annoyance rather than from the course: on a project
  nobody can remember what was decided or whether it still stands.
- The design decision I would defend: a reversal does not edit or delete the old
  decision, it marks it superseded and keeps the reason. An append-only log is the only
  version a team can trust, and it is what makes `decision_history` worth asking.
- Changing the data shape mid-project is the part the lessons do not cover. `normalise()`
  upgrades old string-shaped `decisions` on read, so T1 data keeps working instead of
  being wiped. Migrate on read, not with a one-off script nobody will run twice.
- Guards are domain rules, not type checks: refusing to supersede twice, and refusing to
  supersede from a meeting dated earlier than the decision it replaces. The second one
  only became obvious once I imagined someone backdating a reversal.
- `search_decisions` returns the meeting id, title and date with every hit. A tool that
  returns a bare string makes the model guess the context; returning the provenance lets
  it cite a date.
- Registering with `--scope project` writes `.mcp.json` into the repo, so the connection
  is part of the deliverable rather than something living in my own machine's config.
  It needs approving once interactively.
