# Domain capability blocks: physics, chemistry, mathematics

**Purpose:** keep migrated skills/tools visible after server moves, and define how
domain libraries enter Researcher Core without becoming authoritative state.

The core rule is unchanged: domain libraries, skills, MCP servers, and legacy
scripts are **capability providers**. They return typed observations,
computations, candidates, figures, or reports. Only `ClaimRegistry` and validated
graph transactions can admit state.

---

## 1. Unified block contract

Each domain block is described as:

```yaml
domain_block:
  id: "domain.physics"
  capabilities: []
  skills_present_in_profile: []
  likely_backend_libraries: []
  legacy_or_server_candidates: []
  output_contracts: []
  validation_gates: []
  migration_risks: []
```

Mandatory adapter rules:

- no direct writes to graph/materialized state;
- all numeric outputs include units, method, parameters, version, and source of constants;
- all stochastic outputs include seed, sampler/model version, and run metadata;
- all external data lookups include provider, query, retrieved_at, and stable IDs;
- all figures/tables are derived artifacts, not evidence by themselves;
- all failures are typed: unsupported dependency, provider unavailable, invalid input,
  timeout, incompatible version, or non-reproducible output.

---

## 2. Physics block

```yaml
domain_block:
  id: "domain.physics"
  capabilities:
    - physics.constants.lookup
    - physics.units.validate
    - physics.dimensionless_groups
    - physics.ode.solve
    - physics.pde.solve
    - physics.wave.simulate
    - physics.fluid.simulate
    - physics.thermo.compute
    - physics.hamiltonian.integrate
    - physics.statmech.simulate
    - physics.dynamical_systems.analyze
    - physics.spectral.analyze
    - physics.curve_fit
    - physics.visualize
    - physics.symbolic_regression
    - physics.sindy_identify
    - physics.conservation_law_discover
  skills_present_in_profile:
    - astropy
    - dimensional-analysis
    - physics-databases
    - ode-solver
    - pde-solver
    - wave-propagation
    - fluid-dynamics
    - fluidsim
    - thermodynamics
    - hamiltonian-mechanics
    - statistical-mechanics
    - dynamical-systems
    - spectral-analysis
    - physics-fitting
    - physics-visualization
    - symbolic-regression
    - sindy-identification
    - conservation-law-discovery
    - neural-operator
    - autoregressive-neural-pde-solver
    - shock-capturing-neural-operators
    - pinn-training
    - hdf5-pde-data-loading
  likely_backend_libraries:
    - numpy
    - scipy
    - sympy
    - astropy
    - matplotlib
    - pint
    - emcee
    - pymc
    - fluidsim
    - deepxde
    - torch
    - neuraloperator / FNO-family repos
    - pysindy
    - pysr
  legacy_or_server_candidates:
    - deterministic numeric comparators from old Hermes/researcher scripts
    - unit conversion and thermodynamics validators
    - PDEBench/HDF5 data loaders
    - old plotting and physics verification notebooks/scripts, if present in server dump
  output_contracts:
    - QuantityProposal with unit and uncertainty
    - DerivationProposal with formula and input quantities
    - ValidationEvent for unit/dimensional/numeric checks
    - ArtifactReference for generated figures/tables
  validation_gates:
    - dimensional consistency before numeric comparison
    - constants from physics-databases, not hardcoded
    - deterministic seed for simulations
    - reference/bubble cases for solvers
    - conservation/error bound checks where applicable
  migration_risks:
    - hidden hardcoded constants in old scripts
    - non-deterministic simulation defaults
    - C/Fortran/NumPy internals not visible to Python interceptors
    - confusing technical convergence with epistemic support
```

---

## 3. Chemistry and drug-discovery block

