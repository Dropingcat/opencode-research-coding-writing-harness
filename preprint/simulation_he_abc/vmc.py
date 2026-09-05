"""Small VMC driver for the He A/B/C probe simulation."""

from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np


@dataclass
class VMCResult:
    energy: float
    sem_block: float
    variance: float
    acceptance: float
    n_samples: int
    tau_hint: float
    contact_eps: dict[str, float]
    mean_r1: float
    mean_r12: float


def initial_config(rng: np.random.Generator, scale: float = 0.8) -> np.ndarray:
    return rng.normal(0.0, scale, size=(2, 3))


def blocking_sem(values: np.ndarray, n_blocks: int = 20) -> tuple[float, float]:
    values = np.asarray(values, dtype=float)
    n = len(values)
    if n < 4:
        return float(np.mean(values)), float("nan")
    n_blocks = max(2, min(n_blocks, n // 20 if n >= 40 else 2))
    block_size = n // n_blocks
    trimmed = values[: block_size * n_blocks]
    blocks = trimmed.reshape(n_blocks, block_size).mean(axis=1)
    return float(blocks.mean()), float(blocks.std(ddof=1) / math.sqrt(n_blocks))


def autocorr_tau_hint(values: np.ndarray, max_lag: int = 200) -> float:
    """Cheap integrated autocorrelation hint; used as a warning, not rigorous."""
    x = np.asarray(values, dtype=float)
    if len(x) < 100:
        return float("nan")
    x = x - x.mean()
    var = float(np.dot(x, x) / len(x))
    if var <= 0:
        return 0.5
    max_lag = min(max_lag, len(x) // 5)
    tau = 0.5
    for lag in range(1, max_lag + 1):
        c = float(np.dot(x[:-lag], x[lag:]) / (len(x) - lag) / var)
        if c <= 0:
            break
        tau += c
    return tau


def run_chain(
    wf,
    seed: int,
    n_equil: int = 2_000,
    n_samples: int = 10_000,
    step_size: float = 0.65,
    thin: int = 2,
    contact_eps=(0.06, 0.08, 0.10, 0.14),
) -> VMCResult:
    rng = np.random.default_rng(seed)
    R = initial_config(rng)
    logp = 2.0 * wf.log_grad_laplog_lapoverpsi(R)[0]
    accepted = 0
    proposed = 0

    def mh_step(R, logp):
        nonlocal accepted, proposed
        proposal = R + rng.normal(0.0, step_size, size=R.shape)
        new_log = 2.0 * wf.log_grad_laplog_lapoverpsi(proposal)[0]
        proposed += 1
        if np.isfinite(new_log) and math.log(rng.random()) < (new_log - logp):
            accepted += 1
            return proposal, new_log
        return R, logp

    for _ in range(n_equil):
        R, logp = mh_step(R, logp)

    energies = []
    r1_values = []
    r12_values = []
    contact_counts = {eps: 0 for eps in contact_eps}

    for _ in range(n_samples):
        for _ in range(thin):
            R, logp = mh_step(R, logp)
        e = wf.local_energy(R)
        # No clipping. Non-finite values are retained as a hard failure.
        if not np.isfinite(e):
            energies.append(np.nan)
        else:
            energies.append(e)
        r1 = float(np.linalg.norm(R[0]))
        r2 = float(np.linalg.norm(R[1]))
        r12 = float(np.linalg.norm(R[0] - R[1]))
        r1_values.append(0.5 * (r1 + r2))
        r12_values.append(r12)
        for eps in contact_eps:
            if r12 < eps:
                contact_counts[eps] += 1

    energies = np.asarray(energies, dtype=float)
    finite = np.isfinite(energies)
    if not np.all(finite):
        raise FloatingPointError(f"non-finite local energies: {np.size(finite)-np.count_nonzero(finite)}")

    mean_e, sem = blocking_sem(energies)
    contact = {}
    for eps in contact_eps:
        vol = 4.0 * math.pi * eps**3 / 3.0
        contact[str(eps)] = (contact_counts[eps] / n_samples) / vol

    return VMCResult(
        energy=mean_e,
        sem_block=sem,
        variance=float(np.var(energies, ddof=1)),
        acceptance=accepted / max(proposed, 1),
        n_samples=n_samples,
        tau_hint=autocorr_tau_hint(energies),
        contact_eps=contact,
        mean_r1=float(np.mean(r1_values)),
        mean_r12=float(np.mean(r12_values)),
    )


def run_many(wf, seeds, **kwargs) -> dict:
    chain_results = [run_chain(wf, seed=s, **kwargs) for s in seeds]
    energies = np.array([r.energy for r in chain_results])
    mean = float(np.mean(energies))
    sem_chains = float(np.std(energies, ddof=1) / math.sqrt(len(energies))) if len(energies) > 1 else chain_results[0].sem_block
    # Conservative: use the larger of across-chain SEM and mean block SEM.
    sem_block_mean = float(np.mean([r.sem_block for r in chain_results]))
    sem = max(sem_chains, sem_block_mean)
    contact_keys = chain_results[0].contact_eps.keys()
    contact = {k: float(np.mean([r.contact_eps[k] for r in chain_results])) for k in contact_keys}
    return {
        "energy": mean,
        "sem": sem,
        "variance": float(np.mean([r.variance for r in chain_results])),
        "acceptance": float(np.mean([r.acceptance for r in chain_results])),
        "n_chains": len(chain_results),
        "n_samples_per_chain": chain_results[0].n_samples,
        "tau_hint": float(np.mean([r.tau_hint for r in chain_results])),
        "contact_eps": contact,
        "mean_r1": float(np.mean([r.mean_r1 for r in chain_results])),
        "mean_r12": float(np.mean([r.mean_r12 for r in chain_results])),
    }
