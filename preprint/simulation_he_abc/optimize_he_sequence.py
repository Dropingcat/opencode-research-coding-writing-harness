"""Sequential lightweight optimization for the He probe test.

Runs the requested sequence:
  4) optimize A shell
  5) optimize B pair range on fixed A
  6) optimize C_R low-rank mode strength on fixed A/B
  7) write comparison table against partial-wave energy/contact depths

This is deliberately a cheap grid optimizer, not a final variational optimizer.
Use small n first (`--quick`) so local hardware finishes in minutes.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Sequence

from he_model import HeliumWavefunction, PairJastrow, SymmetricShell, default_mode_terms
from run_he_abc_quadrature import integrate_model


E_HE_NR = -2.90372437703412
D_HE_REF = 0.106345371


def product_shell(zetas: Sequence[float], weights: Sequence[float]) -> SymmetricShell:
    terms = []
    for wi, zi in zip(weights, zetas):
        for wj, zj in zip(weights, zetas):
            terms.append((float(wi * wj), float(zi), float(zj)))
    return SymmetricShell(tuple(terms))


def cusp_family_shell(d: float, w: float) -> SymmetricShell:
    """Three-exponential product orbital with exact nuclear cusp.

    zetas=(2-d,2,2+d), weights=(w,1-2w,w).  The weighted mean exponent is 2.
    """
    return product_shell((2.0 - d, 2.0, 2.0 + d), (w, 1.0 - 2.0 * w, w))


def evaluate(wf: HeliumWavefunction, n: int, rmax: float) -> dict:
    res = integrate_model(wf, n=n, rmax=rmax)
    res["error_vs_NR_Ha"] = abs(res["energy"] - E_HE_NR)
    res["contact_rel_error"] = abs(res["contact"] - D_HE_REF) / D_HE_REF
    return res


def optimize_A(n: int, rmax: float, quick: bool) -> tuple[SymmetricShell, str, dict]:
    # Include the classic one-scale baseline and a small cusp-constrained family.
    candidates: list[tuple[str, SymmetricShell]] = [("one_scale_zeta_27_16", SymmetricShell.one_scale())]
    ds = [0.35, 0.65, 0.95] if quick else [0.25, 0.45, 0.65, 0.85, 1.05, 1.25]
    ws = [0.15, 0.25, 0.35] if quick else [0.10, 0.18, 0.25, 0.32, 0.40]
    for d in ds:
        for w in ws:
            if 0.0 < w < 0.5 and d < 1.95:
                candidates.append((f"cusp3_d={d:g};w={w:g}", cusp_family_shell(d, w)))

    best = None
    for label, shell in candidates:
        res = evaluate(HeliumWavefunction(shell=shell), n=n, rmax=rmax)
        print(f"A scan {label}: E={res['energy']:.9f} contact_err={100*res['contact_rel_error']:.2f}%")
        if best is None or res["energy"] < best[2]["energy"]:
            best = (label, shell, res)
    assert best is not None
    return best[1], best[0], best[2]


def optimize_B(shell: SymmetricShell, n: int, rmax: float, quick: bool) -> tuple[float, dict]:
    b_grid = [0.25, 0.35, 0.50, 0.75, 1.00] if quick else [0.12, 0.18, 0.25, 0.35, 0.50, 0.75, 1.00, 1.40, 2.0]
    best = None
    for b in b_grid:
        wf = HeliumWavefunction(shell=shell, pair=PairJastrow(b=b, enabled=True))
        res = evaluate(wf, n=n, rmax=rmax)
        print(f"B scan b={b:g}: E={res['energy']:.9f} Var={res['variance']:.4g} contact_err={100*res['contact_rel_error']:.2f}%")
        if best is None or res["energy"] < best[1]["energy"]:
            best = (b, res)
    assert best is not None
    return float(best[0]), best[1]


def optimize_C(shell: SymmetricShell, b: float, rank: int, n: int, rmax: float, quick: bool) -> tuple[float, dict]:
    strengths = [-0.20, -0.12, -0.06, 0.0, 0.06, 0.12] if quick else [-0.30, -0.22, -0.16, -0.10, -0.05, 0.0, 0.05, 0.10, 0.16, 0.22]
    best = None
    for s in strengths:
        wf = HeliumWavefunction(shell=shell, pair=PairJastrow(b=b, enabled=True), modes=default_mode_terms(rank, strength=s))
        res = evaluate(wf, n=n, rmax=rmax)
        # Primary optimization remains energy; contact is reported, not used to select.
        print(f"C{rank} scan s={s:g}: E={res['energy']:.9f} Var={res['variance']:.4g} contact_err={100*res['contact_rel_error']:.3f}%")
        if best is None or res["energy"] < best[1]["energy"]:
            best = (s, res)
    assert best is not None
    return float(best[0]), best[1]


def load_partial_wave(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def equivalent_l_by_energy(err: float, rows: list[dict]) -> str:
    key = "J" if "J" in rows[0] else "J=Lmax"
    better = [int(r[key]) for r in rows if float(r["abs_energy_error_Ha"]) <= err]
    return str(min(better)) if better else f">{max(int(r[key]) for r in rows)}"


def equivalent_l_by_contact(contact_rel_err: float, rows: list[dict]) -> str:
    key = "J" if "J" in rows[0] else "J=Lmax"
    better = [int(r[key]) for r in rows if float(r["contact_relative_error"]) <= contact_rel_err]
    return str(min(better)) if better else f">{max(int(r[key]) for r in rows)}"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--quick", action="store_true")
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--rmax", type=float, default=8.0)
    p.add_argument("--max-rank", type=int, default=2)
    p.add_argument("--out", type=Path, default=Path("he_optimized_sequence.csv"))
    args = p.parse_args(argv)
    if args.quick:
        args.max_rank = min(args.max_rank, 2)

    here = Path(__file__).resolve().parent
    pw_rows = load_partial_wave(here.parent / "partial_wave_boundary_table.csv")

    print(f"Sequential He optimization: n={args.n} rmax={args.rmax} quick={args.quick}")
    shell, a_label, a_res = optimize_A(args.n, args.rmax, args.quick)
    print(f"BEST A: {a_label} E={a_res['energy']:.10f}")
    b, b_res = optimize_B(shell, args.n, args.rmax, args.quick)
    print(f"BEST B: b={b} E={b_res['energy']:.10f}")

    result_rows = [("A", 0, a_label, a_res), ("B", 0, f"A={a_label};b={b:g}", b_res)]
    for rank in range(1, args.max_rank + 1):
        s, c_res = optimize_C(shell, b, rank, args.n, args.rmax, args.quick)
        print(f"BEST C{rank}: s={s} E={c_res['energy']:.10f}")
        result_rows.append(("C", rank, f"A={a_label};b={b:g};mode_strength={s:g}", c_res))

    out = args.out if args.out.is_absolute() else here / args.out
    with out.open("w", newline="", encoding="utf-8") as f:
        fields = ["model", "rank", "params", "energy_Ha", "error_vs_NR_Ha", "energy_equiv_L", "variance", "contact", "contact_rel_error", "contact_equiv_L", "mean_r1", "mean_r12", "n", "rmax", "status"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for model, rank, params, res in result_rows:
            w.writerow({
                "model": model,
                "rank": rank,
                "params": params,
                "energy_Ha": res["energy"],
                "error_vs_NR_Ha": res["error_vs_NR_Ha"],
                "energy_equiv_L": equivalent_l_by_energy(res["error_vs_NR_Ha"], pw_rows),
                "variance": res["variance"],
                "contact": res["contact"],
                "contact_rel_error": res["contact_rel_error"],
                "contact_equiv_L": equivalent_l_by_contact(res["contact_rel_error"], pw_rows),
                "mean_r1": res["mean_r1"],
                "mean_r12": res["mean_r12"],
                "n": args.n,
                "rmax": args.rmax,
                "status": "grid_optimized_exploratory_not_publication",
            })
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
