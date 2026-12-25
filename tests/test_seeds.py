"""Tests for seed loaders and strict point-in-time history masking on invented CSVs."""

from datetime import date
from pathlib import Path

from trajectories.seeds import Seed, history_as_of, load_ai_rounds, load_crunchbase


def test_load_crunchbase_invented(tmp_path: Path) -> None:
    (tmp_path / "objects.csv").write_text(
        "id,entity_type,category_code,closed_at,country_code\n"
        "c1,Company,software,,USA\n"
        "c2,Company,biotech,2011-06-01,NZL\n"
        "c3,FinancialOrg,finance,,USA\n",
        encoding="utf-8",
    )
    (tmp_path / "funding_rounds.csv").write_text(
        "object_id,funded_at,funding_round_code,raised_amount_usd\n"
        "c1,2010-01-01,seed,1000000\n"
        "c1,2011-01-01,a,5000000\n"
        "c2,2010-03-01,angel,500000\n"
        "c2,2010-09-01,unattributed,700000\n"
        "c3,2010-01-01,seed,100000\n",
        encoding="utf-8",
    )
    ds = load_crunchbase(tmp_path)
    assert [s.company_id for s in ds.seeds] == ["c1", "c2"]
    c1, c2 = ds.seeds
    assert c1.is_software and c1.is_us and round(c1.series_a_months or 0, 1) == 12.0
    assert not c2.is_software and not c2.is_us
    assert c2.closed_months is not None and 14.5 < c2.closed_months < 15.5
    assert c2.unlabelled_months is not None and 5.5 < c2.unlabelled_months < 6.5
    assert ds.series_a_dates == (date(2011, 1, 1),)


def test_load_ai_rounds_invented(tmp_path: Path) -> None:
    csv_path = tmp_path / "ai.csv"
    csv_path.write_text(
        "announced_date,company_name,company_domain,country,sector,founded_year,stage,amount_usd\n"
        "2022-01-01,Alpha,alpha.ai,United States,Enterprise,2021,Seed,2000000\n"
        "2023-01-01,Alpha,alpha.ai,United States,Enterprise,2021,Series A,10000000\n"
        "2022-06-01,Beta,beta.ai,New Zealand,Health,2022,Angel,1000000\n"
        "2023-06-01,Beta,beta.ai,New Zealand,Health,2022,Undisclosed,3000000\n",
        encoding="utf-8",
    )
    ds = load_ai_rounds(csv_path)
    assert [s.company_id for s in ds.seeds] == ["alpha.ai", "beta.ai"]
    alpha, beta = ds.seeds
    assert alpha.is_us and round(alpha.series_a_months or 0, 1) == 12.0 and alpha.closed_months is None
    assert not beta.is_us and round(beta.unlabelled_months or 0, 1) == 12.0


def test_history_as_of_masks_future_events() -> None:
    early = Seed("a", date(2020, 1, 1), 1e6, "USA", True, "sw", True, 18.0, 10.0, 20.0, 36.0)
    same_day = Seed("b", date(2021, 1, 1), 1e6, "USA", True, "sw", True, 6.0, None, None, 24.0)
    later = Seed("c", date(2021, 6, 1), 1e6, "USA", True, "sw", True, 6.0, None, None, 24.0)

    seen = history_as_of([early, same_day, later], date(2021, 1, 1))
    assert [s.company_id for s in seen] == ["a"]
    a = seen[0]
    assert a.series_a_months is None
    assert a.closed_months is None
    assert a.unlabelled_months == 10.0
    assert 11.9 <= a.follow_up_months <= 12.1
