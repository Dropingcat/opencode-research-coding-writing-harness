# Migration recovery inventory

**Purpose:** track recovered server/GitHub/local components after migration so
useful tools do not disappear and non-research infrastructure is not mistaken for
research capability.

Status labels:

- `candidate` — found, not assessed;
- `useful_adapter_source` — likely useful through an adapter;
- `ops_infrastructure` — operational component, not research evidence/tooling;
- `rejected` — intentionally not migrated;
- `active` — wrapped, tested, and available through capability registry.

---

## Current discovered items

```yaml
recovery_inventory:
  - id: "server.xrdp"
    status: "ops_infrastructure"
    discovered_from: "search-ms result for Z:/server xrdp"
    paths:
      - "Z:/server/etc/default/xrdp"
      - "Z:/server/etc/xrdp/xrdp.ini"
      - "Z:/server/etc/systemd/system/multi-user.target.wants/xrdp.service"
      - "Z:/server/bin/xrdp-sesrun"
      - "Z:/server/bin/xrdp-sesadmin"
      - "Z:/server/bin/xrdp-keygen"
      - "Z:/server/bin/xrdp-genkeymap"
      - "Z:/server/bin/xrdp-dis"
    observed_config:
      listen_port: 3389
      security_layer: "negotiate"
      crypt_level: "high"
      ssl_protocols: ["TLSv1.2", "TLSv1.3"]
      systemd_user: "xrdp"
      systemd_group: "xrdp"
    classification:
      domain_block: "operations.remote_access"
      research_capability: false
      adapter_needed_for_core: false
    migration_action:
      - "Do not import into researcher_core."
      - "Keep as server recovery/ops context only."
      - "If remote execution is rebuilt later, document access separately from scientific tools."
    risks:
      - "May expose remote-access assumptions from old server."
      - "Not evidence, not computation, not a domain skill."

  - id: "server.hermes.academic_search_mcp"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/.hermes/mcp/academic_search_server.py"
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["literature.search", "metadata.resolve"]
    migration_action:
      - "Wrap as AcademicSearchAdapter after R0 gates."
      - "Add request/response schema and bubble test before activation."

  - id: "server.hermes.doc_extract_mcp"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/.hermes/mcp/doc_extract_server.py"
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["document.extract"]
    migration_action:
      - "Wrap as DocumentExtractionAdapter after R0 gates."
      - "Require exact span/hash provenance in outputs."

  - id: "server.hermes.searxng_mcp"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/.hermes/mcp/searxng_search_server.py"
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["search.web"]
    migration_action:
      - "Keep behind fallback policy; web snippets cannot substitute full evidence."

  - id: "server.hermes.local_literature_index"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/.hermes/profiles/resercher/mcp/literature_server.py"
      - "Z:/server/.hermes/profiles/resercher/mcp/literature_index.py"
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["search.local", "source.fetch"]
    migration_action:
      - "Make LocalCorpusAdapter the first offline integration provider."
      - "Normalize Windows/Linux paths and avoid direct DB access from agents."

  - id: "server.hermes.resercher_profile"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/.hermes/profiles/resercher/README.md"
      - "Z:/server/.hermes/profiles/resercher/SOUL.md"
      - "Z:/server/.hermes/profiles/resercher/rules.yaml"
      - "Z:/server/.hermes/profiles/resercher/rules_balanced.yaml"
      - "Z:/server/.hermes/profiles/resercher/rules_lenient.yaml"
      - "Z:/server/.hermes/profiles/resercher/rules_strict.yaml"
    observed_design:
      principle: "LLM produces evidence; code decides"
      old_nodes: ["extractor", "stub_verifier", "synthesizer"]
      old_missing_gates: ["real sources", "quality gates", "checkpoint_resume", "artifact_hashes"]
      domain_focus: ["condensed_matter", "xrd", "nitriding", "crystallography"]
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["orchestration.reference", "policy.reference", "local_literature.reference"]
    migration_action:
      - "Use README/SOUL as design provenance, not runtime authority."
      - "Import deterministic policy ideas into config/research_policy.yaml only after tests."
      - "Do not copy .env, caches, memories, or model cache files."

  - id: "server.hermes.writer_mcp"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/.hermes/profiles/resercher/mcp/writer_server.py"
    observed_design:
      tools: ["write_artifact", "append_artifact", "read_artifact", "list_artifacts"]
      property: "atomic os.replace writes for long reports and Cyrillic/space paths"
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["artifact.write_atomic", "artifact.read"]
    migration_action:
      - "Wrap later as ArtifactWriterAdapter behind ArtifactBuilderPort/output port."
      - "Keep write permissions separate from scientific validation capabilities."

  - id: "server.projects.claimeai_service_runtime"
    status: "useful_adapter_source"
    paths:
      - "Z:/server/projects/claimeai-service/scripts/run_research.sh"
      - "Z:/server/projects/claimeai-service/scripts/run_pipeline.sh"
      - "Z:/server/projects/claimeai-service/scripts/run_extractor.sh"
      - "Z:/server/projects/claimeai-service/scripts/claimeai_wrapper.py"
      - "Z:/server/projects/claimeai-service/scripts/extractor_guard.py"
      - "Z:/server/projects/claimeai-service/scripts/factcheck_guard.py"
      - "Z:/server/projects/claimeai-service/scripts/numeric_comparator.py"
      - "Z:/server/projects/claimeai-service/scripts/merge_numeric.py"
      - "Z:/server/projects/claimeai-service/scripts/evidence_contract.py"
      - "Z:/server/projects/claimeai-service/scripts/post_processor.py"
      - "Z:/server/projects/claimeai-service/scripts/justification_check.py"
      - "Z:/server/projects/claimeai-service/scripts/escalation.py"
      - "Z:/server/projects/claimeai-service/scripts/judge_brief.py"
      - "Z:/server/projects/claimeai-service/scripts/synthesizer.py"
      - "Z:/server/projects/claimeai-service/scripts/verdict_schemas.py"
      - "Z:/server/projects/claimeai-service/scripts/units.py"
      - "Z:/server/projects/claimeai-service/scripts/formulas.py"
      - "Z:/server/projects/claimeai-service/scripts/uncertainty.py"
      - "Z:/server/projects/claimeai-service/scripts/verification/cascade.py"
      - "Z:/server/projects/claimeai-service/scripts/verification/circularity.py"
      - "Z:/server/projects/claimeai-service/scripts/verification/content_verdict.py"
      - "Z:/server/projects/claimeai-service/scripts/verification/verifier.py"
    observed_design:
      runner: "BRICKS deterministic runner"
      blocks: ["SPLIT", "SEARCH", "VERDICT", "NUMERIC", "EVIDENCE", "JUSTIFY", "ESCALATE", "TRIBUNAL", "SYNTHESIZE", "AUDIT"]
      principle: "LLM nodes produce witness artifacts; code validates schemas, budgets, caveats and final decisions"
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities:
        - "claim.extract_legacy"
        - "numeric.compare_legacy"
        - "evidence.contract_legacy"
        - "verdict.postprocess_legacy"
        - "escalation.plan_legacy"
        - "synthesis.legacy"
    migration_action:
      - "Do not run shell runner directly in core. Port deterministic blocks as Python adapters with bubble tests."
      - "First adapter candidates after R0: units/formulas/numeric_comparator/evidence_contract."
      - "Translate rules.yaml thresholds into versioned policy keys before use."

  - id: "server.opencode.research_papers_plugin"
    status: "candidate"
    paths:
      - "Z:/server/opencode/packages/opencode-research-papers@latest/node_modules/opencode-research-papers/dist/tools/research_papers.js"
      - "Z:/server/opencode/packages/opencode-research-papers@latest/node_modules/opencode-research-papers/dist/tools/research_papers.d.ts"
    observed_design:
      exports: ["createResearchPapersTool", "mergeAndDeduplicate", "normalizeTitle"]
      sources: ["arXiv", "OpenAlex"]
    classification:
      domain_block: "domain.shared_research_infrastructure"
      capabilities: ["literature.search", "paper.deduplicate"]
    migration_action:
      - "Inspect JS implementation before use."
      - "Prefer Python adapters if core remains Python-only; otherwise wrap as MCP/capsule provider."
```

---

## How to add a recovered component

1. Add exact path(s), source, and status.
2. Assign a domain block from `14-domain-capability-blocks.md` or mark as
   `ops_infrastructure`.
3. State whether it can ever become a research capability.
4. Define the adapter/capability name before any runtime integration.
5. Add a bubble test and policy keys before changing status to `active`.

---

## Separation rule

Remote access, OS services, package managers, shells, and server daemons are
operational context. They can help recover or run tools, but they are not
scientific sources, evidence, validators, or computational methods.
