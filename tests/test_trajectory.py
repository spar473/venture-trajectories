"""Tests trajectory parameter recovery, zero leakage across all six methods, and random labels."""

import math
from datetime import date, timedelta

import numpy as np

from trajectories.methods import average, flow, monthly, size_band, trajectory, weighted
from trajectories.score import beats_average, paired_brier_gain
from trajectories.seeds import Dataset, Seed, history_as_of
from trajectories.trial import walk_forward_predict


def _simulate_trajectory(n: int = 2500, seed: int = 5) -> list[Seed]:
    rng = np.random.default_rng(seed)
    true_alpha = np.array([-4.4, -4.0, -3.9, -4.2])
    true_b1, true_b2 = 1.6, 0.9
    out: list[Seed] = []
    for i in range(n):
        rank = float(rng.uniform(0.0, 1.0))
        market = float(math.exp(rng.uniform(-0.6, 0.6)))
        sa = None
        shift = true_b1 * (rank - 0.5) + true_b2 * math.log(market)
        for j, (lo, hi) in enumerate(flow.STRETCHES):
            rate = math.exp(true_alpha[j] + shift)
            wait = rng.exponential(1.0 / rate)
            if wait <= hi - lo:
                sa = lo + wait
                break
        follow = float(rng.uniform(12.0, 36.0))
        sa_obs = sa if sa is not None and sa <= follow else None
        out.append(
            Seed(
                f"s{i}",
                date(2020, 1, 1) + timedelta(days=i % 300),
                1e6 * (1.0 + rank * 8.0),
                "USA",
                True,
                "sw",
                True,
                sa_obs,
                None,
                None,
                follow,
                size_rank=rank,
                market_ratio=market,
            )
        )
    return out


def test_trajectory_recovers_rates_from_synthetic_data() -> None:
    history = _simulate_trajectory()
    model = trajectory.fit(
        history,
        features=("size_rank", "market"),
        lam_diff=0.5,
        lam_beta=0.1,
        bootstrap_draws=20,
        seed=2,
    )
    assert abs(model.params[4] - 1.6) < 0.35
    assert abs(model.params[5] - 0.9) < 0.35
    low_q = Seed("ql", date(2022, 1, 1), 1e6, "USA", True, "sw", True, None, None, None, 0.0, 0.1, 0.6)
    high_q = Seed("qh", date(2022, 1, 1), 8e6, "USA", True, "sw", True, None, None, None, 0.0, 0.9, 1.8)
    assert model.predict(low_q).rate < model.predict(high_q).rate


def test_trajectory_stepwise_handles_censored_tail() -> None:
    # Half the history is young (<24m follow-up), mirroring Crunchbase's 2012-2013 tail.
    completed = _simulate_trajectory(n=200, seed=9)
    young = [
        Seed(
            f"y{i}",
            date(2023, 1, 1) + timedelta(days=i),
            2e6,
            "USA",
            True,
            "sw",
            True,
            None,
            None,
            None,
            10.0,
            0.5,
            1.0,
        )
        for i in range(200)
    ]
    model = trajectory.fit(completed + young, bootstrap_draws=0, allow_industry=False)
    assert model.steps
    assert all(math.isfinite(step["val_brier_after"]) for step in model.steps if "val_brier_after" in step)


def test_all_six_methods_ignore_future_events() -> None:
    start = date(2020, 1, 1)
    base: list[Seed] = []
    mutated: list[Seed] = []
    for i in range(120):
        day = start + timedelta(days=i * 7)
        rank = (i % 10) / 9.0
        base_ev = 14.0 if (i % 3 == 0) else None
        mut_ev = 14.0 if (i % 3 != 0) else None
        base.append(
            Seed(
                f"c{i}", day, 1e6 + rank * 5e6, "USA", True, "sw", True, base_ev, None, None, 36.0, rank, 1.1
            )
        )
        # Flip every event that happens after day + 10m (all are after 2021-01-01 for i >= 12).
        ev = mut_ev if day + timedelta(days=420) > date(2021, 1, 1) else base_ev
        mutated.append(
            Seed(f"c{i}", day, 1e6 + rank * 5e6, "USA", True, "sw", True, ev, None, None, 36.0, rank, 1.1)
        )

    h1 = history_as_of(base, date(2021, 1, 1))
    h2 = history_as_of(mutated, date(2021, 1, 1))
    query = Seed("q", date(2021, 1, 1), 3e6, "USA", True, "sw", True, None, None, None, 0.0, 0.5, 1.1)
    for mod in (average, size_band, weighted, monthly, flow, trajectory):
        assert mod.fit(h1, seed=0).predict(query).rate == mod.fit(h2, seed=0).predict(query).rate


def test_no_method_passes_on_random_labels() -> None:
    rng = np.random.default_rng(42)
    start = date(2020, 1, 1)
    seeds: list[Seed] = []
    for i in range(320):
        day = start + timedelta(days=int(i * 4))
        rank = float(rng.uniform(0.0, 1.0))
        raised = float(rng.uniform(4.0, 22.0)) if rng.random() < 0.25 else None
        seeds.append(
            Seed(
                f"r{i}",
                day,
                5e5 * (1.0 + rank * 9.0),
                "USA",
                bool(i % 2),
                "sw",
                bool(i % 3),
                raised,
                None,
                None,
                30.0,
                rank,
                float(rng.uniform(0.7, 1.4)),
            )
        )
    ds = Dataset("rand", start, date(2026, 1, 1), seeds, ())
    fitters = {
        "average": lambda h, o, s: average.fit(h, outcome=o, seed=s),
        "size_band": lambda h, o, s: size_band.fit(h, outcome=o, seed=s),
        "weighted": lambda h, o, s: weighted.fit(h, outcome=o, seed=s),
        "monthly": lambda h, o, s: monthly.fit(h, outcome=o, seed=s, bootstrap_draws=5),
        "flow": lambda h, o, s: flow.fit(h, outcome=o, seed=s, bootstrap_draws=5),
        "trajectory": lambda h, o, s: trajectory.fit(h, outcome=o, seed=s, bootstrap_draws=5),
    }
    recs = walk_forward_predict(ds, fitters, 2023, 2023, age=0.0, seed=0)
    y = np.array([r["y"] for r in recs["average"]], dtype=float)
    ref = np.array([r["rate"] for r in recs["average"]], dtype=float)
    for name in ("size_band", "weighted", "monthly", "flow", "trajectory"):
        p = np.array([r["rate"] for r in recs[name]], dtype=float)
        gain = paired_brier_gain(p, ref, y, draws=300, seed=1)
        assert not beats_average(gain), f"{name} falsely passed on random labels: {gain}"
