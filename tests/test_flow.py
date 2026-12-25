"""Tests exact vs RK4 solutions, conservation S+A+C=1, and synthetic rate recovery."""

from datetime import date

import numpy as np

from trajectories.methods import flow
from trajectories.seeds import Seed


def _simulate_competing_risks(
    true_a: list[float], true_c: list[float], n: int = 3000, seed: int = 11
) -> list[Seed]:
    rng = np.random.default_rng(seed)
    out: list[Seed] = []
    for i in range(n):
        sa = cl = None
        for j, (lo, hi) in enumerate(flow.STRETCHES):
            rate = true_a[j] + true_c[j]
            wait = rng.exponential(1.0 / rate) if rate > 0 else float("inf")
            if wait <= hi - lo:
                if rng.random() < true_a[j] / rate:
                    sa = lo + wait
                else:
                    cl = lo + wait
                break
        follow = float(rng.uniform(8.0, 36.0))
        sa_obs = sa if sa is not None and sa <= follow else None
        cl_obs = cl if cl is not None and cl <= follow else None
        out.append(
            Seed(f"s{i}", date(2020, 1, 1), 2e6, "USA", True, "sw", True, sa_obs, None, cl_obs, follow)
        )
    return out


def test_rk4_matches_exact_and_conserves_mass() -> None:
    rates_a = [0.004, 0.012, 0.018, 0.009]
    rates_c = [0.002, 0.005, 0.007, 0.004]
    exact = flow.solve_exact(rates_a, rates_c, start_age=0.0, end_age=24.0)
    trace: list[tuple[float, float, float]] = []
    rk4 = flow.solve_rk4(rates_a, rates_c, start_age=0.0, end_age=24.0, steps_per_stretch=60, trace=trace)
    for ev, rv in zip(exact, rk4, strict=True):
        assert abs(ev - rv) < 1e-7
    for s_val, a_val, c_val in trace:
        assert abs((s_val + a_val + c_val) - 1.0) < 1e-12


def test_flow_recovers_rates_from_censored_synthetic_data() -> None:
    true_a = [0.005, 0.015, 0.020, 0.010]
    true_c = [0.002, 0.004, 0.006, 0.003]
    history = _simulate_competing_risks(true_a, true_c, n=4000, seed=17)
    model = flow.fit(history, seed=2, bootstrap_draws=40)
    for est, truth in zip(model.rates_a, true_a, strict=True):
        assert abs(est - truth) < 0.004
    for est, truth in zip(model.rates_c, true_c, strict=True):
        assert abs(est - truth) < 0.003
    _, true_prob, _ = flow.solve_exact(true_a, true_c, 0.0, 24.0)
    pred = model.predict(history[0], age=0.0)
    assert abs(pred.rate - true_prob) < 0.025
    assert pred.low <= true_prob <= pred.high or abs(pred.rate - true_prob) < 0.02
