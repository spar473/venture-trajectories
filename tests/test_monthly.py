"""Tests for the grouped discrete-time month-by-month logistic model."""

from datetime import date

import numpy as np
from scipy.optimize import minimize

from trajectories.methods import monthly
from trajectories.seeds import Seed


def _synthetic_history(n: int = 240, seed: int = 3) -> list[Seed]:
    rng = np.random.default_rng(seed)
    out: list[Seed] = []
    for i in range(n):
        rank = float(rng.uniform(0.0, 1.0))
        prob_month = 1.0 / (1.0 + np.exp(-(-4.2 + 2.5 * (rank - 0.5))))
        ev = None
        for m in range(1, 25):
            if rng.random() < prob_month:
                ev = float(m) - 0.2
                break
        out.append(
            Seed(
                f"s{i}",
                date(2020, 1, 1),
                1e6 + rank * 5e6,
                "USA",
                True,
                "sw",
                True,
                ev,
                None,
                None,
                30.0,
                size_rank=rank,
            )
        )
    return out


def test_grouped_likelihood_matches_expanded_bernoulli() -> None:
    history = _synthetic_history(n=80, seed=7)
    exp_m, ev_a, _, ranks, active, _ = monthly._grouped_arrays(history, "labelled")
    idx = np.flatnonzero(active)
    coef_grouped = monthly._fit_coef(exp_m[idx], ev_a[idx], ranks[idx], c_val=2.0)
    assert coef_grouped is not None

    rows_x, rows_y = [], []
    for i in idx:
        for j in range(4):
            months = int(exp_m[i, j])
            for m in range(months):
                row = np.zeros(5)
                row[j] = 1.0
                row[4] = ranks[i]
                rows_x.append(row)
                rows_y.append(1.0 if (m == months - 1 and ev_a[i, j] == 1.0) else 0.0)
    x, y = np.array(rows_x), np.array(rows_y)

    def nll(w: np.ndarray) -> float:
        eta = np.clip(x @ w, -20.0, 20.0)
        return (
            float(np.sum(np.logaddexp(0.0, eta) - y * eta))
            + 0.5 * 1e-4 * float(np.dot(w[:4], w[:4]))
            + 0.25 * float(w[4] ** 2)
        )

    coef_expanded = minimize(nll, np.zeros(5), method="BFGS").x
    assert np.max(np.abs(coef_grouped - coef_expanded)) < 1e-4


def test_monthly_learns_size_effect_and_returns_interval() -> None:
    history = _synthetic_history()
    model = monthly.fit(history, seed=1, bootstrap_draws=25)
    low_q = Seed("ql", date(2022, 1, 1), 1e6, "USA", True, "sw", True, None, None, None, 0.0, size_rank=0.1)
    high_q = Seed("qh", date(2022, 1, 1), 6e6, "USA", True, "sw", True, None, None, None, 0.0, size_rank=0.9)
    p_low, p_high = model.predict(low_q, age=0.0), model.predict(high_q, age=0.0)
    assert p_low.rate < p_high.rate
    assert p_low.low <= p_low.rate <= p_low.high
    assert p_high.low <= p_high.rate <= p_high.high
    assert p_low.group_size > 0.0


def test_monthly_handles_empty_history() -> None:
    model = monthly.fit([], bootstrap_draws=0)
    q = Seed("q", date(2022, 1, 1), 1e6, "USA", True, "sw", True, None, None, None, 0.0, size_rank=0.5)
    pred = model.predict(q, age=0.0)
    assert pred.rate == 0.0 and pred.group_size == 0.0