```yaml
domain_block:
  id: "domain.chemistry"
  capabilities:
    - chemistry.smiles.validate
    - chemistry.descriptors.compute
    - chemistry.fingerprint.compute
    - chemistry.similarity.search
    - chemistry.substructure.search
    - chemistry.admet.predict
    - chemistry.admet.explain
    - chemistry.docking.pose_predict
    - chemistry.binding_affinity.estimate
    - chemistry.pocket.detect
    - chemistry.denovo.generate
    - chemistry.lead.optimize
    - chemistry.pubchem.lookup
    - chemistry.chembl.lookup
    - chemistry.drugbank.lookup
    - chemistry.kegg.lookup
    - chemistry.reactome.lookup
    - chemistry.fda.lookup
    - chemistry.clinical_trials.lookup
    - chemistry.spectra.compare
    - chemistry.quantum.compute
  skills_present_in_profile:
    - rdkit
    - datamol
    - medchem
    - smiles-validation
    - molecule-visualization
    - molfeat
    - deepchem
    - pytdc
    - torchdrug
    - torch-geometric
    - admet-prediction
    - admet-reasoning
    - molecular-docking
    - diffdock
    - binding-affinity
    - pocket-detection
    - denovo-design
    - molecular-optimization
    - multi-objective-optimization
    - molecular-rag
    - pubchem-database
    - chembl-database
    - drugbank-database
    - fda-database
    - clinicaltrials-database
    - kegg-database
    - reactome-database
    - pdb-database
    - alphafold-database
    - structure-prediction
    - rowan
    - matchms
    - pyopenms
  likely_backend_libraries:
    - rdkit
    - datamol
    - molfeat
    - deepchem
    - pytdc
    - torchdrug
    - torch-geometric
    - diffdock
    - vina / AutoDock-family tools
    - pubchempy
    - chembl_webresource_client
    - biopython
    - matchms
    - pyopenms
    - rowan python API
  legacy_or_server_candidates:
    - old molecule validators and ADMET runners
    - docking wrappers and binding-score normalizers
    - local compound/library caches
    - previous MCP/database adapters for PDB, PubChem, ChEMBL, OpenAlex-linked literature
  output_contracts:
    - StructureProposal with canonical SMILES/InChI and validation result
    - MoleculePropertyObservation with method/model/version
    - DockingPoseObservation with protein/ligand IDs, pose file, score, confidence
    - ADMETObservation with endpoint, model, applicability caveat
    - SourceCandidate for database/literature records
  validation_gates:
    - strict SMILES parse and canonicalization
    - unit normalization for IC50/Ki/Kd and affinity scores
    - model applicability/domain checks for ADMET/QSAR
    - pose sanity checks before affinity interpretation
    - external database provenance and stable IDs
  migration_risks:
    - generated molecules invalid after textual edits
    - mixing docking score with experimental affinity
    - stale or authenticated database dumps lost during migration
    - hidden local environment assumptions in old docking scripts
```

---

## 4. Mathematics, statistics, and computation block

```yaml
domain_block:
  id: "domain.mathematics"
  capabilities:
    - math.symbolic.compute
    - math.optimization.single_objective
    - math.optimization.multi_objective
    - math.graph.analyze
    - math.bayesian.infer
    - math.statistical_model.fit
    - math.statistical_test.select
    - math.ml.train_baseline
    - math.explain_model
    - math.dimension_reduce
    - math.dataframe.process
    - math.distributed.compute
    - math.array_store.read_write
    - math.visualize
    - math.octave_matlab.run
  skills_present_in_profile:
    - sympy
    - scipy/scikit-learn via scikit-learn skill
    - statsmodels
    - statistical-analysis
    - bayesian-inference
    - pymc-bayesian-modeling
    - pymoo
    - networkx
    - shap
    - umap-learn
    - polars
    - dask
    - ray-data
    - zarr-python
    - matplotlib
    - matlab
    - simpy
  likely_backend_libraries:
    - sympy
    - numpy
    - scipy
    - scikit-learn
    - statsmodels
    - pymc
    - emcee
    - pymoo
    - networkx
    - shap
    - umap-learn
    - polars
    - dask
    - ray
    - zarr
    - matplotlib
    - octave / matlab runtime
    - simpy
  legacy_or_server_candidates:
    - old numeric comparator scripts
    - evidence contract validators
    - deterministic post-processors and synthesizers
    - benchmark runners and autoresearch loops
  output_contracts:
    - ComputationObservation with code hash, environment, inputs, outputs
    - QuantityProposal with uncertainty and unit if physical
    - ModelFitObservation with diagnostics and residual checks
    - OptimizationObservation with metric, constraints, baseline, best result
    - GraphMetricObservation with node/edge scope
  validation_gates:
    - deterministic seeds and frozen inputs
    - residual/diagnostic checks for fits
    - no p-value-only conclusions without assumptions
    - metric direction and baseline declared for optimization
    - data shape/schema checks before computation
  migration_risks:
    - notebook-only logic not captured as reusable adapters
    - accidental dependence on unavailable local packages
    - hardcoded thresholds in analysis scripts
    - figures interpreted as evidence without source data
```

