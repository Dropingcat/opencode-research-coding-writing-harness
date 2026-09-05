# He A/B/C first exploratory simulation report

Date: 2026-08-30

## What was implemented

Created a lightweight helium probe-model simulator with two backends:

1. `run_he_abc.py` — VMC sampler. It has analytic derivatives, no local-energy
   clipping, blocking/across-chain SEM, and a quick mode.
2. `run_he_abc_quadrature.py` — deterministic Hylleraas-coordinate quadrature
   for the current spherically symmetric He ansatz. This is the recommended fast
   smoke test because it avoids VMC noise.

Derivative check passed for the C model:

```text
model=C rank=2 max_grad_rel_err=7.575e-07 max_laplog_rel_err=3.103e-07
```

## Model ladder

`A`: cusp-constrained small multiscale product shell.

`B`: `A * exp(J2)` with opposite-spin Padé pair coordinate

\[
u(r_{12})=\frac{r_{12}/2}{1+b r_{12}}.
\]

`C_R`: `B * exp(J_mode)` with fixed exploratory low-rank probe modes and
cusp-neutral kernel

\[
g(r_{12})=r_{12}^2e^{-\gamma r_{12}}.
\]

## Fast deterministic result

Command:

```powershell
python run_he_abc_quadrature.py --n 10 --max-rank 2 --out he_abc_quadrature_n10.csv
```

Result file: `he_abc_quadrature_n10.csv`.

| Model | Rank | Energy Ha | Error vs NR Ha | Var(E_L) | Contact | Contact rel. error |
|---|---:|---:|---:|---:|---:|---:|
| A | 0 | -2.7703575880 | 0.1333667890 | 3.12684 | 0.247900 | 133.11% |
| B | 0 | -2.8940593046 | 0.0096650724 | 0.02521 | 0.104933 | 1.33% |
| C | 1 | -2.8942251926 | 0.0094991844 | 0.02181 | 0.106184 | 0.152% |
| C | 2 | -2.8942426560 | 0.0094817210 | 0.02183 | 0.106302 | 0.041% |

Reference values used by the script:

\[
E_{NR}^{He}=-2.90372437703412\ \mathrm{Ha},
\qquad
D_{ee}^{ref}=0.106345371.
\]

## Immediate interpretation

This first run is not publication-grade, but it is useful:

1. Adding explicit `r12` (`A -> B`) strongly reduces energy error and local-energy
   variance.
2. `B` also moves the contact density from very poor to roughly percent-level.
3. The fixed low-rank `J_mode` probes barely improve energy in this crude scan,
   but they improve contact density substantially in this particular ansatz.
4. At `n=10`, energy remains only roughly `L=1` equivalent, so this is not yet a
   proof of partial-wave compression.
5. The encouraging signal is observable-specific: contact density is corrected
   much more than energy by the current mode probes.

## Why this does not yet prove the model

- The A shell is a small hand-picked cusp-constrained shell, not the saturated
  `J=0` radial benchmark.
- `J_mode` probes are fixed exploratory functions, not optimized modes.
- The scan optimizes only one global mode-strength parameter.
- Quadrature order `n=10` is a smoke-test setting; convergence in `n` and `rmax`
  must be checked.
- `D_ee^{ref}` still needs a primary table-level citation.
- `N_ident` is not yet computed by SVD/Fisher.

## Next technical step

The next meaningful improvement is not more atoms. It is a better He-only test:

1. Replace the hand-picked A shell by an optimized/saturated radial shell.
2. Optimize `b`, `lambda_p`, `gamma_p`, and `v_{p alpha}` with deterministic
   quadrature at modest `n`.
3. Repeat `n=8,10,12,14` and `rmax=8,10,12` convergence checks.
4. Compare energy-equivalent and contact-equivalent partial-wave depth separately.
