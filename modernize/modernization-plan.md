# ledgerbil (public) — modernization plan

> **Temporary.** This directory holds the working plans for the `modernize`
> branch. Delete it before merging to `main`.

Bring the public ledgerbil up to parity with the modernized private fork
(`../ledgerbil`, see its `docs/modernization-plan.md` and
`docs/modernize-tests-plan.md`): its tooling, layout, CLI and tests. **No new
features.** This plan ends at parity; there is no roadmap beyond it.

All the work happens on the `modernize` branch. The README and CONTRIBUTING
edits already on that branch are the user's; keep them (CONTRIBUTING.md stays).

## Out of scope (private-fork features that don't come over)

- `check` (checker), `commit` (committer), `lint`, `fmt` (investment
  formatter), the date guard, the tbr remover, title casing.
- `reconcile --bulk` (bulk reconcile, `-B/--bulk-reconcile`).
- The menu, helper-script ports, the `journal_file` / `schedule_file` /
  `investment_file` config roles where they only serve those features.
- Claude Code sandbox settings (`.claude/settings.json`): private-repo setup.
- Deferred items from the private plan: pyupgrade / type hints, CI.

## Starting point

- `ledgerbil/` package at the repo root, tests inside it
  (`ledgerbil/tests/`, `ledgerbil/ledgershell/tests/`); `main.py` dispatches
  `grid` / `inv` / `pass` / `port` and otherwise falls through to the flag
  interface (`-f -S -r -R -s -n`).
- pip-tools (`requirements.in` / `.txt`), black, isort, flake8 + plugins,
  `pytest.ini`, `.flake8`, `.isort.cfg`; Python 3.10 (`[tool.black]`).
- Docker: `Dockerfile`, `docker-compose.yml`, README sections.
- Settings: `ledgerbil/settings.py` (copied from `settings.py.example`, or a
  symlink to it), read through `settings_getter`.

---

## Phase 1 — tooling swap ✅ (2026-12-14)

Mirrors the private fork's Phase 0 (commits `ee45d59`, `e6495b1`, and the
later pre-commit hook `f574b2b`).

1. ✅ **uv** — `pyproject.toml` gains `[project]` (python-dateutil) and a `dev`
   dependency group (ipdb, ipython, pytest, pytest-cov, ruff); `uv.lock`
   replaces `requirements.in` / `requirements.txt`. `[tool.uv] package = false`
   until Phase 2 adds a build backend.
2. ✅ **ruff** — replaces black, isort, flake8 and its plugins
   (`E F W B A C4 COM I`, ignore `COM812`); line length 88.
3. ✅ **Consolidate config** into `pyproject.toml`; remove `.flake8`,
   `.isort.cfg`, `pytest.ini`.
4. ✅ **Python 3.13 floor** (tested on 3.14 too). `ast.Num` (removed in 3.14) →
   `ast.Constant` in `util._eval`.
5. ✅ **Drop Docker** — remove `Dockerfile`, `docker-compose.yml` and the README
   Docker sections; README's setup section describes uv instead.
6. ✅ **Format** — one `ruff format` commit (plus any lint fixes such as
   `zip(strict=)`), recorded in `.git-blame-ignore-revs`.
7. ✅ **Pre-commit hook** — `.githooks/pre-commit` runs `ruff check` and
   `ruff format --check`; enable with `git config core.hooksPath .githooks`.

Also formatted `settings.py.example`, so a copied `settings.py` passes ruff,
and the README now says to point `LEDGER_DIR` at `sample/` to try the
sample data (the Docker build used to do that). Suite: 768 passed, 100%
branch coverage on 3.13 and 3.14.

## Phase 2 — layout, entry point, CLI

Mirrors the private fork's Phase 1, items 5–7, without the features above.

1. **src layout + real entry point** — `ledgerbil/` → `src/ledgerbil/`;
   `main.py` → `src/ledgerbil/__main__.py`; `[project.scripts] ledgerbil`
   with the `uv_build` backend, so `uv run ledgerbil`, `python -m ledgerbil`
   and `uv tool install --editable .` work. Keep a root `main.py` shim so
   `python3 main.py` still works for existing users.
2. **argparse subcommands** — one parser from `__main__.get_parser()`:
   `reconcile` (with `--status`), `sort`, `schedule` (with `--next-date`),
   `grid`, `investments` (`inv`), `pass`, `portfolio` (`port`); a unified
   `--help`. Each module exposes `add_parser` / `run`.
   - **Keep the legacy flag form** (`-f -S -r -R -s -n`) working, exactly as
     today, for anyone scripting against it. In `--help` it's a group titled
     **"deprecated legacy switches"**. (The private fork later dropped it;
     we don't.)
3. **Settings / data seam** — the private fork replaced `settings.py` with a
   discovered `ledgerbil.toml` (`--config`, `$LEDGERBIL_CONFIG`, cwd and
   parents, `~/.config/ledgerbil/config.toml`) and `sample/ledgerbil.toml`.
   **Decision needed:** adopt it here, and if so, keep reading an existing
   `settings.py` as a fallback for current users? Whatever we choose, tests
   must run against sample settings and never read a real config.

## Phase 3 — test modernization

Mirrors the private fork's test plan (all six phases); see
[modernize-tests-plan.md](modernize-tests-plan.md).

## Phase 4 — bug fixes found during the private modernization

Fixes to existing behavior, not features. **Decide each one:**

- `grid` double counts a parent and child account that both have postings
  (private `f204131`).
- `settings_getter.find_config` `PermissionError` (only if Phase 2 adopts the
  toml config).

---

## Notes

- The user's real data never enters this repo or these sessions.
  `ledgerbil/settings.py` in the working copy is a symlink into a private
  directory that is off limits; run tests against a copy of the tree with
  `settings.py.example` in its place (until Phase 2/3 isolate settings in
  `conftest.py`).
