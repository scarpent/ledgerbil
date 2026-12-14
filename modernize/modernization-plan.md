# ledgerbil (public) — modernization plan

> **Temporary.** This directory holds the working plans for the `modernize`
> branch. Delete it before merging to `main`.

Bring the public ledgerbil up to parity with the modernized private fork
(cloned at `~/src/ledgerbil2`; see its `docs/modernization-plan.md` and
`docs/modernize-tests-plan.md`): its tooling, layout, CLI and tests. **No new
features.** This plan ends at parity; there is no roadmap beyond it.

**Keep the two repos similar, so later bug fixes and other changes port
from private to public with little work.** For each item, read the private
commit(s) it names (`git -C ~/src/ledgerbil2 show <sha>`) and match their
file layout, names, and code where the feature set allows. Where public
must differ (the legacy flag form, the settings.py stop
check and `MIGRATING.md`, `scripts/convert_settings.py`), keep the
difference in its own file or block when possible, so that shared files
stay identical except for private-only features. Note each deliberate
difference here.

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

## Phase 2 — layout, entry point, CLI, settings ✅ (2026-12-14)

Mirrors the private fork's Phase 1, items 5–7, without the features above.

1. ✅ **src layout + real entry point** (2026-12-14, from private
   `1158efc`) — `ledgerbil/` → `src/ledgerbil/`;
   `main.py` → `src/ledgerbil/__main__.py`; `[project.scripts] ledgerbil`
   with the `uv_build` backend, so `uv run ledgerbil` and
   `python -m ledgerbil` work. (A root `main.py` shim was kept at first,
   then removed as private did in `8e5bb3a`; see below.)
   - **Watch:** a user's untracked `ledgerbil/settings.py` stays at the old
     path when the package moves. Point `LEGACY_SETTINGS_FILE` at the repo
     root's `ledgerbil/settings.py`, not `src/ledgerbil/settings.py`, so the
     stop check still finds it, and fix `MIGRATING_DOC` (it's derived from
     `LEGACY_SETTINGS_FILE`). `scripts/convert_settings.py` doesn't import
     ledgerbil and computes its own default path, so it needs no change.
   - Done as in private: `[project.scripts]`, `uv_build>=0.13,<0.14`,
     `testpaths`, `--cov ledgerbil` (plus `--cov scripts` here), help and
     README show `ledgerbil` instead of `ledgerbil/main.py`, the same
     `__main__.py` (except the exit code fix from Phase 2 item 3) and the
     same `test_main.py`.
   - Removed the root `main.py` shim after Phase 3 (2026-12-14), as
     private did in `8e5bb3a`. It only kept `python3 main.py` working, and
     only with a Python that has the dependencies (the clone's `.venv`,
     where `ledgerbil` already works); every user has to `uv sync` and
     follow `MIGRATING.md` anyway, which now says to use `ledgerbil` in
     place of `main.py`. The legacy switches stay: script arguments are
     harder to change than a command name. `tests/test_entry_points.py`
     checks `ledgerbil` and `python -m ledgerbil`.
   - Deliberate differences: `settings_getter.REPO_DIR` points the stop check at the
     repo root's `ledgerbil/settings.py`, where git leaves an old one.
     `MIGRATING.md` step 4 says to remove the leftover root `ledgerbil/`.
   - Don't `uv tool install` the public repo on a machine that has the
     private one installed: both are a `ledgerbil` command from a
     `ledgerbil` package, and the second install replaces the first.
     `uv run` inside each repo is fine (separate `.venv`s).
