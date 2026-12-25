"""Kernel-weighted rate on rolling size rank, shrunk toward the overall average."""

from dataclasses import dataclass

import numpy as np

from ..seeds import Seed
from . import Prediction, at_risk_completed, beta_interval, did_raise_by_horizon, kish_n

H_GRID = (0.08, 0.14, 0.22, 0.32)
K_GRID = (10.0, 20.0, 40.0, 80.0)
DEFAULT_H = 0.20
DEFAULT_K = 40.0


def shrink_rate(p_hat: float, n_eff: float, p0: float, k: float) -> tuple[float, float, float]:
    """Pull a group rate toward p0 with strength k and return (rate, low_90, high_90)."""
    alpha_p = n_eff * p_hat + k * p0
    beta_p = n_eff * (1.0 - p_hat) + k * (1.0 - p0)
    total = alpha_p + beta_p
    rate = alpha_p / total if total > 0.0 else p0
    lo, hi = beta_interval(alpha_p, beta_p)
    return float(rate), lo, hi


def _predict_arrays(
    r: float,
    ranks: np.ndarray,
    ys: np.ndarray,
    p0: float,
    h: float,
    k: float,
) -> tuple[float, float, float, float]:
    weights = np.exp(-0.5 * ((ranks - r) / h) ** 2)
    w_sum = float(weights.sum())
    if w_sum <= 0.0:
        rate, lo, hi = shrink_rate(p0, 0.0, p0, max(k, 1.0))
        return rate, lo, hi, 0.0
    p_hat = float(np.dot(weights, ys) / w_sum)
    n_eff = kish_n(weights)
    rate, lo, hi = shrink_rate(p_hat, n_eff, p0, k)
    return rate, lo, hi, n_eff


def _tune_hk(history: list[Seed], outcome: str) -> tuple[float, float]:
    peers = [
        p
        for p in sorted(at_risk_completed(history, 0.0, outcome), key=lambda s: s.seed_date)
        if p.size_rank is not None
    ]
    if len(peers) < 60:
        return DEFAULT_H, DEFAULT_K
    split = int(len(peers) * 0.6)
    train, val = peers[:split], peers[split:]
    tr_r = np.array([p.size_rank for p in train], dtype=float)
    tr_y = np.array([float(did_raise_by_horizon(p, 0.0, outcome)) for p in train], dtype=float)
    va_r = np.array([p.size_rank for p in val], dtype=float)
    va_y = np.array([float(did_raise_by_horizon(p, 0.0, outcome)) for p in val], dtype=float)
    p0 = float(tr_y.mean())

    best_score = float("inf")
    best_pair = (DEFAULT_H, DEFAULT_K)
    for h in H_GRID:
        # Vectorize pairwise distances once per bandwidth h.
        weights = np.exp(-0.5 * ((va_r[:, None] - tr_r[None, :]) / h) ** 2)
        w_sum = weights.sum(axis=1)
        w_sq = (weights * weights).sum(axis=1)
        p_hat = np.where(w_sum > 0, (weights @ tr_y) / np.where(w_sum > 0, w_sum, 1.0), p0)
        n_eff = np.where(w_sq > 0, (w_sum * w_sum) / np.where(w_sq > 0, w_sq, 1.0), 0.0)
        for k in K_GRID:
            pred = (n_eff * p_hat + k * p0) / (n_eff + k)
            score = float(np.mean((pred - va_y) ** 2))
            if score < best_score:
                best_score = score
                best_pair = (h, k)
    return best_pair


@dataclass(frozen=True)
class WeightedModel:
    """Stores past history plus tuned bandwidth h and shrinkage strength k."""

    history: list[Seed]
    h: float
    k: float
    outcome: str = "labelled"

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Predict 24-month rate using Gaussian weights on size_rank, shrunk to average."""
        peers = at_risk_completed(self.history, age, self.outcome)
        if not peers:
            return Prediction(rate=0.0, low=0.0, high=1.0, group_size=0.0)
        p0 = sum(did_raise_by_horizon(p, age, self.outcome) for p in peers) / len(peers)
        ranked = [p for p in peers if p.size_rank is not None]
        if seed.size_rank is None or not ranked:
            rate, lo, hi = shrink_rate(p0, float(len(peers)), p0, 1.0)
            return Prediction(rate=rate, low=lo, high=hi, group_size=float(len(peers)))
        ranks = np.array([p.size_rank for p in ranked], dtype=float)
        ys = np.array([float(did_raise_by_horizon(p, age, self.outcome)) for p in ranked], dtype=float)
        rate, lo, hi, n_eff = _predict_arrays(seed.size_rank, ranks, ys, p0, self.h, self.k)
        return Prediction(rate=rate, low=lo, high=hi, group_size=n_eff)


def fit(
    history: list[Seed],
    *,
    outcome: str = "labelled",
    seed: int = 0,
    h: float | None = None,
    k: float | None = None,
) -> WeightedModel:
    """Fit weighted model, tuning h and k inside history unless explicitly supplied."""
    del seed
    if h is None or k is None:
        tuned_h, tuned_k = _tune_hk(history, outcome)
        h = tuned_h if h is None else h
        k = tuned_k if k is None else k
    return WeightedModel(history=list(history), h=float(h), k=float(k), outcome=outcome)
