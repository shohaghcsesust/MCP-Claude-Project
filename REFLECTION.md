# Learning log and reflection — Meeting Minutes MCP

**Ahsan Kabir** · BJIT Academy, Introduction to MCP · December 2026

> **Draft {EM} three things need your confirmation before this is submitted.**
> 1. Steps 1 and 6 have no commits behind them; the dates are inferred. Correct them.
> 2. "What failed" describes real problems from this project, but write them in your
>    own words and drop anything you did not personally hit.
> 3. The adoption paragraph leans on the Aton RnD example {EM} check it against what your
>    team actually decided before presenting it as history.

## Step log

| Step | Commit | Date | What was done |
| --- | --- | --- | --- |
| 0 | `70086d2` | 2026-12-22 | uv project, `.gitignore`, Git repo pushed to GitHub. Data file ignored from the start. |
| 1 | — | *confirm* | Drew the request/response flow for a BJIT scenario before writing code. *(No commit — add the date.)* |
| 2 | `dc950bc` | 2026-12-22 | **T1**: four tools over a JSON file, each validating its input; tested in the Inspector including error cases. |
| 2a | `1a431a9`, `e0c699a` | 2026-12-24 | Documented T1: tool table, build steps, worked example, learning notes. |
| 3 | `969a158` | 2026-12-24 | **T2**: scripted client over stdio — initialises, lists tools, calls all four, ends on a deliberate error. |
| 4—5 | `6e9cfa6` | 2026-12-24 | **T3**: direct resource (`minutes://open-actions`), templated resource (`minutes://meeting/{id}`), and a `followup_email` prompt. Client reads both and runs the prompt. |
| 6 | — | *confirm* | Final quiz passed, completion badge claimed. *(Date inferred from the badge screenshots.)* |
| 7 | `ded9194` | 2026-12-24 | **T4**: append-only decision log — three tools, a timeline resource, a `decision_history` prompt, data migration, and project-scoped registration with Claude Code. |

Full per-task notes are in `LEARNING_LOG.md` in the repository.

## What worked

Building each piece immediately after its lesson is what made the three primitives stop
being vocabulary. The distinction only became real when I had written all three over the
same data: a tool *does* something and the model decides to call it, a resource is
read-only context the client pulls in, and a prompt is a reusable instruction the user
picks. Writing the client in T2 was the step that paid off most, because seeing my own
docstrings come back over the wire as a JSON Schema made it obvious that a vague docstring
ships a vague tool — the description is not a comment, it is the interface. The other thing
that worked was validating input before touching the file in every tool, so a rejected call
never leaves half-written data; by T4 that habit had turned into real domain guards rather
than type checks.

## What failed

The data model was wrong and I did not notice until T4. T1 stored a meeting's decisions as
one free-text string, which is fine until the capstone needs to search them and mark one
superseded — at which point every decision needs its own id. I had already committed real
minutes in the old shape, so the fix was a `normalise()` step that upgrades old files on
read rather than a migration script nobody would run twice. The lesson is that the data
shape, not the tool list, is what locks you in. Two smaller failures were worth the time
they cost: the templated resource handed me `meeting_id` as a **string**, because the value
comes out of a URI rather than a typed schema — a real difference from tools that I would
not have predicted; and my first `.mcp.json` baked in the absolute path of my own laptop,
which would have left the assessors with a dead server on a fresh clone. Project-scoped
servers run with the project root as their working directory, so the correct answer was to
remove the path entirely.

## BJIT adoption idea

The decision log is the piece I would actually put in front of a team, and the Aton RnD
store is the kind of case it is built for: a database choice, repeated DEV downtime, and
the question of whether to move off it {EM} the sort of sequence that is currently
reconstructed from memory and chat scrollback when somebody asks why we are on this
database. An MCP server that holds decisions as append-only records — never edited, never
deleted, each reversal carrying its reason and its date — turns "why are we on this
database?" from an argument into a lookup. The adoption path is small: point it at a shared
store instead of a local JSON file, register it once at project scope so every engineer on
the project gets it from the repository, and let people ask in plain language instead of
learning a schema. The same shape generalises to anything a project keeps re-litigating:
architecture decisions, released scope, support escalation rules. The important property is
not the AI — it is that the record cannot be quietly rewritten, which is also what makes it
safe to let a model read it.
