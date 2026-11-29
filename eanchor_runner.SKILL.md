# eanchor_runner

E-Anchor Engine skill for the Factory MCP. Runs the heuristic pipeline
for a given concept and returns the verdict.

## Task format

The task text must contain:
- `concept: <name>` — the concept to evaluate
- `mode: fast|full|deep|recheck` — pipeline depth (default: full)
- `claim_id: <id>` — optional DOM claim reference

## Output

JSON with trace_id, verdict, branch weights, and next_steps.

## Fail-open

Returns a fallback verdict (DEFER) with low confidence on any error.
Never blocks the calling agent.