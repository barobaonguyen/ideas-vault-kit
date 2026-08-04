# Changelog

## v0.5.0 - 2026-08-04

- Added `ivault stats [--out FILE]`: a whole-vault summary - idea counts, average
  and median `/40`, verdict mix, an ASCII score-distribution histogram over four
  bands (`0-14` / `15-22` / `23-29` / `30-40`) and the market-status spread. New
  API: `stats.compute`, `stats.render_stats`, `stats.stats_for_vault`.
- Added `ivault validate [--out FILE]`: a structural linter for the vault. It
  reports missing `README.md` (`IV001`), a README without frontmatter (`IV002`),
  missing pillar files (`IV003`), an unknown `market_status` (`IV004`), a score
  outside `0-40` (`IV005`), a verdict that the scoring rules make impossible for
  its score (`IV006`) and duplicate idea numbers (`IV007`). Exits `1` when any
  issue is found, so it drops straight into a pre-commit hook or CI. New API:
  `validate.check_vault`, `validate.allowed_verdicts`, `validate.render_issues`.
- Added `ivault similar [--threshold N] [--out FILE]`: finds near-duplicate ideas
  by comparing title tokens with a Jaccard overlap - "have I already evaluated
  this?" before scoring idea number 40. Standard library only: no key, no
  network, no new dependency. New API: `similar.tokenize`, `similar.similarity`,
  `similar.find_pairs`, `similar.render_similar`, `similar.similar_in_vault`.
- Added tests for all three: golden-sample Markdown output (including the empty
  vault), the linter's seven issue codes, and end-to-end reads of a real vault.

## v0.4.0 - 2026-06-21

- Added `ivault compare <numbers...>`: a side-by-side comparison of two or more
  ideas (selected by folder number, `1` or `001`) — title, score `/40`, verdict,
  GO/KILL flag, market status and date as a Markdown table, attributes down the
  side and one column per idea.
- Added `ivault kill-list [--threshold N] [--out FILE]`: lists the ideas scoring
  below the kill threshold (default 15, the NO-GO band), worst first — the
  archive/pivot shortlist. New API: `index.select`, `index.kill_list`,
  `index.render_comparison`, `index.render_kill_list`.

## v0.3.0 - 2026-06-10

- Added `ivault export --format obsidian [--out DIR]`: writes one markdown note per idea with Dataview-compatible frontmatter, `[[wikilinks]]` between ideas that share a market status, and a generated `Ideas MOC.md` ranked by adjusted `/40`. Drops straight into an Obsidian vault, no plugin required.
- Added `ivault report --html FILE [--title TEXT]`: a self-contained HTML leaderboard (score bars + GO/KILL badges, ranked highest `/40` first, clickable headers). Pure string templating — no JS dependency, no network. A good artifact for a launch post.
- Added `ivault notion-sync`: an opt-in, bring-your-own-key Notion sync that upserts each idea as a database row keyed by the idea folder name (create or update). `requests` is an optional `[notion]` extra; with no `NOTION_API_KEY` + `NOTION_DB` it prints `set NOTION_API_KEY + NOTION_DB to enable` and adds no dependency to the core install.
- Added `.env.example` documenting the optional Gemini and Notion environment variables (placeholders only).
- Added tests for Obsidian export (wikilinks + frontmatter), the HTML report (valid HTML + key fields), and a fully mocked Notion sync (no live calls in CI).

## v0.2.0 - 2026-06-06

- Added `ivault score "idea" --suggest`: an opt-in, bring-your-own-key Gemini helper that suggests 0-10 scores plus a one-line rationale per pillar. You still edit the numbers. It degrades gracefully when `GEMINI_API_KEY` is unset and adds no LLM SDK dependency (stdlib only).
- Added `ivault export --format csv|json [--output FILE|-]`: dump every idea (scores + verdict + market status) from a vault to a file or stdout.
- Added `ivault rank`: a leaderboard of all ideas sorted by adjusted `/40` with a quick GO/KILL flag.
- Added an `ideas-vault` console-script alias for `ivault`.
- Added tests for export, rank, and a mocked Gemini suggestion path.

## v0.1.0 - 2026-05-28

- Added the 4-pillar idea scoring framework.
- Added `ivault new`, `ivault score`, `ivault index`, and `ivault list`.
- Added provider-agnostic LLM prompt mode.
- Added templates, calibration pillars, two worked examples, and package assets.
- Added CI for Python 3.11 and 3.12 on Ubuntu and Windows.

## Roadmap

- `ivault shortlist` for quick scoring many ideas into `_shortlists/`.
- PDF export of an idea report (HTML report shipped in v0.3).
- Bundled skill manifest for use inside the future `barobao-skills` pack.
- Weighted pillars.
