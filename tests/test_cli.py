from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from ideas_vault.cli import cli
from ideas_vault.frontmatter import parse


def test_new_index_list_happy_path(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["new", "Test Idea", "--vault", str(tmp_path), "--date", "2026-05-28"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "001-test-idea" / "README.md").exists()

    result = runner.invoke(cli, ["index", "--vault", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "INDEX.md").exists()

    result = runner.invoke(cli, ["list", "--vault", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "Test Idea" in result.output


def test_score_non_interactive_prints_go() -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "score",
            "--feasibility",
            "8",
            "--competition",
            "7",
            "--scale",
            "8",
            "--founder-fit",
            "9",
            "--market",
            "crowded",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "GO 32/40" in result.output


def test_score_write_mutates_files_and_reindexes(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["new", "Test Idea", "--vault", str(tmp_path), "--date", "2026-05-28"])
    assert result.exit_code == 0, result.output
    folder = tmp_path / "001-test-idea"

    result = runner.invoke(
        cli,
        [
            "score",
            "--write",
            str(folder),
            "--reindex",
            "--feasibility",
            "8",
            "--competition",
            "7",
            "--scale",
            "8",
            "--founder-fit",
            "9",
            "--market",
            "validated",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "GO 34/40" in result.output
    assert "Regenerated" in result.output
    assert "**Adjusted total** | **34/40**" in (folder / "05-verdict.md").read_text(encoding="utf-8")
    meta = parse(folder / "README.md")
    assert meta is not None
    assert meta.verdict == "GO"
    assert meta.score == 34
    assert meta.market_status == "validated"
    assert "Test Idea" in (tmp_path / "INDEX.md").read_text(encoding="utf-8")


def test_bad_score_exits_nonzero() -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "score",
            "--feasibility",
            "11",
            "--competition",
            "7",
            "--scale",
            "8",
            "--founder-fit",
            "9",
            "--market",
            "crowded",
        ],
    )
    assert result.exit_code != 0


def _write_idea(vault: Path, folder: str, *, title: str, score: int, verdict: str) -> None:
    idea = vault / folder
    idea.mkdir(parents=True, exist_ok=True)
    (idea / "README.md").write_text(
        "\n".join(
            [
                "---",
                f"title: {title}",
                "date: 2026-01-01",
                f"verdict: {verdict}",
                f"score: {score}",
                "market_status: crowded",
                "---",
                f"# {title}",
                "",
            ]
        ),
        encoding="utf-8",
    )


def test_stats_command_prints_summary(tmp_path: Path) -> None:
    _write_idea(tmp_path, "001-alpha", title="Alpha", score=32, verdict="GO")
    _write_idea(tmp_path, "002-beta", title="Beta", score=11, verdict="NO-GO")

    runner = CliRunner()
    result = runner.invoke(cli, ["stats", "--vault", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "# Vault stats" in result.output
    assert "| Ideas | 2 |" in result.output
    assert "| Average score /40 | 21.5 |" in result.output


def test_stats_command_writes_file(tmp_path: Path) -> None:
    _write_idea(tmp_path, "001-alpha", title="Alpha", score=32, verdict="GO")
    out = tmp_path / "stats.md"

    runner = CliRunner()
    result = runner.invoke(cli, ["stats", "--vault", str(tmp_path), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert out.read_text(encoding="utf-8").startswith("# Vault stats")


def test_validate_command_clean_vault_exits_zero(tmp_path: Path) -> None:
    idea = tmp_path / "001-alpha"
    _write_idea(tmp_path, "001-alpha", title="Alpha", score=32, verdict="GO")
    for pillar in (
        "01-feasibility.md",
        "02-competition.md",
        "03-scale-economics.md",
        "04-founder-fit.md",
        "05-verdict.md",
    ):
        (idea / pillar).write_text("", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["validate", "--vault", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "No issues found." in result.output


def test_validate_command_exits_one_on_issues(tmp_path: Path) -> None:
    _write_idea(tmp_path, "001-alpha", title="Alpha", score=32, verdict="GO")

    runner = CliRunner()
    result = runner.invoke(cli, ["validate", "--vault", str(tmp_path)])
    assert result.exit_code == 1
    assert "missing 01-feasibility.md" in result.output


def test_validate_command_writes_file(tmp_path: Path) -> None:
    _write_idea(tmp_path, "001-alpha", title="Alpha", score=32, verdict="GO")
    out = tmp_path / "validation.md"

    runner = CliRunner()
    result = runner.invoke(cli, ["validate", "--vault", str(tmp_path), "--out", str(out)])
    assert result.exit_code == 1
    assert "IV003" in out.read_text(encoding="utf-8")


def test_similar_command_finds_pair(tmp_path: Path) -> None:
    _write_idea(tmp_path, "001-alpha", title="Crosspost scheduler for indie makers", score=32, verdict="GO")
    _write_idea(tmp_path, "002-beta", title="Crosspost scheduler for makers", score=30, verdict="GO")

    runner = CliRunner()
    result = runner.invoke(cli, ["similar", "--vault", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "1 pair above 0.4 similarity." in result.output
    assert "crosspost, makers, scheduler" in result.output


def test_similar_command_threshold_and_out(tmp_path: Path) -> None:
    _write_idea(tmp_path, "001-alpha", title="Crosspost scheduler for indie makers", score=32, verdict="GO")
    _write_idea(tmp_path, "002-beta", title="Crosspost scheduler for makers", score=30, verdict="GO")
    out = tmp_path / "similar.md"

    runner = CliRunner()
    result = runner.invoke(
        cli, ["similar", "--vault", str(tmp_path), "--threshold", "0.9", "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert "No pairs above 0.9 similarity." in out.read_text(encoding="utf-8")


def test_similar_command_rejects_bad_threshold(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["similar", "--vault", str(tmp_path), "--threshold", "1.5"])
    assert result.exit_code != 0
