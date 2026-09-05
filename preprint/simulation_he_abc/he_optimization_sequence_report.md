# He optimization sequence report: A/B/C probe test

Date: 2026-08-30  
Script: `optimize_he_sequence.py`  
Status: exploratory grid optimization, not publication-grade.

## Requested plan items covered

This run executes the practical items 4--7 from `probe_model_test_plan_2026-08-30.md`:

4. optimize an He radial/shell model A;
5. optimize the pair-coordinate model B on fixed A;
6. optimize low-rank C_R mode-correlation probes on fixed A/B;
7. compare energy/contact depth against the partial-wave table.

## Command

```powershell
python optimize_he_sequence.py --quick --n 20 --out he_optimized_sequence_n20_quick.csv
```

Quadrature settings:

- Hylleraas-coordinate deterministic integration;
- `n=20` Gauss points per dimension;
- `rmax=8.0`;
- small grid search, not continuous optimization.

## Result table

Result file: `he_optimized_sequence_n20_quick.csv`.

| Model | R | Parameters | Energy Ha | Error vs NR Ha | Var(E_L) | Contact | Contact rel. error | first PW L at least as accurate by E | first PW L at least as accurate by contact |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | `cusp3_d=0.95;w=0.25` | -2.8481784219 | 0.0555459551 | 1.67682 | 0.173303 | 62.96% | 0 | 0 |
| B | 0 | `b=1` | -2.8789387648 | 0.0247856123 | 0.06648 | 0.098745 | 7.15% | 0 | 5 |
| C | 1 | `mode_strength=0.12` | -2.8797425710 | 0.0239818060 | 0.06269 | 0.097951 | 7.89% | 1 | 5 |
| C | 2 | `mode_strength=0.12` | -2.8797752936 | 0.0239490835 | 0.06237 | 0.097873 | 7.97% | 1 | 5 |

`first PW L at least as accurate` means the first row of `partial_wave_boundary_table.csv` whose listed error is no larger than the probe-model error. It is not a claim of identical wavefunction quality.

## Immediate interpretation

### A -> B

Adding the explicit pair coordinate strongly changes the state:

- energy improves by about `30.76 mHa`;
- local-energy variance drops from `1.68` to `0.066`;
- contact error drops from about `63%` to about `7%`.

This supports the earlier expectation that a pair-coordinate layer is not just decorative; it fixes a large part of the residual left by an independent shell probe.

### B -> C_R

With the current very crude fixed `J_mode` probes:

- energy improves slightly: about `0.80 mHa` from B to C1;
- variance improves modestly;
- contact becomes worse in this `n=20` optimized-by-energy run.

This differs from the earlier `n=10` smoke run, where C improved contact strongly. That disagreement is important: the sign of the C/contact effect is not yet stable under quadrature/order/model changes.

## What this says about the two-branch speculation

The run still supports the broad idea of different error branches:

- `J2` clearly acts on the energy/variance branch and substantially on contact;
- the current `J_mode` implementation is not yet a stable contact-branch correction.

So the speculative statement should remain weak:

> The model appears to separate an energy/variance-sensitive pair-correlation branch from more local contact-sensitive corrections, but the present low-rank mode probes are not yet optimized or stable enough to identify a robust second branch.

## Why this is not yet decisive

1. A is still a small grid-selected shell, not the saturated `J=0` radial sector.
2. C_R optimizes only one global `mode_strength`; it does not optimize the actual low-rank directions `v_{p alpha}`, amplitudes `lambda_p`, or ranges `gamma_p`.
3. Energy was the primary grid objective; contact was only reported. A contact-targeted or multi-objective fit may find different C modes.
4. Quadrature convergence must still be checked at higher `n` and larger `rmax`.
5. The contact benchmark still needs source-level citation.

## Correct next step

The next correction is to stop using hand-picked `J_mode` probes and implement a real low-rank optimizer:

\[
h_p(r)=\sum_\alpha v_{p\alpha}e^{-\eta_\alpha r},
\qquad
J_{mode}=\sum_{p=1}^R\lambda_p h_p(r_1)h_p(r_2)r_{12}^2e^{-\gamma_pr_{12}}.
\]

Then run two objective modes:

1. energy-only optimization;
2. multi-objective optimization including contact and variance.

If the same low-rank directions are stable across both, then the branch interpretation becomes much stronger.
