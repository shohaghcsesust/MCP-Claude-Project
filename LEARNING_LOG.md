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
