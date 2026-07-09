# Contributing to finlit

Thanks for your interest! `finlit` is a **learning-first** finance toolkit — the
top priority is that a person learning finance can read every line and follow how
a filing becomes an insight. Please keep that in mind in any change.

## Ground rules (please read before a PR)

- **Zero third-party runtime dependencies.** Standard library only. `pytest` is
  the sole dev dependency. Don't add `requests`, `pandas`, etc. to the runtime.
- **No network in tests.** Tests use the fixture in `tests/fixtures/`. Never call
  SEC EDGAR from a test.
- **Every statement line carries a definition.** New line items go in
  `src/finlit/concepts.py` with a plain-English `definition`.
- **Be a good SEC citizen.** EDGAR requests must send a `User-Agent`
  (`FINLIT_USER_AGENT`). Don't hammer the API.
- **Never commit secrets or personal contacts.** Put your SEC contact in a
  gitignored `.env` (see `.env.example`), not in code.

## Getting set up

```bash
git clone https://github.com/lazydatalabs/economic-indicators
cd economic-indicators
pip install -e ".[dev]"
cp .env.example .env        # add your name + email for the SEC User-Agent
pytest -q                   # should be all green, offline
```

## Making a change

1. Branch off `main`.
2. Make the change. Prefer small pure functions; keep I/O (network, file, print)
   at the edges (`edgar.py`, `export.py`, `cli.py`).
3. **Add an offline test** for it in `tests/`.
4. If you added a feature, tick/adjust `MILESTONES.md`.
5. Run `pytest -q` — keep it green.
6. Open a PR with a clear description of *what* and *why*. CI runs the test suite
   on Python 3.9 / 3.11 / 3.12.

## Adding a new statement line or ratio

- **Line item:** add a `Concept` to `src/finlit/concepts.py` with candidate XBRL
  tags listed **best-first** (filers disagree on tags) and a plain-English
  definition. Add a test asserting it resolves against the fixture.
- **Ratio:** add it in `src/finlit/ratios.py` with its formula, definition, and a
  `reading()` that explains the number in words. Add a test for the math.

## Questions

Open an issue — happy to help. Good-faith beginner questions are welcome; this is
a learning project.
