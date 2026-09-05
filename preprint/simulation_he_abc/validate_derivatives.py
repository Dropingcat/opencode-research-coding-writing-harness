"""Finite-difference checks for He wavefunction derivatives."""

from __future__ import annotations

import argparse
import numpy as np

from he_model import make_model


def check(wf, n_tests=20, delta=1e-4, seed=123):
    rng = np.random.default_rng(seed)
    max_grad_err = 0.0
    max_laplog_err = 0.0
    for _ in range(n_tests):
        R = rng.normal(0.0, 0.8, size=(2, 3))
        log0, grad, laplog, _ = wf.log_grad_laplog_lapoverpsi(R)
        fd_grad = np.zeros_like(R)
        fd_laplog = 0.0
        for i in range(2):
            for j in range(3):
                Rp = R.copy(); Rm = R.copy()
                Rp[i, j] += delta
                Rm[i, j] -= delta
                lp = wf.log_grad_laplog_lapoverpsi(Rp)[0]
                lm = wf.log_grad_laplog_lapoverpsi(Rm)[0]
                fd_grad[i, j] = (lp - lm) / (2 * delta)
                fd_laplog += (lp - 2 * log0 + lm) / (delta * delta)
        grad_err = np.linalg.norm(fd_grad - grad) / (np.linalg.norm(fd_grad) + 1e-12)
        lap_err = abs(fd_laplog - laplog) / (abs(fd_laplog) + 1e-12)
        max_grad_err = max(max_grad_err, float(grad_err))
        max_laplog_err = max(max_laplog_err, float(lap_err))
    return max_grad_err, max_laplog_err


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=["A", "B", "C"], default="C")
    p.add_argument("--rank", type=int, default=2)
    p.add_argument("--tests", type=int, default=20)
    args = p.parse_args()
    wf = make_model(args.model, rank=args.rank)
    ge, le = check(wf, n_tests=args.tests)
    print(f"model={args.model} rank={args.rank} max_grad_rel_err={ge:.3e} max_laplog_rel_err={le:.3e}")
    if ge > 5e-5 or le > 5e-3:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
