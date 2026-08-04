"""Structural linter for an idea vault."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ideas_vault.frontmatter import parse
from ideas_vault.index import _IDEA_DIR_RE, _idea_number
from ideas_vault.scoring import MARKET_MODIFIERS

PILLAR_FILES: tuple[str, ...] = (
    "01-feasibility.md",
    "02-competition.md",
    "03-scale-economics.md",
    "04-founder-fit.md",
    "05-verdict.md",
)


@dataclass(frozen=True)
class Issue:
    folder: str
    code: str
    message: str


def allowed_verdicts(score: int) -> tuple[str, ...]:
    """Verdicts that are arithmetically reachable for an adjusted ``score``.

    Below 15 the scoring rules always yield NO-GO and 15..29 always yields PIVOT.
    From 30 up, GO is the normal outcome and PIVOT stays legal because any pillar
    scoring 2 or lower downgrades the verdict.
    """
    if score < 15:
        return ("NO-GO",)
    if score < 30:
        return ("PIVOT",)
    return ("GO", "PIVOT")


def check_vault(vault: Path) -> list[Issue]:
    """Report structural problems across every idea folder in ``vault``."""
    if not vault.is_dir():
        return []

    issues: list[Issue] = []
    seen: dict[str, list[str]] = {}

    for child in sorted(vault.iterdir()):
        if not child.is_dir() or not _IDEA_DIR_RE.match(child.name):
            continue

        folder = child.name
        number = _idea_number(folder)
        if number:
            seen.setdefault(number, []).append(folder)

        readme = child / "README.md"
        if not readme.exists():
            issues.append(Issue(folder, "IV001", "missing README.md"))
        else:
            meta = parse(readme)
            if meta is None:
                issues.append(Issue(folder, "IV002", "README.md has no frontmatter"))
            else:
                if meta.market_status and meta.market_status not in MARKET_MODIFIERS:
                    issues.append(
                        Issue(folder, "IV004", f"unknown market_status: {meta.market_status}")
                    )
                if meta.score is not None and (meta.score < 0 or meta.score > 40):
                    issues.append(Issue(folder, "IV005", f"score {meta.score} is outside 0-40"))
                if meta.score is not None and 0 <= meta.score <= 40 and meta.verdict:
                    legal = allowed_verdicts(meta.score)
                    if meta.verdict not in legal:
                        expected = ", ".join(legal)
                        issues.append(
                            Issue(
                                folder,
                                "IV006",
                                f"verdict {meta.verdict} is impossible for score {meta.score}/40 (expected one of: {expected})",
                            )
                        )

        for filename in PILLAR_FILES:
            if not (child / filename).exists():
                issues.append(Issue(folder, "IV003", f"missing {filename}"))

    for number, folders in seen.items():
        if len(folders) < 2:
            continue
        for folder in folders:
            issues.append(Issue(folder, "IV007", f"duplicate idea number {number}"))

    issues.sort(key=lambda issue: (issue.folder, issue.code, issue.message))
    return issues


def render_issues(issues: list[Issue]) -> str:
    """Render ``issues`` as a Markdown validation report."""
    lines = ["# Vault validation"]
    if not issues:
        lines.append("")
        lines.append("No issues found.")
    else:
        count = "1 issue found." if len(issues) == 1 else f"{len(issues)} issues found."
        lines.extend(
            [
                "",
                count,
                "",
                "| Folder | Code | Issue |",
                "|---|---|---|",
            ]
        )
        for issue in issues:
            lines.append(f"| {issue.folder} | {issue.code} | {issue.message} |")

    return "\n".join(lines) + "\n"
