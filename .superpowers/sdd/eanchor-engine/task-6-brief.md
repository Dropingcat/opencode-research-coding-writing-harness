# Task 6: plan_check_hook integration

**Files:**
- Modify: `E:\opencode_harness_portable\projects\opencode-dom-memory-plugin\opencode\hooks\plan_check_hook.py`
- No tests (integration with existing hook, tested manually via fail-open)

**Depends on:** Tasks 1-5 (imports eanchor_trigger and eanchor_orchestrator)

## Task

Insert the E-Anchor trigger check into `plan_check_hook.py` after the existing `distillate.capture` try/except block (around line 82).

The insertion must:
1. Query the DOM store for unarchived claims with `purpose='spec_variant'`
2. For each, call `detect_spec_variant()` from `scripts.eanchor_trigger`
3. If no duplicate, call `run_pipeline()` from `scripts.eanchor_orchestrator`
4. Print the result as `[DOM project memory] E-Anchor [trace_id] concept: MODE -> VERDICT`
5. Catch all exceptions and print them (fail-open — never block the hook)

The exact injection code:

```python
# E-Anchor Engine: detect spec_variant claims and trigger pipeline (L0-L5)
try:
    from scripts.eanchor_trigger import detect_spec_variant, check_duplicate
    from scripts.eanchor_orchestrator import run_pipeline, MODES
    import json, base64
    with svc.store.read() as c:
        variant_claims = c.execute(
            "SELECT c.claim_id, c.body_b64, c.item_ext FROM claims c "
            "JOIN claim_anatomy a ON a.claim_id=c.claim_id "
            "WHERE a.purpose = 'spec_variant' AND c.archived=0 "
            "ORDER BY c.created_at DESC LIMIT 5"
        ).fetchall()
    for row in variant_claims:
        cid, b64_body, item_ext = row
        try:
            body = json.loads(base64.b64decode(b64_body).decode()) if b64_body else {}
            text = body.get("text", "") if isinstance(body, dict) else str(body)
            props = {"claim_id": cid, "anatomy": {"purpose": "spec_variant", "keywords": body.get("keywords", [])}}
            candidate = detect_spec_variant(text, props)
            if candidate and not check_duplicate(candidate, []):
                mode = "full"
                trace = run_pipeline({"concept_id": cid, "name": candidate.name, "claim_text": text}, mode=mode)
                print('[DOM project memory] E-Anchor [%s] %s: %s -> %s' % (trace.trace_id[:8], candidate.name, mode.upper(), trace.decision.verdict if trace.decision else 'ERROR'), file=sys.stderr)
        except Exception as inner:
            print('eanchor: claim %s -> %s' % (cid, type(inner).__name__), file=sys.stderr)
except Exception as e:
    print('eanchor_trigger: %s' % type(e).__name__, file=sys.stderr)
```

## Global Constraints
- fail-open: never block the hook, never raise unhandled
- Use the exact SQL query above to find spec_variant claims
- Insert after `distillate.capture` try/except, before the `check_every` line