from __future__ import annotations

from pathlib import Path

from ideas_vault.validate import (
    PILLAR_FILES,
    Issue,
    allowed_verdicts,
    check_vault,
    render_issues,
)


def _readme(
    *,
    score: int | None = 32,
    verdict: str = "GO",
    market_status: str = "crowded",
) -> str:
    lines = [
        "---",
        "title: Idea",
        "date: 2026-01-01",
        f"verdict: {verdict}",
    ]
    if score is not None:
        lines.append(f"score: {score}")
    lines.extend(
        [
            f"market_status: {market_status}",
            "---",
            "# Idea",
            "",
        ]
    )
    return "\n".join(lines)


DEFAULT_README = _readme()


def _make_idea(
    vault: Path,
    name: str,
    *,
    readme_text: str | None = DEFAULT_README,
    pillars: tuple[str, ...] = PILLAR_FILES,
) -> Path:
    folder = vault / name
    folder.mkdir(parents=True, exist_ok=True)
    if readme_text is not None:
        (folder / "README.md").write_text(readme_text, encoding="utf-8")
    for pillar in pillars:
        (folder / pillar).write_text("", encoding="utf-8")
    return folder


def test_allowed_verdicts_boundaries() -> None:
    assert allowed_verdicts(3) == ("NO-GO",)
    assert allowed_verdicts(20) == ("PIVOT",)
    assert allowed_verdicts(35) == ("GO", "PIVOT")


def test_missing_vault_directory(tmp_path: Path) -> None:
    assert check_vault(tmp_path / "does-not-exist") == []


def test_valid_vault(tmp_path: Path) -> None:
    (tmp_path / "not-an-idea.md").write_text("", encoding="utf-8")
    (tmp_path / "_drafts").mkdir()
    (tmp_path / "_drafts" / "README.md").write_text(DEFAULT_README, encoding="utf-8")
    _make_idea(tmp_path, "001-first")
    _make_idea(tmp_path, "002-second")
    assert check_vault(tmp_path) == []


def test_missing_readme_still_checks_pillars(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-first", readme_text=None, pillars=())
    assert check_vault(tmp_path) == [
        Issue("001-first", "IV001", "missing README.md"),
        Issue("001-first", "IV003", "missing 01-feasibility.md"),
        Issue("001-first", "IV003", "missing 02-competition.md"),
        Issue("001-first", "IV003", "missing 03-scale-economics.md"),
        Issue("001-first", "IV003", "missing 04-founder-fit.md"),
        Issue("001-first", "IV003", "missing 05-verdict.md"),
    ]


def test_readme_without_frontmatter(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-first", readme_text="# Just a body\n")
    assert check_vault(tmp_path) == [Issue("001-first", "IV002", "README.md has no frontmatter")]


def test_missing_single_pillar(tmp_path: Path) -> None:
    pillars = tuple(p for p in PILLAR_FILES if p != "03-scale-economics.md")
    _make_idea(tmp_path, "001-first", pillars=pillars)
    assert check_vault(tmp_path) == [Issue("001-first", "IV003", "missing 03-scale-economics.md")]


def test_unknown_market_status(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-first", readme_text=_readme(market_status="nonsense"))
    assert check_vault(tmp_path) == [Issue("001-first", "IV004", "unknown market_status: nonsense")]


def test_score_outside_range(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-first", readme_text=_readme(score=55))
    assert check_vault(tmp_path) == [Issue("001-first", "IV005", "score 55 is outside 0-40")]


def test_impossible_verdict(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-bad", readme_text=_readme(score=12, verdict="GO"))
    _make_idea(tmp_path, "002-ok", readme_text=_readme(score=12, verdict="NO-GO"))
    assert check_vault(tmp_path) == [
        Issue(
            "001-bad",
            "IV006",
            "verdict GO is impossible for score 12/40 (expected one of: NO-GO)",
        )
    ]


def test_pivot_verdict_legal_for_high_score(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-first", readme_text=_readme(score=34, verdict="PIVOT"))
    assert check_vault(tmp_path) == []


def test_unscored_idea_with_empty_verdict(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-first", readme_text=_readme(score=None, verdict=""))
    assert check_vault(tmp_path) == []


def test_duplicate_idea_numbers(tmp_path: Path) -> None:
    _make_idea(tmp_path, "001-alpha")
    _make_idea(tmp_path, "001-beta")
    assert check_vault(tmp_path) == [
        Issue("001-alpha", "IV007", "duplicate idea number 001"),
        Issue("001-beta", "IV007", "duplicate idea number 001"),
    ]


def test_render_issues_empty() -> None:
    expected = "# Vault validation\n\nNo issues found.\n"
    assert render_issues([]) == expected


def test_render_issues_two() -> None:
    issues = [
        Issue("001-first", "IV003", "missing 05-verdict.md"),
        Issue(
            "002-second",
            "IV006",
            "verdict GO is impossible for score 12/40 (expected one of: NO-GO)",
        ),
    ]
    expected = (
        "# Vault validation\n"
        "\n"
        "2 issues found.\n"
        "\n"
        "| Folder | Code | Issue |\n"
        "|---|---|---|\n"
        "| 001-first | IV003 | missing 05-verdict.md |\n"
        "| 002-second | IV006 | verdict GO is impossible for score 12/40 (expected one of: NO-GO) |\n"
    )
    assert render_issues(issues) == expected


def test_render_issues_single() -> None:
    issues = [Issue("001-first", "IV003", "missing 05-verdict.md")]
    expected = (
        "# Vault validation\n"
        "\n"
        "1 issue found.\n"
        "\n"
        "| Folder | Code | Issue |\n"
        "|---|---|---|\n"
        "| 001-first | IV003 | missing 05-verdict.md |\n"
    )
    assert render_issues(issues) == expected
