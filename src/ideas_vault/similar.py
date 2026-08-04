"""Offline near-duplicate detection over idea titles."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ideas_vault.frontmatter import IdeaMeta
from ideas_vault.index import _idea_number, collect

STOPWORDS: frozenset[str] = frozenset(
    {"a", "an", "and", "for", "in", "of", "on", "the", "to", "with"}
)

DEFAULT_THRESHOLD = 0.4


def tokenize(title: str) -> set[str]:
    """Return the non-stopword alphanumeric tokens in ``title``."""
    return {
        piece
        for piece in re.split(r"[^a-z0-9]+", title.lower())
        if piece and piece not in STOPWORDS
    }


def similarity(left: str, right: str) -> float:
    """Return the Jaccard similarity between the token sets of two titles."""
    left_tokens = tokenize(left)
    right_tokens = tokenize(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return round(len(left_tokens & right_tokens) / len(left_tokens | right_tokens), 2)


@dataclass(frozen=True)
class SimilarPair:
    left: IdeaMeta
    right: IdeaMeta
    score: float
    shared: list[str]


def find_pairs(metas: list[IdeaMeta], threshold: float = DEFAULT_THRESHOLD) -> list[SimilarPair]:
    """Return unordered idea pairs whose title similarity is at least ``threshold``."""
    token_sets = [tokenize(meta.title) for meta in metas]
    pairs: list[SimilarPair] = []
    count = len(metas)
    for i in range(count):
        for j in range(i + 1, count):
            left_tokens = token_sets[i]
            right_tokens = token_sets[j]
            if not left_tokens or not right_tokens:
                continue
            score = similarity(metas[i].title, metas[j].title)
            if score < threshold:
                continue
            if metas[i].folder <= metas[j].folder:
                left, right = metas[i], metas[j]
            else:
                left, right = metas[j], metas[i]
            pairs.append(
                SimilarPair(
                    left=left,
                    right=right,
                    score=score,
                    shared=sorted(left_tokens & right_tokens),
                )
            )
    pairs.sort(key=lambda pair: (-pair.score, pair.left.folder, pair.right.folder))
    return pairs


def render_similar(pairs: list[SimilarPair], threshold: float = DEFAULT_THRESHOLD) -> str:
    """Render ``pairs`` as a Markdown report."""
    lines: list[str] = ["# Similar ideas", ""]
    label = f"{threshold:g}"
    if not pairs:
        lines.append(f"No pairs above {label} similarity.")
    else:
        total = len(pairs)
        if total == 1:
            lines.append(f"1 pair above {label} similarity.")
        else:
            lines.append(f"{total} pairs above {label} similarity.")
        lines.append("")
        lines.append("| Score | A | B | Shared words |")
        lines.append("|---:|---|---|---|")
        for pair in pairs:
            left = f"#{_idea_number(pair.left.folder)} {pair.left.title}"
            right = f"#{_idea_number(pair.right.folder)} {pair.right.title}"
            shared = ", ".join(pair.shared)
            lines.append(f"| {pair.score:.2f} | {left} | {right} | {shared} |")
    return "\n".join(lines) + "\n"


def similar_in_vault(vault: Path, threshold: float = DEFAULT_THRESHOLD) -> list[SimilarPair]:
    """Find similar idea pairs inside the vault directory ``vault``."""
    return find_pairs(collect(vault), threshold)