---

## 5. Cross-domain infrastructure block

```yaml
domain_block:
  id: "domain.shared_research_infrastructure"
  capabilities:
    - literature.search
    - citation.resolve
    - document.extract
    - source.audit
    - claim.extract
    - claim.verify
    - artifact.export
    - harness.trace_check
    - policy.lint
    - debt.scan
  skills_present_in_profile:
    - conducting-scientific-research
    - research-workflows
    - research-lookup
    - perplexity-search
    - literature-review
    - citation-management
    - openalex-database
    - pubmed-database
    - biorxiv-database
    - markitdown
    - sources
    - compare
    - reproduce
    - verify
    - review
    - export
    - autoresearch
    - test-driven-development
    - verification-planning
    - doubt-driven-development
  likely_backend_libraries:
    - OpenAlex API clients
    - Crossref clients
    - Semantic Scholar clients
    - PubMed/Bio.Entrez
    - MarkItDown/document extraction tools
    - local corpus indexers
    - deterministic JSON/YAML validators
  legacy_or_server_candidates:
    - Z:/server/.hermes/mcp/academic_search_server.py
    - Z:/server/.hermes/mcp/doc_extract_server.py
    - Z:/server/.hermes/mcp/searxng_search_server.py
    - Z:/server/.hermes/profiles/resercher/mcp/literature_server.py
    - Z:/server/.hermes/profiles/resercher/mcp/literature_index.py
    - OpenAlex/Crossref/S2 dedupe and citation coverage scripts from server dump
  output_contracts:
    - SourceCandidate
    - ExtractedTextObservation
    - CitationObservation
    - ClaimProposal
    - VerificationObservation
    - ResearchServiceArtifact
  validation_gates:
    - source/evidence separation
    - exact span/hash for quoted evidence
    - anti-circularity checks
    - citation coverage check
    - writer context gate
    - artifact v0.2 checker
  migration_risks:
    - Linux path assumptions in restored agents/scripts
    - lost MCP server manifests
    - API keys or credentials embedded in old backups
    - prompt-only validators replacing deterministic checks
```

---

## 6. Migration checklist for recovered tools and skills

1. Record candidate file path and origin: active profile, server dump, GitHub repo,
   package dependency, or local notebook.
2. Classify into one domain block and one or more capabilities.
3. Wrap through an adapter descriptor before use.
4. Add a bubble test with a tiny fixed input and expected output shape.
5. Add provenance fields to the output contract.
6. Add policy keys for timeout, retries, max payload, model/backend choice, and
   any numeric thresholds.
7. Add generated artifacts to exclusion policy only if they are reports, not
   source-of-truth inputs.
8. Update this file when a recovered backend becomes active or is declared dead.

---

## 7. Current recovery status

```yaml
recovery_status:
  active_profile_skills_restored: true
  deterministic_runtime_scripts_restored: false
  server_dump_available: "Z:/server"
  local_core_runtime_path: "E:/барахло/Documents/Default Project/src/researcher_core"
  current_testing_mode: "soft harness + unittest + debt/artifact check"
  recovery_inventory: "15-migration-recovery-inventory.md"
  next_recovery_focus:
    - deterministic numeric comparator
    - evidence contract validator
    - local corpus adapter
    - academic search adapter
    - document extraction adapter
```
