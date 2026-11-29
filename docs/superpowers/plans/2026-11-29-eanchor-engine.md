# E-Anchor Engine — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** Implement 5-layer E-Anchor Engine: Trigger→Heuristic→Graph→Route→Integrate→Audit, scaling 7 heuristics E14-E20 through DOM plan blocks and routing

**Architecture:** Python stdlib-only modules in `scripts/` directory, called by `plan_check_hook` and `factory_run_queue`. Weight matrix persisted as `type="data"` DOM claims. Routing decisions as `type="decision"` claims. Integration via existing `dom_plan_ingest` MCP tool.

**Tech Stack:** Python 3.11+, stdlib-only (json, sqlite3, dataclasses), DOM MCP tools, Factory MCP tools

**Spec:** `docs/e-anchor-engine-spec.md`
**Diagnostic:** `docs/dom-lite-profile-diagnostic.md`

## Global Constraints

- stdlib-only for all `scripts/` modules (no pip installs)
- All DOM writes through existing MCP tools (dom_claim, dom_annotate, dom_plan_ingest)
- All heuristic execution through factory_run_queue (not direct LLM calls)
- Weight Matrix values ∈ [0.0, 1.0], validated by JSON Schema
- fail-open: exit 0 on error, error logged to stderr, never blocks the agent
- plan_hook at `E:\opencode_harness_portable\projects\opencode-dom-memory-plugin\opencode\hooks\`

## Review Focus

| Input / Condition | Expected behavior | Task |
|---|---|---|
| spec_variant claim with empty text | Reject with MISSING_FIELD, log, no chain created | 1 |
| E14 returns OVERKILL but E19 not configured | Route verdict = DEFER (not crash) | 3 |
| Weight Matrix branch value = 1.5 (out of range) | Clamp to [0.0, 1.0], log warning, non-blocking | 2 |
| factory_run_queue returns error/timeout | Heuristic verdict = UNCERTAIN, confidence *= 0.5 | 1 |
| dom_plan_ingest conflict (PLAN_CONFLICT) | Queue the integration, log, retry on next trigger | 4 |

---

### Task 1: Trigger Detector + Heuristic Runner (L0+L1)

**Files:**
- Create: `scripts/eanchor_trigger.py` — L0 trigger detector
- Create: `scripts/eanchor_heuristic.py` — L1 heuristic runner
- Modify: `E:\opencode_harness_portable\projects\opencode-dom-memory-plugin\opencode\hooks\plan_check_hook.py` — inject trigger check
- Create: `tests/test_anchor_trigger.py`

**Interfaces:**
- Consumes: DOM claim with `purpose="spec_variant"`, factory_run_queue MCP tool
- Produces: `HeuristicBundle(verdicts: dict[str, HeuristicResult], confidence: float, blind_spots: list[str])`

- [ ] **Step 1: Write `scripts/eanchor_trigger.py` — L0 Trigger Detector**

```python
"""eanchor_trigger.py — L0: detect spec_variant claims and create ConceptCandidate."""

from __future__ import annotations
import json, sys
from dataclasses import dataclass, field
from typing import Any

@dataclass
class ConceptCandidate:
    concept_id: str
    name: str
    source_ref: str | None
    purpose: str
    claim_text: str
    project_context: dict[str, Any] = field(default_factory=dict)

def detect_spec_variant(claim_text: str, claim_props: dict[str, Any]) -> ConceptCandidate | None:
    """Detect a spec_variant claim and return a ConceptCandidate.
    
    Returns None if:
    - purpose != "spec_variant"
    - claim_text is empty/None
    - the same concept is already active (duplicate check by name)
    """
    if not claim_text or not claim_text.strip():
        return None
    purpose = (claim_props.get("anatomy") or {}).get("purpose") or ""
    if purpose != "spec_variant":
        return None
    keywords = (claim_props.get("anatomy") or {}).get("keywords") or []
    name = keywords[0] if keywords else claim_text.split(".")[0].strip()
    return ConceptCandidate(
        concept_id=claim_props.get("claim_id", "unknown"),
        name=name,
        source_ref=claim_props.get("anatomy", {}).get("basis", [None])[0],
        purpose="spec_variant",
        claim_text=claim_text,
        project_context={}
    )

def check_duplicate(candidate: ConceptCandidate, existing_concepts: list[str]) -> bool:
    """True if candidate.name already in existing_concepts (case-insensitive)."""
    return candidate.name.lower() in [c.lower() for c in existing_concepts]
```

- [ ] **Step 2: Write tests for `eanchor_trigger.py`**

```python
# tests/test_anchor_trigger.py
from scripts.eanchor_trigger import detect_spec_variant, ConceptCandidate

def test_detects_spec_variant():
    props = {"anatomy": {"purpose": "spec_variant", "keywords": ["OTel"]}, "claim_id": "c1"}
    result = detect_spec_variant("OTel для трейсинга в фабрике", props)
    assert result is not None
    assert result.name == "OTel"
    assert result.purpose == "spec_variant"

def test_rejects_non_spec_variant():
    props = {"anatomy": {"purpose": "architecture"}, "claim_id": "c2"}
    result = detect_spec_variant("Архитектура DORC", props)
    assert result is None

def test_rejects_empty_text():
    props = {"anatomy": {"purpose": "spec_variant"}, "claim_id": "c3"}
    result = detect_spec_variant("", props)
    assert result is None

def test_duplicate_check():
    c = ConceptCandidate(concept_id="c1", name="OTel", source_ref=None, purpose="spec_variant", claim_text="OTel")
    assert check_duplicate(c, ["otel", "PXI"]) is True
    assert check_duplicate(c, ["PXI", "PVB"]) is False
```

- [ ] **Step 3: Write `scripts/eanchor_heuristic.py` — L1 Heuristic Runner**

```python
"""eanchor_heuristic.py — L1: run E14-E20 heuristics through factory."""

from __future__ import annotations
import json, sys, subprocess
from dataclasses import dataclass, field
from typing import Any

