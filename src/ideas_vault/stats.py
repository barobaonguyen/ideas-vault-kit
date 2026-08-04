"""Vault-wide statistics computed over scored ideas."""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from pathlib import Path

from ideas_vault.frontmatter import IdeaMeta
from ideas_vault.index import collect


@dataclass(frozen=True)
class VaultStats:
    total: int
    scored: int
    unscored: int
    average_score: float
    median_score: float
    verdict_counts: dict[str, int]
    market_counts: dict[str, int]
    buckets: list[tuple[str, int]]


_VALID_VERDICTS = {"GO", "PIVOT", "NO-GO"}


def compute(metas: list[IdeaMeta]) -> VaultStats:
    """Compute aggregate statistics from a list of idea metadata."""
    total = len(metas)
    scores = [meta.score for meta in metas if meta.score is not None]
    scored = len(scores)
    unscored = total - scored

    if scores:
        average_score = round(float(statistics.mean(scores)), 2)
        median_score = round(float(statistics.median(scores)), 2)
    else:
        average_score = 0.0
        median_score = 0.0

    verdict_counts: dict[str, int] = {
        "GO": 0,
        "PIVOT": 0,
        "NO-GO": 0,
        "unscored": 0,
    }
    for meta in metas:
        if meta.score is None or meta.verdict not in _VALID_VERDICTS:
            verdict_counts["unscored"] += 1
        else:
            verdict_counts[meta.verdict] += 1

    raw_market_counts: dict[str, int] = {}
    for meta in metas:
        key = "unknown" if meta.market_status == "" else meta.market_status
        raw_market_counts[key] = raw_market_counts.get(key, 0) + 1
    market_counts = dict(sorted(raw_market_counts.items(), key=lambda item: (-item[1], item[0])))

    buckets: list[tuple[str, int]] = [
        ("0-14 (NO-GO band)", sum(1 for s in scores if 0 <= s <= 14)),
        ("15-22", sum(1 for s in scores if 15 <= s <= 22)),
        ("23-29", sum(1 for s in scores if 23 <= s <= 29)),
        ("30-40 (GO band)", sum(1 for s in scores if 30 <= s <= 40)),
    ]

    return VaultStats(
        total=total,
        scored=scored,
        unscored=unscored,
        average_score=average_score,
        median_score=median_score,
        verdict_counts=verdict_counts,
        market_counts=market_counts,
        buckets=buckets,
    )


def render_stats(stats: VaultStats) -> str:
    """Render vault statistics as a markdown report."""
    lines: list[str] = []

    lines.append("# Vault stats")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---:|")
    lines.append(f"| Ideas | {stats.total} |")
    lines.append(f"| Scored | {stats.scored} |")
    lines.append(f"| Unscored | {stats.unscored} |")
    lines.append(f"| Average score /40 | {stats.average_score} |")
    lines.append(f"| Median score /40 | {stats.median_score} |")

    lines.append("")
    lines.append("## Verdicts")
    lines.append("")
    lines.append("| Verdict | Count |")
    lines.append("|---|---:|")
    for verdict_label, count in stats.verdict_counts.items():
        lines.append(f"| {verdict_label} | {count} |")

    lines.append("")
    lines.append("## Score distribution")
    lines.append("")
    lines.append("| Band | Count | |")
    lines.append("|---|---:|---|")
    for label, count in stats.buckets:
        lines.append(f"| {label} | {count} | {'#' * count} |")

    lines.append("")
    lines.append("## Market status")
    lines.append("")
    lines.append("| Status | Count |")
    lines.append("|---|---:|")
    if stats.market_counts:
        for status, count in stats.market_counts.items():
            lines.append(f"| {status} | {count} |")
    else:
        lines.append("| - | 0 |")

    return "\n".join(lines) + "\n"


def stats_for_vault(vault: Path) -> VaultStats:
    """Collect ideas from a vault path and compute their statistics."""
    return compute(collect(vault))
