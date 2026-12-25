"""Tests walk-forward scoring ensures equal history and blocks future-event leakage."""

from datetime import date, timedelta
from pathlib import Path

from trajectories.check import schema_problems
from trajectories.files import read_json
from trajectories.methods import Prediction
from trajectories.score import METHOD_ORDER
from trajectories.seeds import Dataset, Seed
from trajectories.trial import walk_forward_predict

ROOT = Path(__file__).resolve().parent.parent


class _Recorder:
    def __init__(self, history: list[Seed], seen_sizes: list[int]) -> None:
        self.rate = sum(
            1
            for s in history
            if s.follow_up_months >= 24.0 and s.series_a_months is not None and s.series_a_months <= 24.0
        ) / max(1, sum(1 for s in history if s.follow_up_months >= 24.0))
        self.n = len(history)
        seen_sizes.append(self.n)

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        return Prediction(rate=self.rate, low=0.0, high=1.0, group_size=float(self.n))


def _make_dataset(mutate_after: date | None = None) -> Dataset:
    start = date(2020, 1, 1)
    seeds = []
    for i in range(40):
        sday = start + timedelta(days=30 * i)
        raised = 12.0 if i % 3 == 0 else None
        if mutate_after is not None and sday + timedelta(days=365) > mutate_after:
            raised = 10.0  # flip every event occurring after mutate_after
        seeds.append(
            Seed(f"c{i}", sday, 1e6 * (i % 4 + 1), "USA", True, "sw", True, raised, None, None, 36.0)
        )
    return Dataset("inv", start, date(2025, 1, 1), seeds, ())


def test_walk_forward_gives_identical_history_and_blocks_future_events() -> None:
    sizes_a: list[int] = []
    sizes_b: list[int] = []
    fitters = {
        "a": lambda h, o, s: _Recorder(h, sizes_a),
        "b": lambda h, o, s: _Recorder(h, sizes_b),
    }
    base = walk_forward_predict(_make_dataset(), fitters, 2022, 2022, age=0.0)
    mutated = walk_forward_predict(
        _make_dataset(mutate_after=date(2022, 1, 1)),
        {"a": lambda h, o, s: _Recorder(h, []), "b": lambda h, o, s: _Recorder(h, [])},
        2022,
        2022,
        age=0.0,
    )
    assert sizes_a == sizes_b
    # On the very first prediction in Jan 2022, events after 2022-01-01 must have zero effect.
    assert base["a"][0]["rate"] == mutated["a"][0]["rate"]
    assert base["a"][0]["group_size"] == mutated["a"][0]["group_size"]


def test_committed_trial_json_matches_schema_and_lists_all_methods() -> None:
    trial_path = ROOT / "data" / "trial.json"
    schema_path = ROOT / "schema" / "trial.schema.json"
    assert schema_problems(trial_path, schema_path) == []
    trial = read_json(trial_path)
    assert trial["winner"] in METHOD_ORDER
    cb_methods = trial["datasets"]["crunchbase2013"]["labelled"]["age_0"]["methods"]
    ai_methods = trial["datasets"]["ai_2021_2026"]["labelled"]["age_0"]["methods"]
    assert set(cb_methods) == set(METHOD_ORDER)
    assert set(ai_methods) == set(METHOD_ORDER)
    assert len(trial["raw_fingerprints"]) == 3
