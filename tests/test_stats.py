from __future__ import annotations

from pathlib import Path

from ideas_vault.frontmatter import IdeaMeta
from ideas_vault.stats import VaultStats, compute, render_stats, stats_for_vault


def _golden_sample_a() -> list[IdeaMeta]:
    return [
        IdeaMeta(
            title="First Idea",
            date="2026-01-01",
            verdict="GO",
            score=32,
            market_status="crowded",
            folder="001-first",
        ),
        IdeaMeta(
            title="Second Idea",
            date="2026-01-01",
            verdict="PIVOT",
            score=20,
            market_status="crowded",
            folder="002-second",
        ),
        IdeaMeta(
            title="Third Idea",
            date="2026-01-01",
            verdict="NO-GO",
            score=11,
            market_status="saturated",
            folder="003-third",
        ),
        IdeaMeta(
            title="Fourth Idea",
            date="2026-01-01",
            verdict="",
            score=None,
            market_status="",
            folder="004-fourth",
        ),
    ]


GOLDEN_A_RENDER = """# Vault stats

| Metric | Value |
|---|---:|
| Ideas | 4 |
| Scored | 3 |
| Unscored | 1 |
| Average score /40 | 21.0 |
| Median score /40 | 20.0 |

## Verdicts

| Verdict | Count |
|---|---:|
| GO | 1 |
| PIVOT | 1 |
| NO-GO | 1 |
| unscored | 1 |

## Score distribution

| Band | Count | |
|---|---:|---|
| 0-14 (NO-GO band) | 1 | # |
| 15-22 | 1 | # |
| 23-29 | 0 |  |
| 30-40 (GO band) | 1 | # |

## Market status

| Status | Count |
|---|---:|
| crowded | 2 |
| saturated | 1 |
| unknown | 1 |
"""

GOLDEN_B_RENDER = """# Vault stats

| Metric | Value |
|---|---:|
| Ideas | 0 |
| Scored | 0 |
| Unscored | 0 |
| Average score /40 | 0.0 |
| Median score /40 | 0.0 |

## Verdicts

| Verdict | Count |
|---|---:|
| GO | 0 |
| PIVOT | 0 |
| NO-GO | 0 |
| unscored | 0 |

## Score distribution

| Band | Count | |
|---|---:|---|
| 0-14 (NO-GO band) | 0 |  |
| 15-22 | 0 |  |
| 23-29 | 0 |  |
| 30-40 (GO band) | 0 |  |

## Market status

| Status | Count |
|---|---:|
| - | 0 |
"""


def test_compute_golden_sample_a() -> None:
    stats = compute(_golden_sample_a())

    assert stats.total == 4
    assert stats.scored == 3
    assert stats.unscored == 1
    assert stats.average_score == 21.0
    assert stats.median_score == 20.0
    assert stats.verdict_counts == {"GO": 1, "PIVOT": 1, "NO-GO": 1, "unscored": 1}
    assert stats.market_counts == {"crowded": 2, "saturated": 1, "unknown": 1}
    assert stats.buckets == [
        ("0-14 (NO-GO band)", 1),
        ("15-22", 1),
        ("23-29", 0),
        ("30-40 (GO band)", 1),
    ]


def test_compute_empty() -> None:
    stats = compute([])

    assert stats.total == 0
    assert stats.scored == 0
    assert stats.unscored == 0
    assert stats.average_score == 0.0
    assert stats.median_score == 0.0
    assert stats.verdict_counts == {"GO": 0, "PIVOT": 0, "NO-GO": 0, "unscored": 0}
    assert stats.market_counts == {}
    assert stats.buckets == [
        ("0-14 (NO-GO band)", 0),
        ("15-22", 0),
        ("23-29", 0),
        ("30-40 (GO band)", 0),
    ]


def test_scored_idea_with_unknown_verdict_counts_as_unscored() -> None:
    metas = [
        IdeaMeta(
            title="Odd",
            date="2026-01-01",
            verdict="MAYBE",
            score=25,
            market_status="crowded",
            folder="001-odd",
        )
    ]
    stats = compute(metas)

    assert stats.scored == 1
    assert stats.verdict_counts == {"GO": 0, "PIVOT": 0, "NO-GO": 0, "unscored": 1}


def test_median_score_is_float_for_int_inputs() -> None:
    metas = [
        IdeaMeta(
            title="A",
            date="2026-01-01",
            verdict="NO-GO",
            score=11,
            market_status="saturated",
            folder="001-a",
        ),
        IdeaMeta(
            title="B",
            date="2026-01-01",
            verdict="PIVOT",
            score=20,
            market_status="crowded",
            folder="002-b",
        ),
        IdeaMeta(
            title="C",
            date="2026-01-01",
            verdict="GO",
            score=32,
            market_status="crowded",
            folder="003-c",
        ),
    ]
    stats = compute(metas)

    assert isinstance(stats.median_score, float)
    assert isinstance(stats.average_score, float)
    assert stats.median_score == 20.0


def test_render_golden_sample_a() -> None:
    assert render_stats(compute(_golden_sample_a())) == GOLDEN_A_RENDER


def test_render_empty() -> None:
    assert render_stats(compute([])) == GOLDEN_B_RENDER


def test_market_counts_order_ties_alphabetical() -> None:
    metas = [
        IdeaMeta(
            title="A",
            date="2026-01-01",
            verdict="NO-GO",
            score=10,
            market_status="blue_ocean",
            folder="001-a",
        ),
        IdeaMeta(
            title="B",
            date="2026-01-01",
            verdict="PIVOT",
            score=15,
            market_status="dominated",
            folder="002-b",
        ),
    ]
    stats = compute(metas)

    assert list(stats.market_counts.keys()) == ["blue_ocean", "dominated"]
    assert stats.market_counts == {"blue_ocean": 1, "dominated": 1}


def test_stats_for_vault(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    idea_dir = vault / "001-foo"
    idea_dir.mkdir()
    readme = idea_dir / "README.md"
    readme.write_text(
        """\
---
title: Foo
date: 2026-01-01
verdict: PIVOT
score: 28
market_status: blue_ocean
---

# Foo

Body.
""",
        encoding="utf-8",
    )

    stats = stats_for_vault(vault)

    assert isinstance(stats, VaultStats)
    assert stats.total == 1
    assert stats.scored == 1
    assert stats.unscored == 0
    assert stats.verdict_counts == {"GO": 0, "PIVOT": 1, "NO-GO": 0, "unscored": 0}
