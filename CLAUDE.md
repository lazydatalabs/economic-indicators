# CLAUDE.md

Guidance for Claude Code (and any AI assistant) working in this repository.

## What this project is

`finlit` is an open-source, **learning-first** Python toolkit that turns a public
company's SEC filings into a *narrated* financial statement: every P&L line gets
a plain-English definition, the basic ratios are computed and explained, and the
data exports as tidy CSVs for Tableau.

The audience is a person **learning finance**, so clarity beats cleverness
everywhere. If a choice trades readability for performance, choose readability
and leave a comment.

## Hard rules

- **Zero third-party runtime dependencies.** Standard library only. `pytest` is
  the sole dev dependency. Do not add `requests`, `pandas`, etc. to
  `dependencies` — the point is that a learner can read every line.
- **No network in tests.** Tests use the fixture in `tests/fixtures/`. Never call
  EDGAR from a test.
- **Every statement line carries a definition.** New line items go in
  `concepts.py` with a plain-English `definition`. Don't add a number the tool
  can't explain.
- **SEC etiquette.** All EDGAR requests send a `User-Agent` (see
  `FINLIT_USER_AGENT`). Don't hammer the API.

## Layout

| Module | Job |
| --- | --- |
| `src/finlit/edgar.py` | Talk to EDGAR: ticker → CIK → `companyfacts` blob. |
| `src/finlit/concepts.py` | Curated vocabulary: XBRL tags + definitions. |
| `src/finlit/statements.py` | Normalize XBRL → tidy N-quarter P&L. |
| `src/finlit/ratios.py` | Liquidity ratios with formulas + readings. |
| `src/finlit/export.py` | Tidy/long CSV output for Tableau. |
| `src/finlit/cli.py` | The `finlit` command line. |

## Common commands

```bash
pip install -e ".[dev]"          # install with dev deps
pytest -q                        # run the offline test suite
export FINLIT_USER_AGENT="name email@example.com"
python -m finlit.cli describe APD   # run without installing the console script
finlit describe APD              # after install: annotated P&L + ratios
finlit export APD --out ./data   # CSVs for Tableau
```

## Conventions

- Python ≥ 3.9, standard library only.
- Prefer small pure functions; keep I/O (network, file, print) at the edges
  (`edgar.py`, `export.py`, `cli.py`).
- New XBRL concepts: list candidate tags **best-first** — filers disagree on tags.
- When you add a feature, add an offline test for it and update `MILESTONES.md`.

## Roadmap

See `PLAN.md` for architecture/approach and `MILESTONES.md` for the sequenced
roadmap. The north star: grow from single-company statement reading into a
market-mapping research tool (players → consumers → gaps → trajectories).
