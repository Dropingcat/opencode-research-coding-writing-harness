# Task 8: Factory SKILL.md definition

**Files:**
- Create: `eanchor_runner.SKILL.md` (location TBD — project root or skills directory)
- No tests

## Task

Write a SKILL.md file that registers the E-Anchor Engine as a factory skill. The skill receives `concept`, `mode`, and `claim_id` as task parameters and runs the full or partial pipeline.

SKILL.md content:

```markdown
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
```

## Global Constraints
- Save to project root as `eanchor_runner.SKILL.md`
- Must register via: `factory_assign_skill(agent="researcher", skill_ids=["eanchor_runner"])`