2. ✅ **argparse subcommands** (2026-12-14, from private `638da48`,
   `3df6c2f`, `e2e34a9`, `35951ca`) — one parser from
   `__main__.get_parser()`: `reconcile` (with `-s/--status`), `sort`,
   `schedule` (with `-n/--next-date`), `grid`, `investments` (`inv`),
   `pass`, `portfolio` (`port`); a unified `--help` and a global
   `--config PATH` (ahead of `$LEDGERBIL_CONFIG`). Each module exposes
   `add_parser` / `run`. `reconcile` / `sort` / `schedule` default `-f`
   to `journal_file` and `SCHEDULE_FILE` to `schedule_file`.
   - **Keep the legacy flag form** (`-f -S -r -R -s -n`) working, exactly as
     today (no config file defaults), for anyone scripting against it. In
     `--help` it's a group titled **"deprecated legacy switches"**. (The
     private fork later dropped it in `416b30c`; we don't.)
   - Done by taking private's files at `35951ca` (`__main__.py`,
     `ledgerbil.py`, `grid.py`, `investments.py`, `passthrough.py`,
     `portfolio.py`, `test_main.py`, `test_grid.py`) and removing bulk
     reconcile. Those files now differ from private's `35951ca` only by
     bulk reconcile and the legacy group's title. `settings_getter` gained
     private's `use_config`; the `require_setting` no-config message also
     lists `--config`.
   - Checked: every legacy-switch run from the test plan's 1e list gives
     output identical to before the change (sample config), and the
     subcommand forms match them.
   - `MIGRATING.md` has a Commands section: old switches → subcommands,
     the `-s`/`-S` meanings that differ, and the file defaults.
3. ✅ **Settings / data seam** (2026-12-14) — `ledgerbil.toml`, found via
   `$LEDGERBIL_CONFIG`, cwd and parents, `~/.config/ledgerbil/config.toml`;
   `sample/ledgerbil.toml` (with `journal_file` / `schedule_file`) replaces
   `settings.py.example`; a root `conftest.py` runs every test against the
   sample config (private `d7be571`, `05e849b`).
   - Decided: **no runtime fallback** to `settings.py`. If ledgerbil finds
     one (or a broken symlink) and no `ledgerbil.toml`, it stops and points
     to `MIGRATING.md`.
   - Decided (after the first manual migration test): **migration is a
     doc, not a command.** Few people use the public repo, so the upgrade
     is mostly manual: root `MIGRATING.md` (warning first, then five steps:
     update with uv, create the toml, link it from `~/.config`, remove
     `ledgerbil/settings.py`, check), linked from the README. The converter
     is an optional standalone script, `scripts/convert_settings.py`
     (`LEDGER_COMMAND` → `ledger_args`, paths relative to `ledger_dir`), not
     a subcommand; it's the only code that reads `settings.py`. When no
     config is found, `require_setting` lists where ledgerbil looked and
     points to `MIGRATING.md`; when a config is found, it names the file.
     The first test showed why: the converter said to remove the symlink's
     target, the dangling link then hid the stop check, and the generic
     "not configured" message didn't say the toml wasn't found.
   - `main.py` now passes on the other commands' exit codes.

## Phase 3 — test modernization ✅ (2026-12-14)

Mirrors the private fork's test plan (all six phases); see
[modernize-tests-plan.md](modernize-tests-plan.md). Done by replaying
private's test commits (`d7597f1` … `e274d2b`) one for one, so the two
histories line up; each commit names the private commit it came from.

## Phase 4 — bug fixes found during the private modernization

Fixes to existing behavior, not features.

- ✅ `grid` double counts a parent and child account that both have postings
  (private `f204131`, 2026-12-14).
- `settings_getter.find_config` `PermissionError` when
  `~/.config/ledgerbil/config.toml` can't be read: not fixed in the private
  fork yet either; port the fix if it gets one.

---

## Notes

- The user's real data never enters this repo or these sessions. On the
  user's machine, `~/.config/ledgerbil/config.toml` links to their real
  ledger, and the toml search reaches it from anywhere without a nearer
  `ledgerbil.toml`, including the repo root. **Every manual run sets
  `LEDGERBIL_CONFIG` to `sample/ledgerbil.toml`** (or runs in a copy with
  `XDG_CONFIG_HOME` pointed at an empty directory). Tests are safe:
  `conftest.py` pins the sample config.
- The suite skips the tests that need `ledger` when it isn't installed
  (780 passed, 24 skipped without it), so the repo can be checked on a
  machine without ledger. Tested on Python 3.13, 3.14 and 3.15.