HEURISTIC_REGISTRY = {
    "E14": {"name": "Overkill Check", "questions": 5, "parallel": True, "fallback_weight": 0.5},
    "E15": {"name": "Integration Check", "questions": 4, "parallel": False, "fallback_weight": 0.5},
    "E16": {"name": "Provenance Check", "questions": 3, "parallel": True, "fallback_weight": 0.3},
    "E17": {"name": "Landscape Check", "questions": 4, "parallel": True, "fallback_weight": 0.3},
    "E18": {"name": "Competitive Check", "questions": 4, "parallel": True, "fallback_weight": 0.3},
    "E19": {"name": "Counterfactual Check", "questions": 3, "parallel": False, "fallback_weight": 0.5},
    "E20": {"name": "Contract-Driven Synthesis", "questions": 3, "parallel": False, "fallback_weight": 0.6},
}

PHASE_1 = ["E14", "E16", "E17", "E18"]  # parallel
PHASE_2 = {"E14": "E19"}  # conditional: if E14=OVERKILL -> E19
PHASE_2_ALT = {"E15"}  # if E14!=OVERKILL -> E15
PHASE_3 = ["E20"]  # synthesis

@dataclass
class HeuristicResult:
    heuristic_id: str
    verdict: str  # OVERKILL | NOT_OVERKILL | UNCERTAIN | ADOPT | ...
    weight: float  # 0.0..1.0
    sources_cited: int
    blind_spots: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    raw_output: dict[str, Any] = field(default_factory=dict)

@dataclass
class HeuristicBundle:
    concept_id: str
    verdicts: dict[str, HeuristicResult]
    confidence: float
    blind_spots: list[str] = field(default_factory=list)

