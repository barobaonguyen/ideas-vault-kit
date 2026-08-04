from __future__ import annotations

from pathlib import Path

from ideas_vault.frontmatter import IdeaMeta
from ideas_vault.similar import (
    find_pairs,
    render_similar,
    similar_in_vault,
    similarity,
    tokenize,
)

META_001 = IdeaMeta(
    title="Crosspost scheduler for indie makers",
    date="2026-01-01",
    verdict="GO",
    score=32,
    market_status="crowded",
    folder="001-postpal-crosspost",
)
META_002 = IdeaMeta(
    title="Crosspost scheduler for makers",
    date="2026-01-02",
    verdict="GO",
    score=30,
    market_status="crowded",
    folder="002-crosspost-tool",
)
META_003 = IdeaMeta(
    title="Restaurant menu app for iOS",
    date="2026-01-03",
    verdict="NO-GO",
    score=10,
    market_status="saturated",
    folder="003-ios-restaurant-apps",
)
THREE_METAS = [META_001, META_002, META_003]

EMPTY_TOKEN_META = IdeaMeta(
    title="the and of",
    date="2026-01-04",
    verdict="",
    score=None,
    market_status="",
    folder="004-empty-title",
)

META_ORDER_1 = IdeaMeta(
    title="one two three",
    date="2026-01-05",
    verdict="PIVOT",
    score=20,
    market_status="crowded",
    folder="001-a",
)
META_ORDER_2 = IdeaMeta(
    title="one two three",
    date="2026-01-06",
    verdict="PIVOT",
    score=20,
    market_status="crowded",
    folder="002-b",
)
META_ORDER_3 = IdeaMeta(
    title="red blue green",
    date="2026-01-07",
    verdict="PIVOT",
    score=20,
    market_status="crowded",
    folder="003-c",
)
META_ORDER_4 = IdeaMeta(
    title="red blue yellow",
    date="2026-01-08",
    verdict="PIVOT",
    score=20,
    market_status="crowded",
    folder="004-d",
)

GOLDEN_SAMPLE_A = """\
# Similar ideas

1 pair above 0.4 similarity.

| Score | A | B | Shared words |
|---:|---|---|---|
| 0.75 | #001 Crosspost scheduler for indie makers | #002 Crosspost scheduler for makers | crosspost, makers, scheduler |
"""

GOLDEN_SAMPLE_B = """\
# Similar ideas

No pairs above 0.4 similarity.
"""


def test_tokenize() -> None:
    assert tokenize("Crosspost scheduler for indie makers") == {
        "crosspost",
        "scheduler",
        "indie",
        "makers",
    }
    assert tokenize("the and of") == set()


def test_similarity() -> None:
    assert (
        similarity("Crosspost scheduler for indie makers", "Crosspost scheduler for makers") == 0.75
    )
    assert similarity("Crosspost tool", "") == 0.0
    assert similarity("Same title", "Same title") == 1.0


def test_find_pairs_sample_a() -> None:
    pairs = find_pairs(THREE_METAS)
    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.left.folder == "001-postpal-crosspost"
    assert pair.right.folder == "002-crosspost-tool"
    assert pair.score == 0.75
    assert pair.shared == ["crosspost", "makers", "scheduler"]


def test_find_pairs_empty_and_single() -> None:
    assert find_pairs([]) == []
    assert find_pairs([META_001]) == []


def test_find_pairs_skips_empty_tokens() -> None:
    pairs = find_pairs([META_001, META_002, EMPTY_TOKEN_META])
    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.left.folder == "001-postpal-crosspost"
    assert pair.right.folder == "002-crosspost-tool"
    assert EMPTY_TOKEN_META not in (pair.left, pair.right)


def test_find_pairs_high_threshold_drops_pair() -> None:
    assert find_pairs(THREE_METAS, threshold=0.8) == []


def test_find_pairs_orders_by_score() -> None:
    pairs = find_pairs([META_ORDER_4, META_ORDER_2, META_ORDER_1, META_ORDER_3])
    assert len(pairs) == 2
    assert pairs[0].score == 1.0
    assert pairs[0].left.folder == "001-a"
    assert pairs[0].right.folder == "002-b"
    assert pairs[1].score == 0.5
    assert pairs[1].left.folder == "003-c"
    assert pairs[1].right.folder == "004-d"


def test_render_similar_sample_a() -> None:
    assert render_similar(find_pairs(THREE_METAS)) == GOLDEN_SAMPLE_A


def test_render_similar_empty() -> None:
    assert render_similar([]) == GOLDEN_SAMPLE_B


def test_render_similar_multiple_pairs() -> None:
    pairs = find_pairs([META_ORDER_1, META_ORDER_2, META_ORDER_3, META_ORDER_4])
    output = render_similar(pairs)
    assert output.startswith(
        "# Similar ideas\n\n2 pairs above 0.4 similarity.\n\n| Score | A | B | Shared words |"
    )
    assert "| 1.00 | #001 one two three | #002 one two three | one, three, two |" in output
    assert "| 0.50 | #003 red blue green | #004 red blue yellow | blue, red |" in output


def test_similar_in_vault(tmp_path: Path) -> None:
    idea_one = tmp_path / "001-idea-one"
    idea_one.mkdir()
    (idea_one / "README.md").write_text(
        """\
---
title: Crosspost scheduler for indie makers
date: 2026-01-01
verdict: GO
score: 32
market_status: crowded
---

Details.
""",
        encoding="utf-8",
    )
    idea_two = tmp_path / "002-idea-two"
    idea_two.mkdir()
    (idea_two / "README.md").write_text(
        """\
---
title: Crosspost scheduler for makers
date: 2026-01-02
verdict: GO
score: 30
market_status: crowded
---

Details.
""",
        encoding="utf-8",
    )
    pairs = similar_in_vault(tmp_path)
    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.left.folder == "001-idea-one"
    assert pair.right.folder == "002-idea-two"
    assert pair.score == 0.75
    assert pair.shared == ["crosspost", "makers", "scheduler"]
