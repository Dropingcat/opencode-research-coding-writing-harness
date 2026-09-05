"""Lightweight He A/B/C probe-model wavefunctions for VMC.

This is an exploratory simulator, not a publication-grade optimizer.  The goal is
to test whether explicit r12 and low-rank mode correlations can reduce the He
residual relative to a radial shell baseline without requiring long runtimes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence
import math
import numpy as np


EPS = 1.0e-12


def _norm(v: np.ndarray) -> float:
    return float(np.linalg.norm(v))


def _unit(v: np.ndarray) -> tuple[float, np.ndarray]:
    r = _norm(v)
    if r < EPS:
        return r, np.zeros(3)
    return r, v / r


@dataclass(frozen=True)
class ExpMode:
    """Single radial exponential mode exp(-zeta r)."""

    zeta: float

    weight: float = 1.0

    def value_grad_lap(self, rvec: np.ndarray) -> tuple[float, np.ndarray, float]:
        r, u = _unit(rvec)
        val = self.weight * math.exp(-self.zeta * r)
        grad = -self.zeta * val * u
        # For exp(-zeta r), ∇²f = (zeta² - 2 zeta/r) f away from r=0.
        lap = (self.zeta * self.zeta - 2.0 * self.zeta / max(r, EPS)) * val
        return val, grad, lap


@dataclass(frozen=True)
class SymmetricShell:
    """Positive He singlet shell: sum c_ab [a(r1)b(r2)+b(r1)a(r2)].

    Terms are (coefficient, zeta_a, zeta_b).  When zeta_a == zeta_b the term is
    included only once.  For stable exploratory sampling keep coefficients mostly
    positive; nodal shell tests belong in a separate, signed implementation.
    """

    terms: Sequence[tuple[float, float, float]]

    @staticmethod
    def one_scale(zeta: float = 27.0 / 16.0) -> "SymmetricShell":
        return SymmetricShell(((1.0, zeta, zeta),))

    @staticmethod
    def multiscale_default() -> "SymmetricShell":
        # Compact, moderate, diffuse scales.  Positive exploratory radial
        # flexibility.  It is intentionally small so the run finishes quickly.
        return SymmetricShell(
            (
                (0.70, 1.70, 1.70),
                (0.18, 2.40, 1.25),
                (0.18, 1.25, 2.40),
                (0.05, 2.80, 2.80),
                (0.05, 1.05, 1.05),
            )
        )

    @staticmethod
    def cusp_product_default() -> "SymmetricShell":
        """Small product shell with exact electron-nucleus cusp at Z=2.

        The orbital phi(r)=sum_i w_i exp(-z_i r) is constrained by
        sum_i w_i z_i / sum_i w_i = 2, so phi'(0)/phi(0)=-2.  This avoids the
        large nuclear local-energy singularity that makes very short VMC runs
        noisy for the variational one-scale zeta=27/16 baseline.
        """
        zetas = (1.35, 2.00, 2.65)
        weights = (0.25, 0.50, 0.25)  # weighted mean exponent = 2.0
        terms = []
        for wi, zi in zip(weights, zetas):
            for wj, zj in zip(weights, zetas):
                terms.append((wi * wj, zi, zj))
        return SymmetricShell(tuple(terms))

    def value_grad_lap(self, r1: np.ndarray, r2: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, float, float]:
        val = 0.0
        g1 = np.zeros(3)
        g2 = np.zeros(3)
        lap1 = 0.0
        lap2 = 0.0

        for c, za, zb in self.terms:
            ma = ExpMode(za)
            mb = ExpMode(zb)
            va1, ga1, la1 = ma.value_grad_lap(r1)
            vb1, gb1, lb1 = mb.value_grad_lap(r1)
            va2, ga2, la2 = ma.value_grad_lap(r2)
            vb2, gb2, lb2 = mb.value_grad_lap(r2)

            # a(r1)b(r2)
            val += c * va1 * vb2
            g1 += c * ga1 * vb2
            g2 += c * va1 * gb2
            lap1 += c * la1 * vb2
            lap2 += c * va1 * lb2

            # Symmetric partner unless identical exponent pair.
            if abs(za - zb) > 1.0e-14:
                val += c * vb1 * va2
                g1 += c * gb1 * va2
                g2 += c * vb1 * ga2
                lap1 += c * lb1 * va2
                lap2 += c * vb1 * la2

        return val, g1, g2, lap1, lap2


@dataclass(frozen=True)
class PairJastrow:
    """He opposite-spin Padé Jastrow u(r)=a r/(1+b r), a=1/2."""

    b: float = 0.0
    enabled: bool = False
    a: float = 0.5

    def value_grad_lap(self, r1: np.ndarray, r2: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, float, float]:
        if not self.enabled:
            return 0.0, np.zeros(3), np.zeros(3), 0.0, 0.0

        d = r1 - r2
        s, n = _unit(d)
        den = 1.0 + self.b * s
        u = self.a * s / den
        up = self.a / (den * den)
        upp = -2.0 * self.a * self.b / (den * den * den)
        lap_each = upp + 2.0 * up / max(s, EPS)
        return u, up * n, -up * n, lap_each, lap_each


@dataclass(frozen=True)
class ProbeFunction:
    """h(r)=sum weights[k] exp(-etas[k] r)."""

    etas: Sequence[float]
    weights: Sequence[float]

    def value_grad_lap(self, rvec: np.ndarray) -> tuple[float, np.ndarray, float]:
        val = 0.0
        grad = np.zeros(3)
        lap = 0.0
        r, u = _unit(rvec)
        for eta, w in zip(self.etas, self.weights):
            ev = w * math.exp(-eta * r)
            val += ev
            grad += -eta * ev * u
            lap += (eta * eta - 2.0 * eta / max(r, EPS)) * ev
        return val, grad, lap


@dataclass(frozen=True)
class ModeTerm:
    lam: float
    gamma: float
    probe: ProbeFunction

    def value_grad_lap(self, r1: np.ndarray, r2: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, float, float]:
        h1, gh1, lh1 = self.probe.value_grad_lap(r1)
        h2, gh2, lh2 = self.probe.value_grad_lap(r2)
        d = r1 - r2
        s, n = _unit(d)
        eg = math.exp(-self.gamma * s)
        g = s * s * eg
        gp = eg * (2.0 * s - self.gamma * s * s)
        gpp = eg * (2.0 - 4.0 * self.gamma * s + self.gamma * self.gamma * s * s)
        lap_g_each = gpp + 2.0 * gp / max(s, EPS)

        val = self.lam * h1 * h2 * g
        grad1 = self.lam * (gh1 * h2 * g + h1 * h2 * gp * n)
        grad2 = self.lam * (h1 * gh2 * g - h1 * h2 * gp * n)
        cross1 = 2.0 * h2 * gp * float(np.dot(gh1, n))
        cross2 = -2.0 * h1 * gp * float(np.dot(gh2, n))
        lap1 = self.lam * (lh1 * h2 * g + h1 * h2 * lap_g_each + cross1)
        lap2 = self.lam * (h1 * lh2 * g + h1 * h2 * lap_g_each + cross2)
        return val, grad1, grad2, lap1, lap2


@dataclass(frozen=True)
class HeliumWavefunction:
    shell: SymmetricShell
    pair: PairJastrow = PairJastrow()
    modes: Sequence[ModeTerm] = ()

    def log_grad_laplog_lapoverpsi(self, R: np.ndarray) -> tuple[float, np.ndarray, float, float]:
        r1 = R[0]
        r2 = R[1]
        sval, sg1, sg2, slap1, slap2 = self.shell.value_grad_lap(r1, r2)
        if sval <= 0.0 or not np.isfinite(sval):
            return -np.inf, np.zeros((2, 3)), 0.0, np.inf

        grad = np.vstack([sg1 / sval, sg2 / sval])
        lap_log = (slap1 + slap2) / sval - float(np.sum(grad * grad))
        logabs = math.log(sval)

        # J terms are already log-amplitude contributions.
        jval, jg1, jg2, jlap1, jlap2 = self.pair.value_grad_lap(r1, r2)
        logabs += jval
        grad += np.vstack([jg1, jg2])
        lap_log += jlap1 + jlap2

        for term in self.modes:
            tv, tg1, tg2, tl1, tl2 = term.value_grad_lap(r1, r2)
            logabs += tv
            grad += np.vstack([tg1, tg2])
            lap_log += tl1 + tl2

        lap_over_psi = lap_log + float(np.sum(grad * grad))
        return logabs, grad, lap_log, lap_over_psi

    def local_energy(self, R: np.ndarray) -> float:
        logabs, _grad, _laplog, lap_over_psi = self.log_grad_laplog_lapoverpsi(R)
        if not np.isfinite(logabs):
            return np.inf
        r1 = max(_norm(R[0]), EPS)
        r2 = max(_norm(R[1]), EPS)
        r12 = max(_norm(R[0] - R[1]), EPS)
        potential = -2.0 / r1 - 2.0 / r2 + 1.0 / r12
        return -0.5 * lap_over_psi + potential


def default_mode_terms(rank: int, strength: float = -0.05) -> list[ModeTerm]:
    """Small fixed low-rank probes for a cheap first run."""
    probes = [
        ProbeFunction((1.2, 2.4), (1.0, -0.55)),
        ProbeFunction((0.8, 1.7, 3.0), (0.7, -1.0, 0.35)),
        ProbeFunction((1.0, 2.0), (1.0, 0.4)),
        ProbeFunction((0.55, 1.4, 2.8), (0.4, -0.8, 0.4)),
    ]
    gammas = [0.8, 1.2, 1.8, 0.45]
    return [ModeTerm(strength / math.sqrt(i + 1.0), gammas[i], probes[i]) for i in range(rank)]


def make_model(
    name: str,
    rank: int = 0,
    b: float = 0.35,
    mode_strength: float = -0.05,
    shell_kind: str = "cusp",
) -> HeliumWavefunction:
    # one_scale is the stable smoke-test baseline with known analytic energy.
    # multiscale_default is available for probing radial flexibility, but its
    # coefficients are not optimized and therefore should not be overread.
    if shell_kind == "multiscale":
        shell = SymmetricShell.multiscale_default()
    elif shell_kind == "one_scale":
        shell = SymmetricShell.one_scale()
    else:
        shell = SymmetricShell.cusp_product_default()
    if name.upper() == "A":
        return HeliumWavefunction(shell=shell)
    if name.upper() == "B":
        return HeliumWavefunction(shell=shell, pair=PairJastrow(b=b, enabled=True))
    if name.upper() == "C":
        return HeliumWavefunction(
            shell=shell,
            pair=PairJastrow(b=b, enabled=True),
            modes=default_mode_terms(rank, strength=mode_strength),
        )
    raise ValueError(f"unknown model {name!r}")