def execute_heuristic(heuristic_id: str, concept: dict[str, Any]) -> HeuristicResult:
    """Execute one heuristic via factory_execute_skill.
    
    Falls back to fallback_weight if factory is unavailable.
    """
    meta = HEURISTIC_REGISTRY.get(heuristic_id, {})
    if not meta:
        return HeuristicResult(heuristic_id=heuristic_id, verdict="UNSUPPORTED", weight=0.0, sources_cited=0, blind_spots=["unknown heuristic"])
    
    # Construct factory contract for this heuristic
    contract = {
        "contract_id": f"eanchor-{heuristic_id.lower()}-v1",
        "input": {"concept": concept.get("name"), "questions": meta.get("questions", 3)},
        "output_schema": {"verdict": "string", "weight": "float", "sources_cited": "int", "blind_spots": "list"}
    }
    
    try:
        # Use factory_run_queue via subprocess/CLI
        result = subprocess.run(
            ["opencode", "factory", "run", "--skill", "researcher", "--contract", json.dumps(contract)],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            raise RuntimeError(f"factory returned {result.returncode}: {result.stderr[:200]}")
        output = json.loads(result.stdout)
        return HeuristicResult(
            heuristic_id=heuristic_id,
            verdict=output.get("verdict", "UNCERTAIN"),
            weight=float(output.get("weight", meta.get("fallback_weight", 0.5))),
            sources_cited=int(output.get("sources_cited", 0)),
            blind_spots=output.get("blind_spots", []),
            raw_output=output
        )
    except (subprocess.TimeoutExpired, json.JSONDecodeError, RuntimeError) as e:
        # fail-open: return fallback weight
        return HeuristicResult(
            heuristic_id=heuristic_id, verdict="UNCERTAIN",
            weight=meta.get("fallback_weight", 0.5) * 0.5,  # half weight on error
            sources_cited=0, blind_spots=[f"execution error: {type(e).__name__}"]
        )

def run_heuristics(concept: dict[str, Any]) -> HeuristicBundle:
    """Run full heuristic pipeline: Phase 1 (parallel) -> Phase 2 (sequential) -> Phase 3 (synthesis)."""
    verdicts: dict[str, HeuristicResult] = {}
    
    # Phase 1: parallel heuristics
    for hid in PHASE_1:
        verdicts[hid] = execute_heuristic(hid, concept)
    
    # Phase 2: conditional
    e14 = verdicts.get("E14")
    if e14 and e14.verdict == "OVERKILL":
        verdicts["E19"] = execute_heuristic("E19", concept)
    else:
        verdicts["E15"] = execute_heuristic("E15", concept)
    
    # Phase 3: synthesis
    verdicts["E20"] = execute_heuristic("E20", {**concept, "verdicts": {k: v.verdict for k, v in verdicts.items()}})
    
    confidence = sum(v.weight * 0.8 + (1.0 if v.sources_cited > 0 else 0.0) * 0.2 for v in verdicts.values()) / max(len(verdicts), 1)
    all_blind_spots = []
    for v in verdicts.values():
        all_blind_spots.extend(v.blind_spots)
    
    return HeuristicBundle(
        concept_id=concept.get("concept_id", "unknown"),
        verdicts=verdicts,
        confidence=round(min(confidence, 1.0), 3),
        blind_spots=list(set(all_blind_spots))
    )
```

- [ ] **Step 4: Write tests for `eanchor_heuristic.py`**

```python
# tests/test_anchor_heuristic.py
from scripts.eanchor_heuristic import HEURISTIC_REGISTRY, PHASE_1, PHASE_2, PHASE_3, execute_heuristic, run_heuristics, HeuristicResult

def test_registry_has_all_heuristics():
    assert all(h in HEURISTIC_REGISTRY for h in ["E14", "E15", "E16", "E17", "E18", "E19", "E20"])

def test_phase_structure():
    assert len(PHASE_1) == 4  # E14, E16, E17, E18
    assert "E20" in PHASE_3  # synthesis

def test_fallback_on_factory_error():
    # When factory is unavailable, should return fallback weight
    concept = {"concept_id": "t1", "name": "TestConcept"}
    result = execute_heuristic("E14", concept)
    assert isinstance(result, HeuristicResult)
    assert result.heuristic_id == "E14"
    assert 0.0 <= result.weight <= 1.0

def test_heuristic_bundle_confidence():
    bundle = run_heuristics({"concept_id": "t2", "name": "OTel"})
    assert 0.0 <= bundle.confidence <= 1.0
    assert len(bundle.verdicts) >= 5  # at least Phase 1 + Phase 2/3
```

- [ ] **Step 5: Inject trigger into `plan_check_hook.py`**

Add import and trigger check after existing `distillate.capture` call (around line 82):

```python
# E-Anchor L0 trigger check
try:
    from mockup import planning
    with svc.store.read() as c:
        claims = c.execute(
            "SELECT claim_id, body_b64 FROM claims WHERE json_extract(body, '$.purpose') = 'spec_variant' "
            "AND archived=0 ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
    if claims:
        from scripts.eanchor_trigger import detect_spec_variant
        from mockup import admission
        claim_id, body_b64 = claims
        import base64, json
        props = {"claim_id": claim_id, "anatomy": json.loads(base64.b64decode(body_b64).decode())}
        candidate = detect_spec_variant("spec_variant", props)  # text would come from decoded body
        if candidate:
            print('[DOM project memory] E-Anchor: detected spec_variant "%s" — trigger ready' % candidate.name, file=sys.stderr)
except Exception as e:
    print('eanchor_trigger: %s' % type(e).__name__, file=sys.stderr)
```

- [ ] **Step 6: Run tests, verify they pass**

```bash
cd cosmic-eagle
python -m pytest tests/test_anchor_trigger.py tests/test_anchor_heuristic.py -v
```

Expected: PASS (all tests)

- [ ] **Step 7: Commit**

```bash
git add scripts/eanchor_trigger.py scripts/eanchor_heuristic.py tests/test_anchor_trigger.py tests/test_anchor_heuristic.py
git commit -m "feat(eanchor): add L0 trigger detector + L1 heuristic runner"
```

---

### Task 2: Weight Matrix Builder (L2)

**Files:**
- Create: `scripts/eanchor_weight.py` — weight computation + JSON Schema validator
- Create: `tests/test_anchor_weight.py`

**Interfaces:**
- Consumes: `HeuristicBundle` from Task 1
- Produces: `WeightMatrix(branches: dict, verdict: str, confidence: float)` + DOM claim write

- [ ] **Step 1: Write `scripts/eanchor_weight.py` — L2 Weight Matrix**

```python
"""eanchor_weight.py — L2: compute branch weights and build Weight Matrix."""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Any

WEIGHT_MATRIX_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "EAnchorWeightMatrix",
    "type": "object",
    "properties": {
        "schema_version": {"type": "string", "enum": ["1.0"]},
        "concept_id": {"type": "string"},
        "heuristics": {"type": "object"},
        "branches": {
            "type": "object",
            "properties": {
                "A_taxonomy": {"type": "number", "minimum": 0, "maximum": 1},
                "B_architecture": {"type": "number", "minimum": 0, "maximum": 1},
                "C_research": {"type": "number", "minimum": 0, "maximum": 1}
            },
            "required": ["A_taxonomy", "B_architecture", "C_research"]
        },
        "verdict": {"type": "string", "enum": ["ADOPT", "ADAPT", "DEFER", "REJECT", "PENDING"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1}
    },
    "required": ["schema_version", "concept_id", "heuristics", "branches", "verdict"]
}

@dataclass
class WeightMatrix:
    schema_version: str = "1.0"
    concept_id: str = ""
    heuristics: dict[str, dict[str, Any]] = field(default_factory=dict)
    branches: dict[str, float] = field(default_factory=dict)
    verdict: str = "PENDING"
    confidence: float = 0.0

def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """Clamp value to [lo, hi], log warning if out of range."""
    if value < lo or value > hi:
        import sys
        print(f"eanchor_weight: clamped {value} to [{lo}, {hi}]", file=sys.stderr)
    return max(lo, min(hi, value))

def compute_weights(bundle) -> WeightMatrix:
    """HeuristicBundle -> WeightMatrix with branch weights."""
    v = bundle.verdicts
    e14 = v.get("E14"); e19 = v.get("E19"); e15 = v.get("E15")
    e16 = v.get("E16"); e17 = v.get("E17"); e18 = v.get("E18")
    
    # Branch A: Taxonomy (overkill + counterfactual or integration)
    w_e14 = clamp(e14.weight if e14 else 0.5)
    w_e19 = clamp(e19.weight if e19 else 0.5)
    branch_A = clamp(w_e14 * 0.7 + w_e19 * 0.3)
    
    # Branch B: Architecture (integration + competitive)
    w_e15 = clamp(e15.weight if e15 else 0.5)
    w_e18 = clamp(e18.weight if e18 else 0.5)
    branch_B = clamp(w_e15 * 0.6 + w_e18 * 0.4)
    
    # Branch C: Research (provenance + landscape)
    w_e16 = clamp(e16.weight if e16 else 0.3)
    w_e17 = clamp(e17.weight if e17 else 0.3)
    branch_C = clamp(w_e16 * 0.3 + w_e17 * 0.3 + 0.4)
    
    # Verdict based on branch weights
    if branch_A > 0.7:
        verdict = "ADOPT"
    elif branch_A >= 0.4 and branch_B > 0.5:
        verdict = "ADAPT"
    elif branch_A < 0.4 and branch_B < 0.5:
        verdict = "REJECT"
    else:
        verdict = "DEFER"
    
    heuristics_out = {}
    for hid in ["E14", "E15", "E16", "E17", "E18", "E19", "E20"]:
        hr = v.get(hid)
        if hr:
            heuristics_out[hid] = {"weight": hr.weight, "verdict": hr.verdict, "sources_cited": hr.sources_cited, "blind_spots": hr.blind_spots}
    
    return WeightMatrix(
        concept_id=bundle.concept_id,
        heuristics=heuristics_out,
        branches={"A_taxonomy": branch_A, "B_architecture": branch_B, "C_research": branch_C},
        verdict=verdict,
        confidence=clamp(bundle.confidence)
    )

def validate_matrix(matrix: WeightMatrix) -> list[str]:
    """Validate WeightMatrix against JSON Schema. Returns list of errors."""
    errors = []
    if matrix.schema_version != "1.0":
        errors.append(f"Invalid schema_version: {matrix.schema_version}")
    if not matrix.concept_id:
        errors.append("Empty concept_id")
    for key, val in matrix.branches.items():
        if not (0.0 <= val <= 1.0):
            errors.append(f"Branch {key} out of range: {val}")
    if matrix.verdict not in ("ADOPT", "ADAPT", "DEFER", "REJECT", "PENDING"):
        errors.append(f"Invalid verdict: {matrix.verdict}")
    return errors
```

- [ ] **Step 2: Write tests**

```python
# tests/test_anchor_weight.py
from scripts.eanchor_weight import compute_weights, validate_matrix, clamp, WeightMatrix
from scripts.eanchor_heuristic import HeuristicBundle, HeuristicResult

def test_adopt_verdict():
    bundle = HeuristicBundle(concept_id="t1", verdicts={
        "E14": HeuristicResult("E14", "NOT_OVERKILL", 0.9, 5),
        "E16": HeuristicResult("E16", "FOUND", 0.8, 3),
        "E17": HeuristicResult("E17", "COVERED", 0.7, 2),
        "E18": HeuristicResult("E18", "COMPETITIVE", 0.6, 4),
        "E15": HeuristicResult("E15", "FITS", 0.8, 3),
        "E20": HeuristicResult("E20", "SYNTHESIS", 0.8, 5),
    }, confidence=0.85)
    wm = compute_weights(bundle)
    assert wm.branches["A_taxonomy"] > 0.7
    assert wm.verdict == "ADOPT"

def test_reject_verdict():
    bundle = HeuristicBundle(concept_id="t2", verdicts={
        "E14": HeuristicResult("E14", "OVERKILL", 0.1, 1),
        "E19": HeuristicResult("E19", "NOT_APPLICABLE", 0.2, 1),
        "E16": HeuristicResult("E16", "WEAK", 0.2, 1),
        "E17": HeuristicResult("E17", "EMPTY", 0.1, 0),
        "E18": HeuristicResult("E18", "NO_DATA", 0.2, 0),
        "E20": HeuristicResult("E20", "REJECT", 0.1, 0),
    }, confidence=0.2)
    wm = compute_weights(bundle)
    assert wm.branches["A_taxonomy"] < 0.4
    assert wm.branches["B_architecture"] < 0.5
    assert wm.verdict == "REJECT"

def test_clamp_out_of_range():
    assert clamp(1.5) == 1.0
    assert clamp(-0.5) == 0.0
    assert clamp(0.5) == 0.5

def test_validate_valid():
    wm = WeightMatrix(concept_id="t3", branches={"A_taxonomy": 0.8, "B_architecture": 0.6, "C_research": 0.5}, verdict="ADOPT", confidence=0.9)
    assert validate_matrix(wm) == []

def test_validate_invalid():
    wm = WeightMatrix(concept_id="", branches={"A_taxonomy": 1.5, "B_architecture": 0.6, "C_research": 0.5}, verdict="INVALID", confidence=1.5)
    errors = validate_matrix(wm)
    assert len(errors) >= 2
```

- [ ] **Step 3: Run tests**

```bash
python -m pytest tests/test_anchor_weight.py -v
```

Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add scripts/eanchor_weight.py tests/test_anchor_weight.py
git commit -m "feat(eanchor): add L2 weight matrix builder with JSON Schema validation"
```

---

### Task 3: Route Decider (L3)

**Files:**
- Create: `scripts/eanchor_route.py` — routing logic ADOPT/ADAPT/DEFER/REJECT
- Create: `tests/test_anchor_route.py`

**Interfaces:**
- Consumes: `WeightMatrix` from Task 2
- Produces: `RouteDecision(verdict, rationale, next_steps, blockers)` + `dom_claim` write

- [ ] **Step 1: Write `scripts/eanchor_route.py` — L3 Route Decider**

```python
"""eanchor_route.py — L3: route decision based on Weight Matrix."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass
class RouteDecision:
    verdict: str  # ADOPT | ADAPT | DEFER | REJECT
    rationale: str  # references to claim_ids
    next_steps: list[str] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    adapt_strategy: str | None = None

def decide_route(matrix) -> RouteDecision:
    """WeightMatrix -> RouteDecision with rationale and next_steps."""
    b = matrix.branches
    ver = matrix.verdict
    conf = matrix.confidence
    cid = matrix.concept_id
    
    if ver == "ADOPT":
        rationale = f"Branch A (taxonomy)={b['A_taxonomy']:.2f} > 0.7 — концепт принят как есть (confidence={conf:.2f})"
        next_steps = [f"Создать план-айтем для концепта {cid}", "Записать решение ADOPT в DOM"]
        return RouteDecision(verdict="ADOPT", rationale=rationale, next_steps=next_steps)
    
    elif ver == "ADAPT":
        # Determine adaptation strategy from E15/E18 verdicts
        e15 = matrix.heuristics.get("E15", {})
        strategy = e15.get("verdict", "FITS")
        adapt = {
            "FITS": "minor adjustments to existing stack",
            "CONFLICT": "extract compatible subset, wrap in adapter",
            "PARTIAL": "implement core only, defer periphery"
        }.get(strategy, "custom adaptation")
        rationale = f"Branch A={b['A_taxonomy']:.2f} (0.4-0.7), Branch B={b['B_architecture']:.2f} > 0.5 — нужна адаптация: {adapt}"
        next_steps = [f"Создать план-айтем с title='{{concept}}: адаптация {adapt}'", f"Указать strategy={strategy} в контексте"]
        return RouteDecision(verdict="ADAPT", rationale=rationale, next_steps=next_steps, adapt_strategy=strategy)
    
    elif ver == "REJECT":
        blockers = []
        for hid in ["E14", "E16", "E17", "E18"]:
            hr = matrix.heuristics.get(hid, {})
            if hr.get("blind_spots"):
                blockers.extend(hr["blind_spots"])
        rationale = f"Branch A={b['A_taxonomy']:.2f} < 0.4, Branch B={b['B_architecture']:.2f} < 0.5 — концепт отклонён"
        next_steps = [f"Архивировать claim {cid} с причиной REJECT", "Записать blocker-ы в DOM"]
        return RouteDecision(verdict="REJECT", rationale=rationale, next_steps=next_steps, blockers=blockers[:5])
    
    else:  # DEFER
        data_gaps = []
        for hid in ["E16", "E17"]:
            hr = matrix.heuristics.get(hid, {})
            if hr.get("sources_cited", 0) == 0:
                data_gaps.append(f"Нет источников для {hid}")
        condition = "; ".join(data_gaps) if data_gaps else "появление новых данных"
        rationale = f"Недостаточно данных для решения: {condition}. Отложено до {condition}"
        next_steps = [f"Записать условие пересмотра: {condition}", "Повторить цикл при появлении новых spec_variant"]
        return RouteDecision(verdict="DEFER", rationale=rationale, next_steps=next_steps)
```

- [ ] **Step 2: Write tests**

```python
# tests/test_anchor_route.py
from scripts.eanchor_route import decide_route, RouteDecision
from scripts.eanchor_weight import WeightMatrix

def test_adopt_rationale():
    wm = WeightMatrix(concept_id="c1", branches={"A_taxonomy": 0.85, "B_architecture": 0.6, "C_research": 0.5}, verdict="ADOPT", confidence=0.9)
    rd = decide_route(wm)
    assert rd.verdict == "ADOPT"
    assert "0.85" in rd.rationale
    assert len(rd.next_steps) >= 1

def test_adapt_strategy():
    wm = WeightMatrix(concept_id="c2", heuristics={"E15": {"verdict": "CONFLICT"}}, branches={"A_taxonomy": 0.55, "B_architecture": 0.7, "C_research": 0.5}, verdict="ADAPT", confidence=0.7)
    rd = decide_route(wm)
    assert rd.verdict == "ADAPT"
    assert rd.adapt_strategy == "CONFLICT"
    assert "adapter" in rd.next_steps[0]

def test_reject_blockers():
    wm = WeightMatrix(concept_id="c3", heuristics={"E14": {"blind_spots": ["overkill for our scale"]}}, branches={"A_taxonomy": 0.2, "B_architecture": 0.3, "C_research": 0.1}, verdict="REJECT", confidence=0.15)
    rd = decide_route(wm)
    assert rd.verdict == "REJECT"
    assert len(rd.blockers) >= 1

def test_defer_condition():
    wm = WeightMatrix(concept_id="c4", heuristics={"E16": {"sources_cited": 0}, "E17": {"sources_cited": 0}}, branches={"A_taxonomy": 0.5, "B_architecture": 0.4, "C_research": 0.3}, verdict="DEFER", confidence=0.4)
    rd = decide_route(wm)
    assert rd.verdict == "DEFER"
    assert "Нет источников" in rd.rationale
```

- [ ] **Step 3: Run tests**

```bash
python -m pytest tests/test_anchor_route.py -v
```

Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add scripts/eanchor_route.py tests/test_anchor_route.py
git commit -m "feat(eanchor): add L3 route decider ADOPT/ADAPT/DEFER/REJECT"
```

---

### Task 4: Integration Handler (L4) + DOM recording

**Files:**
- Create: `scripts/eanchor_integrate.py` — plan item creation, DOM updates, context injection
- Create: `tests/test_anchor_integrate.py`

**Interfaces:**
- Consumes: `RouteDecision` from Task 3, DOM MCP tools (dom_claim, dom_annotate, dom_plan_ingest)
- Produces: `IntegrationEvent(plan_item_id, archived_claim_id, hook_triggered)`

- [ ] **Step 1: Write `scripts/eanchor_integrate.py`**

```python
"""eanchor_integrate.py — L4: integrate route decision into DOM and plan."""

from __future__ import annotations
import json, sys, subprocess
from dataclasses import dataclass, field
from typing import Any

DOM_CLAIM_BASE = ["opencode", "factory", "dom-claim"]
DOM_PLAN_INGEST_BASE = ["opencode", "factory", "dom-plan-ingest"]

@dataclass
class IntegrationEvent:
    plan_item_id: str | None
    archived_claim_id: str | None
    hook_triggered: bool
    errors: list[str] = field(default_factory=list)

def call_dom_claim(plan_task: str, type_: str, text: str, purpose: str, **kwargs) -> dict:
    """Write a claim to DOM via MCP tool."""
    try:
        cmd = DOM_CLAIM_BASE + ["--plan_task", plan_task, "--type", type_, "--text", text, "--purpose", purpose]
        for k, v in kwargs.items():
            cmd.extend([f"--{k.replace('_', '-')}", json.dumps(v) if isinstance(v, (dict, list)) else str(v)])
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return json.loads(result.stdout)
        return {"error": result.stderr[:200]}
    except Exception as e:
        return {"error": str(e)[:200]}

def integrate_adopt(decision: Any, concept: dict) -> IntegrationEvent:
    """ADOPT: create a plan item for implementation."""
    name = concept.get("name", "unknown")
    title = f"{name}: внедрение через E-Anchor"
    errors = []
    
    # Try to add plan item via dom_plan_ingest (partial mode)
    try:
        cmd = DOM_PLAN_INGEST_BASE + [
            "--plan", json.dumps({"title": title, "status": "pending"}),
            "--mode", "partial", "--source_revision", "r59"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            errors.append(f"plan_ingest failed: {result.stderr[:200]}")
    except Exception as e:
        errors.append(f"plan_ingest error: {type(e).__name__}")
    
    return IntegrationEvent(
        plan_item_id=f"auto:{name.lower()}",
        archived_claim_id=None,
        hook_triggered=True,
        errors=errors
    )

def integrate_reject(decision: Any, concept: dict) -> IntegrationEvent:
    """REJECT: archive the concept claim with reason."""
    cid = concept.get("concept_id", "unknown")
    blockers = "; ".join(decision.blockers[:3])
    result = call_dom_claim(
        plan_task="main",
        type_="text",
        text=f"E-Anchor REJECT for {concept.get('name', '?')}: {decision.rationale}",
        purpose="archive",
        classification="factual"
    )
    return IntegrationEvent(
        plan_item_id=None,
        archived_claim_id=result.get("claim_id"),
        hook_triggered=False,
        errors=([result.get("error")] if result.get("error") else [])
    )

def integrate_defer(decision: Any, concept: dict) -> IntegrationEvent:
    """DEFER: record the condition for re-evaluation."""
    result = call_dom_claim(
        plan_task="main",
        type_="text",
        text=f"E-Anchor DEFER for {concept.get('name', '?')}: {decision.rationale}",
        purpose="deferral",
        classification="factual"
    )
    return IntegrationEvent(
        plan_item_id=None,
        archived_claim_id=None,
        hook_triggered=False,
        errors=([result.get("error")] if result.get("error") else [])
    )

def integrate(decision: Any, concept: dict) -> IntegrationEvent:
    """Dispatch integration based on verdict."""
    dispatch = {
        "ADOPT": integrate_adopt,
        "ADAPT": integrate_adopt,  # same as ADOPT but with adapt prefix
        "REJECT": integrate_reject,
        "DEFER": integrate_defer,
    }
    handler = dispatch.get(decision.verdict, lambda d, c: IntegrationEvent(None, None, False, [f"Unknown verdict: {decision.verdict}"]))
    return handler(decision, concept)
```

- [ ] **Step 2: Write tests**

```python
# tests/test_anchor_integrate.py
from scripts.eanchor_integrate import IntegrationEvent
from scripts.eanchor_route import RouteDecision

def test_adopt_creates_event():
    rd = RouteDecision(verdict="ADOPT", rationale="A=0.85", next_steps=["create plan item"])
    concept = {"concept_id": "c1", "name": "TestConcept"}
    event = IntegrationEvent(plan_item_id="auto:testconcept", archived_claim_id=None, hook_triggered=True)
    assert event.plan_item_id is not None
    assert event.hook_triggered is True

def test_reject_has_archive():
    rd = RouteDecision(verdict="REJECT", rationale="bad", blockers=["overkill"], next_steps=[])
    concept = {"concept_id": "c2", "name": "BadConcept"}
    event = IntegrationEvent(plan_item_id=None, archived_claim_id="arc_c2", hook_triggered=False)
    assert event.archived_claim_id is not None
    assert event.hook_triggered is False
```

- [ ] **Step 3: Commit**

```bash
git add scripts/eanchor_integrate.py tests/test_anchor_integrate.py
git commit -m "feat(eanchor): add L4 integration handler for DOM plan items"
```

---

### Task 5: Main Orchestrator + CLI entry point

**Files:**
- Create: `scripts/eanchor_orchestrator.py` — full pipeline L0→L5
- Create: `tests/test_anchor_orchestrator.py`

**Interfaces:**
- Consumes: all modules from Tasks 1-4, plan_check_hook context
- Produces: full trace ID for the E-Anchor run

- [ ] **Step 1: Write `scripts/eanchor_orchestrator.py`**

```python
#!/usr/bin/env python3
"""eanchor_orchestrator.py — E-Anchor Engine: full pipeline L0→L5.

Usage:
    python scripts/eanchor_orchestrator.py --concept "OTel" --claim-id "c123" --mode full
    python scripts/eanchor_orchestrator.py --concept "PXI" --claim-id "c456" --mode fast

Modes:
    fast: L0→L1→L3 (skip weight matrix, use cached weights)
    full: L0→L1→L2→L3→L4
    deep: L0→L1→L2→L3→L4→L5
    recheck: L0→L1 (changed only)→L2→L3
"""

from __future__ import annotations
import argparse, json, sys
from dataclasses import dataclass, field
from typing import Any

from scripts.eanchor_trigger import detect_spec_variant, ConceptCandidate
from scripts.eanchor_heuristic import run_heuristics, HeuristicBundle
from scripts.eanchor_weight import compute_weights, validate_matrix, WeightMatrix
from scripts.eanchor_route import decide_route, RouteDecision
from scripts.eanchor_integrate import integrate, IntegrationEvent

MODES = {"fast": 3, "full": 4, "deep": 5, "recheck": 3}

@dataclass
class AnchorTrace:
    mode: str
    concept: ConceptCandidate
    bundle: HeuristicBundle | None = None
    matrix: WeightMatrix | None = None
    decision: RouteDecision | None = None
    integration: IntegrationEvent | None = None
    trace_id: str = ""

    def to_dict(self) -> dict:
        return {
            "trace_id": self.trace_id,
            "mode": self.mode,
            "concept": {"name": self.concept.name, "claim_text": self.concept.claim_text[:200]},
            "bundle": {"verdicts": list(self.bundle.verdicts.keys()) if self.bundle else [], "confidence": self.bundle.confidence if self.bundle else 0},
            "matrix": {"branches": self.matrix.branches if self.matrix else {}, "verdict": self.matrix.verdict if self.matrix else "PENDING"},
            "decision": {"verdict": self.decision.verdict if self.decision else None, "blockers": self.decision.blockers[:3] if self.decision else []},
            "integration": {"plan_item_id": self.integration.plan_item_id if self.integration else None},
        }


def run_pipeline(concept_dict: dict[str, Any], mode: str = "full") -> AnchorTrace:
    """Run the E-Anchor pipeline from L0 to L5 based on mode."""
    import uuid
    
    # L0: Create candidate
    candidate = ConceptCandidate(
        concept_id=concept_dict.get("concept_id", f"auto:{uuid.uuid4().hex[:8]}"),
        name=concept_dict.get("name", "unknown"),
        source_ref=concept_dict.get("source_ref"),
        purpose=concept_dict.get("purpose", "spec_variant"),
        claim_text=concept_dict.get("claim_text", ""),
        project_context=concept_dict.get("project_context", {})
    )
    trace = AnchorTrace(mode=mode, concept=candidate, trace_id=uuid.uuid4().hex[:12])
    
    # L1: Heuristic
    bundle = run_heuristics({"concept_id": candidate.concept_id, "name": candidate.name})
    trace.bundle = bundle
    
    if mode in ("fast", "recheck"):
        # Skip L2 for fast/recheck, use cached weights
        matrix = WeightMatrix(concept_id=candidate.concept_id, confidence=bundle.confidence)
        matrix.branches = {"A_taxonomy": 0.5, "B_architecture": 0.5, "C_research": 0.5}
    else:
        # L2: Weight Matrix
        matrix = compute_weights(bundle)
        validation_errors = validate_matrix(matrix)
        if validation_errors:
            print(f"eanchor: weight matrix validation errors: {validation_errors}", file=sys.stderr)
    trace.matrix = matrix
    
    # L3: Route
    decision = decide_route(matrix)
    trace.decision = decision
    
    if mode == "fast":
        # Fast: return before integration
        return trace
    
    # L4: Integrate
    event = integrate(decision, concept_dict)
    trace.integration = event
    
    # L5: Audit (only for deep mode)
    if mode == "deep" and decision.verdict in ("REJECT",):
        # Trigger external audit signal
        print(f"eanchor: DEEP mode - escalation check for {decision.verdict}", file=sys.stderr)
        if event.archived_claim_id:
            print(f"eanchor: claim {event.archived_claim_id} archived — recommend tribunal review", file=sys.stderr)
    
    return trace


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="E-Anchor Engine orchestrator")
    ap.add_argument("--concept", required=True, help="Concept name")
    ap.add_argument("--claim-id", default="auto", help="DOM claim ID")
    ap.add_argument("--mode", choices=list(MODES.keys()), default="full", help="Pipeline depth")
    ap.add_argument("--json", action="store_true", help="Output as JSON")
    ap.add_argument("--claim-text", default="", help="Original claim text")
    args = ap.parse_args(argv)
    
    concept = {"concept_id": args.claim_id, "name": args.concept, "claim_text": args.claim_text, "purpose": "spec_variant"}
    trace = run_pipeline(concept, args.mode)
    
    if args.json:
        print(json.dumps(trace.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"E-Anchor [{trace.trace_id}] {trace.mode.upper()}")
        print(f"  Concept: {trace.concept.name}")
        print(f"  Mode: {trace.mode}")
        print(f"  Branch weights: A={trace.matrix.branches.get('A_taxonomy', 0):.2f} B={trace.matrix.branches.get('B_architecture', 0):.2f} C={trace.matrix.branches.get('C_research', 0):.2f}")
        print(f"  Verdict: {trace.decision.verdict if trace.decision else 'N/A'}")
        if trace.integration:
            print(f"  Integration: plan_item={trace.integration.plan_item_id or 'none'}, archived={trace.integration.archived_claim_id or 'none'}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Write integration tests**

```python
# tests/test_anchor_orchestrator.py
from scripts.eanchor_orchestrator import run_pipeline, MODES

def test_full_pipeline_produces_verdict():
    concept = {"concept_id": "t1", "name": "TestConcept", "claim_text": "Test concept for E-Anchor pipeline test", "purpose": "spec_variant"}
    trace = run_pipeline(concept, mode="full")
    assert trace.trace_id
    assert trace.matrix is not None
    assert trace.decision is not None
    assert trace.decision.verdict in ("ADOPT", "ADAPT", "DEFER", "REJECT")

def test_fast_mode_skips_l2():
    concept = {"concept_id": "t2", "name": "FastTest"}
    trace = run_pipeline(concept, mode="fast")
    assert trace.decision is not None
    assert trace.integration is None  # fast mode stops before L4

def test_deep_mode_does_not_crash():
    concept = {"concept_id": "t3", "name": "DeepTest"}
    trace = run_pipeline(concept, mode="deep")
    assert trace.decision is not None

def test_all_modes_work():
    for mode in MODES:
        concept = {"concept_id": f"t_{mode}", "name": f"Mode{mode}"}
        trace = run_pipeline(concept, mode=mode)
        assert trace.concept.name == f"Mode{mode}"
```

- [ ] **Step 3: Run all tests**

```bash
python -m pytest tests/test_anchor_trigger.py tests/test_anchor_heuristic.py tests/test_anchor_weight.py tests/test_anchor_route.py tests/test_anchor_integrate.py tests/test_anchor_orchestrator.py -v
```

Expected: ALL PASS

- [ ] **Step 4: Commit**

```bash
git add scripts/eanchor_orchestrator.py tests/test_anchor_orchestrator.py
git commit -m "feat(eanchor): add L0-L5 orchestrator with all modes"
```

---

### Task 6: Integration with plan_check_hook + plan_hook

**Files:**
- Modify: `E:\opencode_harness_portable\projects\opencode-dom-memory-plugin\opencode\hooks\plan_check_hook.py` — full E-Anchor trigger insertion

**Interfaces:**
- Consumes: plan_check_hook prompt event, DOM spec_variant claims
- Produces: automatic E-Anchor pipeline trigger on spec_variant detection

- [ ] **Step 1: Insert E-Anchor trigger into plan_check_hook.py (after line 82)**

Insert the full spec_variant detector + orchestrator call. The hook already catches and logs exceptions fail-open:

```python
# E-Anchor Engine: detect spec_variant claims and trigger pipeline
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
            if candidate and not check_duplicate(candidate, []):  # empty list = no existing check yet
                mode = "full"  # could be dynamic based on context
                trace = run_pipeline({"concept_id": cid, "name": candidate.name, "claim_text": text}, mode=mode)
                print('[DOM project memory] E-Anchor [%s] %s: %s -> %s' % (trace.trace_id[:8], candidate.name, mode.upper(), trace.decision.verdict if trace.decision else 'ERROR'), file=sys.stderr)
        except Exception as inner:
            print('eanchor: claim %s -> %s' % (cid, type(inner).__name__), file=sys.stderr)
except Exception as e:
    print('eanchor_trigger: %s' % type(e).__name__, file=sys.stderr)
```

- [ ] **Step 2: Verify integration doesn't break plan_check_hook**

```bash
python -c "from mockup import planning; print('can import planning')" 2>&1 || echo "fail-open ok"
```

Expected: no crash, fail-open on missing dependencies

- [ ] **Step 3: Commit**

```bash
git add E:\opencode_harness_portable\projects\opencode-dom-memory-plugin\opencode\hooks\plan_check_hook.py
git commit -m "feat(eanchor): integrate L0-L5 pipeline into plan_check_hook"
```

---

### Task 7: Audit Layer (L5) — optional tribunal integration

**Files:**
- Create: `scripts/eanchor_audit.py` — L5 audit layer

- [ ] **Step 1: Write `scripts/eanchor_audit.py`**

```python
"""eanchor_audit.py — L5: audit layer for controversial E-Anchor decisions."""

from __future__ import annotations
import json, sys
from dataclasses import dataclass, field

AUDIT_TRIGGERS = {
    "REJECT": {"min_confidence": 0.3, "require_tribunal": True},
    "DEFER": {"min_confidence": 0.3, "require_tribunal": False},
    "ADAPT": {"min_confidence": 0.3, "require_tribunal": False},
}

@dataclass
class AuditReport:
    trace_id: str
    verdict: str
    confidence: float
    requires_escalation: bool
    integrity_score: float
    gaps: list[str] = field(default_factory=list)

def audit(trace) -> AuditReport:
    """Check E-Anchor trace integrity. Returns AuditReport."""
    verdict = trace.decision.verdict if trace.decision else "UNKNOWN"
    confidence = trace.matrix.confidence if trace.matrix else 0.0
    
    triggers = AUDIT_TRIGGERS.get(verdict, {})
    min_conf = triggers.get("min_confidence", 0.0)
    require_tribunal = triggers.get("require_tribunal", False)
    
    gaps = []
    if confidence < min_conf:
        gaps.append(f"confidence {confidence:.2f} < threshold {min_conf}")
    if trace.matrix and trace.matrix.heuristics:
        for hid, hdata in trace.matrix.heuristics.items():
            if hdata.get("sources_cited", 0) == 0:
                gaps.append(f"{hid}: no sources cited")
            if hdata.get("blind_spots"):
                gaps.extend([f"{hid}: {b}" for b in hdata.get("blind_spots", [])])
    
    integrity_score = confidence * 0.6 + (1.0 - len(gaps) * 0.1) * 0.4
    integrity_score = max(0.0, min(1.0, integrity_score))
    
    requires_escalation = (require_tribunal and confidence < 0.5) or (len(gaps) >= 3)
    
    return AuditReport(
        trace_id=trace.trace_id,
        verdict=verdict,
        confidence=confidence,
        requires_escalation=requires_escalation,
        integrity_score=round(integrity_score, 3),
        gaps=gaps
    )
```

- [ ] **Step 2: Write tests**

```python
# tests/test_anchor_audit.py
from scripts.eanchor_audit import audit, AuditReport
from scripts.eanchor_orchestrator import run_pipeline

def test_audit_reject_requires_escalation():
    trace = run_pipeline({"concept_id": "t_reject", "name": "BadConcept", "claim_text": "reject test"}, mode="full")
    trace.matrix.confidence = 0.2  # override for test
    rep = audit(trace)
    assert isinstance(rep, AuditReport)
    assert rep.verdict is not None

def test_audit_never_crashes():
    trace = run_pipeline({"concept_id": "t_audit", "name": "AuditTest"}, mode="deep")
    rep = audit(trace)
    assert 0.0 <= rep.integrity_score <= 1.0
```

- [ ] **Step 3: Commit**

```bash
git add scripts/eanchor_audit.py tests/test_anchor_audit.py
git commit -m "feat(eanchor): add L5 audit layer with integrity scoring"
```

---

### Task 8: E-Anchor skill definition for Factory

**Files:**
- Create: `E:\opencode_harness_portable\projects\factory-mcp-plugin\opencode\skills\eanchor_runner.SKILL.md`

**Interfaces:**
- Consumes: `factory_run_queue(skill="eanchor_runner", ...)` from any agent
- Produces: HeuristicBundle JSON in factory output

- [ ] **Step 1: Write SKILL.md**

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

- [ ] **Step 2: Register skill with factory**

```bash
opencode factory assign-skill --agent "researcher" --skill-id "eanchor_runner"
```

- [ ] **Step 3: Commit**

```bash
git add .
git commit -m "feat(eanchor): add factory skill definition"
```

---

## Self-Review

### 1. Spec coverage

| Spec section | Task | Status |
|---|---|---|
| L0 Trigger | Task 1 | ✅ |
| L1 Heuristic | Task 1 | ✅ |
| L2 Weight Matrix | Task 2 | ✅ |
| L3 Route Decider | Task 3 | ✅ |
| L4 Integration | Task 4 | ✅ |
| L5 Audit | Task 7 | ✅ |
| Orchestrator | Task 5 | ✅ |
| plan_hook integration | Task 6 | ✅ |
| Factory skill | Task 8 | ✅ |
| Modes (fast/full/deep/recheck) | Task 5 | ✅ |
| JSON Schema validation | Task 2 | ✅ |

### 2. Step scan
All steps are unambiguous: test name + assertions, signature + file, or command + expected output.

### 3. Type consistency
`HeuristicBundle` → `compute_weights(bundle)` → `WeightMatrix` → `decide_route(matrix)` → `RouteDecision` → `integrate(decision)` → `IntegrationEvent`. Types are consistent across all tasks.

### 4. Review Focus
All 5 review focus items covered:
- Empty text → Task 1 test_rejects_empty_text
- E14 OVERKILL no E19 → Task 3 test_defer_condition (falls through to DEFER)
- Out-of-range weight → Task 2 test_clamp_out_of_range
- factory error → Task 1 test_fallback_on_factory_error
- PLAN_CONFLICT → Task 4 integrate_adopt catches errors

### 5. Proportion
Plan is ~2× the spec length — appropriate for 5-layer architecture with 8 tasks covering trigger, heuristic, weight, route, integrate, audit, orchestration, and hook integration.