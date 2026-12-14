# Test modernization plan (public)

> **Temporary.** Delete with the rest of `modernize/` before merging.

Companion to [modernization-plan.md](modernization-plan.md) (its Phase 3).
Follows the private fork's `docs/modernize-tests-plan.md`, applied only to the
tests that exist here (no checker, committer, linter, tbr or bulk-reconcile
tests).

## Ground rules

- Incremental: one file or one pattern per commit; the suite stays green and
  branch coverage stays at 100% after each commit.
- Tests are documentation: input, action and expected result readable in the
  test.
- Coverage is a gate, not a goal.

## Conventions (target)

1. Plain functions + fixtures; no `TestCase` classes. `capsys`, `monkeypatch`,
   `tmp_path`.
2. Inline ledger data with `dedent`, as small as the behavior needs.
3. Short expected output inline; long reports as golden files.
4. Patch objects (`monkeypatch.setattr` / `mock.patch.object`), not strings.
5. One settings fixture based on the sample settings; no ad-hoc
   `MockSettings` classes outside the settings loader's own tests.
6. Fixed clock: `util.today()` is the one clock seam; tests pin it.
7. Commands tested through `__main__.main([...])`; pure functions directly.
8. `ledger` / `git` markers with one shared skip condition.
9. Every test earns its keep; data-only variants are parametrized with `ids`.

## Phases

1. **Groundwork** — `conftest.py` fixtures (`ledger_file`, `parse_cli`),
   markers, option-parsing tests collapsed into tables, dead fixture files and
   `filetester` constants removed, `tests/README.md` rewritten.
2. **Golden files** — a `golden` fixture with `--update-golden`, replacing
   `OutputFileTester` / `*.out_expected`; a `reconciler_input` fixture
   replacing `MockInput`.
3. **Inline the shared ledgers** — `tests/files/` down to a round-trip ledger.
4. **Clock seam** — `util.today()` plus an autouse `clock` fixture; literal
   dates in assertions.
5. **Convert the old-style files** — ledgerbil, ledgerfile, scheduler,
   schedulefile, schedulething, ledgerthing, reconciler, portfolio, grid and
   the rest; `capsys` instead of mocking `print`; drop `helpers.py` and
   `filetester.py`.
6. **Layout** — tests move out of the package to a top-level `tests/`
   (`tests/ledgershell/`), absolute imports.

The legacy flag form must keep its own tests through all of this.
