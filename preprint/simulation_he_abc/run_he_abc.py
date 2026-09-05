"""Run a fast exploratory He A/B/C simulation.

Examples
--------
Quick smoke run:
    python run_he_abc.py --quick

Longer exploratory run:
    python run_he_abc.py --samples 50000 --chains 6 --thin 3
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

import numpy as np

from he_model import make_model
from vmc import run_many


E_HE_NR = -2.90372437703412


def energy_equivalent_l(error_ha: float, partial_wave_csv: Path) -> str:
    if not partial_wave_csv.exists():
        return "NA"
    rows = []
    with partial_wave_csv.open("r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            l_key = "J" if "J" in row else "J=Lmax"
            rows.append((int(row[l_key]), float(row["abs_energy_error_Ha"])))
    better = [L for L, err in rows if err <= error_ha]
    if not better:
        return f">{max(L for L, _ in rows)} worse-than-table"
    return str(min(better))


def scan_b(args, b_values) -> tuple[float, dict]:
    """Cheap scan for B's pair range. Uses short chains to avoid noisy overfit."""
    best_b = None
    best = None
    seeds = [1001 + i for i in range(max(2, min(args.chains, 3)))]
    for b in b_values:
        wf = make_model("B", b=b, shell_kind=args.shell)
        res = run_many(
            wf,
            seeds=seeds,
            n_equil=max(500, args.equil // 2),
            n_samples=max(1500, args.samples // 3),
            step_size=args.step,
            thin=args.thin,
        )
        if best is None or res["energy"] < best["energy"]:
            best_b = b
            best = res
    return float(best_b), best


def scan_strength(args, rank: int, b: float, strengths) -> tuple[float, dict]:
    best_s = None
    best = None
    seeds = [2000 + 17 * rank + i for i in range(max(2, min(args.chains, 3)))]
    for s in strengths:
        wf = make_model("C", rank=rank, b=b, mode_strength=s, shell_kind=args.shell)
        res = run_many(
            wf,
            seeds=seeds,
            n_equil=max(500, args.equil // 2),
            n_samples=max(1500, args.samples // 3),
            step_size=args.step,
            thin=args.thin,
        )
        if best is None or res["energy"] < best["energy"]:
            best_s = s
            best = res
    return float(best_s), best


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--quick", action="store_true", help="small run intended to finish quickly")
    p.add_argument("--samples", type=int, default=12000)
    p.add_argument("--equil", type=int, default=2500)
    p.add_argument("--chains", type=int, default=4)
    p.add_argument("--thin", type=int, default=2)
    p.add_argument("--step", type=float, default=0.65)
    p.add_argument("--max-rank", type=int, default=3)
    p.add_argument("--shell", choices=["cusp", "one_scale", "multiscale"], default="cusp")
    p.add_argument("--out", type=Path, default=Path("he_abc_results.csv"))
    args = p.parse_args(argv)
    if args.quick:
        args.samples = 900
        args.equil = 250
        args.chains = 2
        args.thin = 1
        args.max_rank = min(args.max_rank, 2)

    here = Path(__file__).resolve().parent
    partial_wave_csv = here.parent / "partial_wave_boundary_table.csv"
    seeds = [42 + 101 * i for i in range(args.chains)]
    rows = []

    print("Running He A/B/C exploratory VMC")
    print(f"samples={args.samples} chains={args.chains} equil={args.equil} thin={args.thin} shell={args.shell}")

    # A: multiscale shell only.
    wf_a = make_model("A", shell_kind=args.shell)
    res_a = run_many(wf_a, seeds=seeds, n_equil=args.equil, n_samples=args.samples, step_size=args.step, thin=args.thin)
    rows.append(("A", 0, "", res_a))
    print(f"A: E={res_a['energy']:.8f} ± {res_a['sem']:.5f}, acc={res_a['acceptance']:.2f}")

    # B: scan a few b values, then evaluate with full settings.
    b_grid = [0.25, 0.55, 1.00] if args.quick else [0.15, 0.25, 0.35, 0.50, 0.75, 1.10]
    best_b, _ = scan_b(args, b_grid)
    wf_b = make_model("B", b=best_b, shell_kind=args.shell)
    res_b = run_many(wf_b, seeds=seeds, n_equil=args.equil, n_samples=args.samples, step_size=args.step, thin=args.thin)
    rows.append(("B", 0, f"b={best_b}", res_b))
    print(f"B: b={best_b:.3f}, E={res_b['energy']:.8f} ± {res_b['sem']:.5f}, acc={res_b['acceptance']:.2f}")

    # C_R: scan one shared mode strength for each rank. This is deliberately
    # low-dimensional; full optimization belongs to the next stage.
    strengths = [-0.08, 0.00, 0.06] if args.quick else [-0.12, -0.08, -0.04, 0.00, 0.04, 0.08]
    for rank in range(1, args.max_rank + 1):
        best_s, _ = scan_strength(args, rank, best_b, strengths)
        wf_c = make_model("C", rank=rank, b=best_b, mode_strength=best_s, shell_kind=args.shell)
        res_c = run_many(wf_c, seeds=seeds, n_equil=args.equil, n_samples=args.samples, step_size=args.step, thin=args.thin)
        rows.append(("C", rank, f"b={best_b};mode_strength={best_s}", res_c))
        print(f"C{rank}: s={best_s:.3f}, E={res_c['energy']:.8f} ± {res_c['sem']:.5f}, acc={res_c['acceptance']:.2f}")

    out = args.out
    if not out.is_absolute():
        out = here / out
    with out.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "model",
            "rank",
            "params",
            "energy_Ha",
            "sem_Ha",
            "error_vs_NR_Ha",
            "energy_equiv_L",
            "variance",
            "acceptance",
            "tau_hint",
            "mean_r1",
            "mean_r12",
            "contact_eps_0.06",
            "contact_eps_0.08",
            "contact_eps_0.1",
            "contact_eps_0.14",
            "n_chains",
            "n_samples_per_chain",
            "status",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for model, rank, params, res in rows:
            err = abs(res["energy"] - E_HE_NR)
            writer.writerow(
                {
                    "model": model,
                    "rank": rank,
                    "params": params,
                    "energy_Ha": res["energy"],
                    "sem_Ha": res["sem"],
                    "error_vs_NR_Ha": err,
                    "energy_equiv_L": energy_equivalent_l(err, partial_wave_csv),
                    "variance": res["variance"],
                    "acceptance": res["acceptance"],
                    "tau_hint": res["tau_hint"],
                    "mean_r1": res["mean_r1"],
                    "mean_r12": res["mean_r12"],
                    "contact_eps_0.06": res["contact_eps"].get("0.06", ""),
                    "contact_eps_0.08": res["contact_eps"].get("0.08", ""),
                    "contact_eps_0.1": res["contact_eps"].get("0.1", ""),
                    "contact_eps_0.14": res["contact_eps"].get("0.14", ""),
                    "n_chains": res["n_chains"],
                    "n_samples_per_chain": res["n_samples_per_chain"],
                    "status": "exploratory_not_publication",
                }
            )
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
