"""Deterministic He A/B/C integration in Hylleraas coordinates.

For the current spherically symmetric He probe functions, all terms depend on
`r1`, `r2`, and `r12`.  This script computes expectation values by direct
Gauss-Legendre quadrature over the triangle |r1-r2| <= r12 <= r1+r2:

    ∫ d^3r1 d^3r2 F = 8π² ∫ r1 r2 r12 F dr1 dr2 dr12.

This avoids VMC noise and is the recommended fast smoke test before any heavier
Monte Carlo or Li/Be work.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
import numpy as np

from he_model import make_model


E_HE_NR = -2.90372437703412
D_HE_REF = 0.106345371


def config_from_radii(r1: float, r2: float, r12: float) -> np.ndarray:
    # Put electron 1 on z axis and electron 2 in xz plane with matching r12.
    if r1 <= 0:
        return np.array([[0.0, 0.0, 0.0], [0.0, 0.0, r2]])
    cos_theta = (r1 * r1 + r2 * r2 - r12 * r12) / max(2.0 * r1 * r2, 1e-300)
    cos_theta = max(-1.0, min(1.0, cos_theta))
    sin_theta = math.sqrt(max(0.0, 1.0 - cos_theta * cos_theta))
    return np.array([[0.0, 0.0, r1], [r2 * sin_theta, 0.0, r2 * cos_theta]])


def psi2_and_eloc(wf, r1: float, r2: float, r12: float) -> tuple[float, float]:
    R = config_from_radii(r1, r2, r12)
    logabs = wf.log_grad_laplog_lapoverpsi(R)[0]
    return math.exp(2.0 * logabs), wf.local_energy(R)


def integrate_model(wf, n: int = 28, rmax: float = 8.0, contact_n: int = 160) -> dict:
    x, w = np.polynomial.legendre.leggauss(n)
    rs = 0.5 * rmax * (x + 1.0)
    ws = 0.5 * rmax * w
    xt, wt = np.polynomial.legendre.leggauss(n)

    norm = 0.0
    hnum = 0.0
    r1num = 0.0
    r12num = 0.0
    el2num = 0.0

    for r1, w1 in zip(rs, ws):
        for r2, w2 in zip(rs, ws):
            lo = abs(r1 - r2)
            hi = r1 + r2
            if hi <= lo:
                continue
            mid = 0.5 * (hi + lo)
            half = 0.5 * (hi - lo)
            for t, tw in zip(xt, wt):
                r12 = mid + half * t
                jac = 8.0 * math.pi * math.pi * r1 * r2 * r12 * w1 * w2 * half * tw
                p2, el = psi2_and_eloc(wf, float(r1), float(r2), float(r12))
                weight = jac * p2
                norm += weight
                hnum += weight * el
                el2num += weight * el * el
                r1num += weight * 0.5 * (r1 + r2)
                r12num += weight * r12

    energy = hnum / norm
    var = el2num / norm - energy * energy

    # Contact density: <δ³(r1-r2)> = 4π ∫ r² |ψ(r,r,0)|² dr / norm.
    xc, wc = np.polynomial.legendre.leggauss(contact_n)
    rc = 0.5 * rmax * (xc + 1.0)
    wc = 0.5 * rmax * wc
    cnum = 0.0
    for r, rw in zip(rc, wc):
        R = np.array([[0.0, 0.0, float(r)], [0.0, 0.0, float(r)]])
        logabs = wf.log_grad_laplog_lapoverpsi(R)[0]
        cnum += 4.0 * math.pi * r * r * math.exp(2.0 * logabs) * rw

    return {
        "energy": energy,
        "variance": var,
        "norm": norm,
        "mean_r1": r1num / norm,
        "mean_r12": r12num / norm,
        "contact": cnum / norm,
    }


def energy_equivalent_l(error_ha: float, partial_wave_csv: Path) -> str:
    if not partial_wave_csv.exists():
        return "NA"
    rows = []
    with partial_wave_csv.open("r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            key = "J" if "J" in row else "J=Lmax"
            rows.append((int(row[key]), float(row["abs_energy_error_Ha"])))
    better = [L for L, err in rows if err <= error_ha]
    return str(min(better)) if better else f">{max(L for L, _ in rows)}"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=26, help="Gauss points per radial/triangle dimension")
    p.add_argument("--rmax", type=float, default=8.0)
    p.add_argument("--shell", choices=["cusp", "one_scale", "multiscale"], default="cusp")
    p.add_argument("--max-rank", type=int, default=3)
    p.add_argument("--out", type=Path, default=Path("he_abc_quadrature_results.csv"))
    args = p.parse_args(argv)

    here = Path(__file__).resolve().parent
    partial_wave_csv = here.parent / "partial_wave_boundary_table.csv"
    rows = []

    print(f"Deterministic He quadrature: n={args.n}, rmax={args.rmax}, shell={args.shell}")

    wf_a = make_model("A", shell_kind=args.shell)
    res_a = integrate_model(wf_a, n=args.n, rmax=args.rmax)
    rows.append(("A", 0, "", res_a))
    print(f"A: E={res_a['energy']:.10f}, Var={res_a['variance']:.4g}, D={res_a['contact']:.6g}")

    b_grid = [0.15, 0.25, 0.35, 0.50, 0.75, 1.00, 1.40]
    best_b, best_res = None, None
    for b in b_grid:
        res = integrate_model(make_model("B", b=b, shell_kind=args.shell), n=args.n, rmax=args.rmax)
        if best_res is None or res["energy"] < best_res["energy"]:
            best_b, best_res = b, res
    rows.append(("B", 0, f"b={best_b}", best_res))
    print(f"B: b={best_b}, E={best_res['energy']:.10f}, Var={best_res['variance']:.4g}, D={best_res['contact']:.6g}")

    strengths = [-0.16, -0.12, -0.08, -0.04, 0.0, 0.04, 0.08, 0.12]
    for rank in range(1, args.max_rank + 1):
        best_s, best = None, None
        for s in strengths:
            res = integrate_model(make_model("C", rank=rank, b=best_b, mode_strength=s, shell_kind=args.shell), n=args.n, rmax=args.rmax)
            if best is None or res["energy"] < best["energy"]:
                best_s, best = s, res
        rows.append(("C", rank, f"b={best_b};mode_strength={best_s}", best))
        print(f"C{rank}: s={best_s}, E={best['energy']:.10f}, Var={best['variance']:.4g}, D={best['contact']:.6g}")

    out = args.out if args.out.is_absolute() else here / args.out
    with out.open("w", newline="", encoding="utf-8") as f:
        fields = ["model", "rank", "params", "energy_Ha", "error_vs_NR_Ha", "energy_equiv_L", "variance", "contact", "contact_rel_error", "mean_r1", "mean_r12", "norm", "n", "rmax", "status"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for model, rank, params, res in rows:
            err = abs(res["energy"] - E_HE_NR)
            writer.writerow({
                "model": model,
                "rank": rank,
                "params": params,
                "energy_Ha": res["energy"],
                "error_vs_NR_Ha": err,
                "energy_equiv_L": energy_equivalent_l(err, partial_wave_csv),
                "variance": res["variance"],
                "contact": res["contact"],
                "contact_rel_error": abs(res["contact"] - D_HE_REF) / D_HE_REF,
                "mean_r1": res["mean_r1"],
                "mean_r12": res["mean_r12"],
                "norm": res["norm"],
                "n": args.n,
                "rmax": args.rmax,
                "status": "exploratory_deterministic_not_publication",
            })
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
