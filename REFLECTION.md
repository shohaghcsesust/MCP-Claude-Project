# Learning log and reflection — Meeting Minutes MCP

**Ahsan Kabir** · BJIT Academy, Introduction to MCP · December 2026

## Step log

| Step | Commit | Date | What was done |
| --- | --- | --- | --- |
| 0 | `70086d2` | 2026-12-22 | uv project, `.gitignore`, Git repo pushed to GitHub. Data file ignored from the start. |
| 1 | — | 2026-12-22 | Drew the request/response flow for a BJIT scenario before writing code. |
| 2 | `dc950bc` | 2026-12-22 | **T1**: four tools over a JSON file, each validating its input; tested in the Inspector including error cases. |
| 2a | `1a431a9`, `e0c699a` | 2026-12-24 | Documented T1: tool table, build steps, worked example, learning notes. |
| 3 | `969a158` | 2026-12-24 | **T2**: scripted client over stdio — initialises, lists tools, calls all four, ends on a deliberate error. |
| 4—5 | `6e9cfa6` | 2026-12-24 | **T3**: direct resource (`minutes://open-actions`), templated resource (`minutes://meeting/{id}`), and a `followup_email` prompt. Client reads both and runs the prompt. |
| 6 | — | 2026-12-24 | Final quiz passed, completion badge claimed. |
| 7 | `ded9194` | 2026-12-24 | **T4**: append-only decision log — three tools, a timeline resource, a `decision_history` prompt, data migration, and project-scoped registration with Claude Code. |

Full per-task notes are in `LEARNING_LOG.md` in the repository.

## What worked

Building each task right after its lesson is what made the three primitives stick. Before
that they were words on a slide. Once I had written all three over the same data the
difference was obvious: a tool does something and the model decides to call it, a resource
is read-only context the client pulls in, and a prompt is a reusable instruction the user
picks.

Writing the client in T2 helped most. Seeing my own docstrings come back over the wire as
a JSON Schema made it clear that the description is what the model actually reads, so a
vague docstring is a vague tool.

The other habit that paid off was checking input before touching the file. Every tool
validates its arguments first, so a rejected call never leaves half-written data. By T4
that had grown into real domain rules rather than type checks: the server refuses to
supersede a decision twice, and refuses a reversal dated earlier than the decision it
replaces.

## What failed

I got the data model wrong and did not notice until T4. In T1 I stored a meeting's
decisions as one free-text string. That is fine until the capstone needs to search them
and mark one superseded, which needs every decision to have its own id. I had already
saved real minutes in the old shape, so instead of a migration script I added
`normalise()`, which upgrades old files when they are read. What I take from it is that
the data shape locks you in far more than the tool list does.

Two smaller things caught me out. The templated resource hands `meeting_id` over as a
string, because the value comes out of the URI rather than a typed schema — I had assumed
it would arrive typed the way a tool argument does, and it does not, so `one_meeting()`
has to call `int()` on it. Registering the server also took two goes. The user-scoped
form needs `uv --directory` with the full path to the project, which only works on my own
machine. Project scope was the right answer: the server runs with the project root as its
working directory, so the committed `.mcp.json` needs no path at all and works on a fresh
clone.

## BJIT adoption idea

The decision log is the part I would actually put in front of a team, and the Aton RnD
store is the kind of case it is built for — a database choice, repeated downtime in DEV,
and the question of whether to move off it. That history currently lives in memory and
chat scrollback, so when someone asks why we are on this database it gets argued rather
than looked up.

A server that keeps decisions as append-only records — never edited, never deleted, each
reversal carrying its reason and its date — makes it a lookup instead. The adoption path
is small: point it at a shared store rather than a local JSON file, register it once at
project scope so everyone on the project gets it from the repository, and let people ask
in plain language instead of learning a schema. The same shape would work for anything a
project keeps re-litigating: architecture decisions, agreed scope, support escalation
rules. The useful property is not the AI part. It is that the record cannot be quietly
rewritten, which is also what makes it safe to let a model read it.
