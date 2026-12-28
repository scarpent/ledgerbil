# Tests

```
uv run pytest                   # everything, with branch coverage
uv run pytest tests/test_util.py # one file
uv run pytest -k reconcile      # tests whose names match
```

Coverage must stay at 100% (branch).

## What the fixtures set up

These live in `conftest.py`; the first two apply to every test.

- **`sample_settings`**: settings come from a fresh copy of
  `sample/ledgerbil.toml`, never a real config, and the reconciler cache lives
  in `tmp_path`. Change what a test needs on it:
  `sample_settings.DATE_FORMAT = "%Y-%m-%d"`; `del` an attribute to test the
  default.
- **`clock`**: `util.today()` returns 2026/01/15. Set `clock.today` for another
  date, and assert literal dates rather than ones computed from today.
- **`ledger_file(text, name="journal.ledger")`**: writes dedented text to a
  file in `tmp_path` and returns its path.
- **`parse_cli(*argv)`**: parses a command line with the real parser and
  returns `(args, extras)`.
- **`golden(text)`**: compares long output with
  `golden/<test module>/<test name>.txt` beside the test. When output changes
  on purpose, run `uv run pytest --update-golden` and review the change with
  `git diff`.

## Tests that need ledger or git

Most tests run ledgerbil's own code only. A few run real external commands:

- `@pytest.mark.ledger`: the grid end-to-end tests run `ledger` against
  `ledgershell/files/grid-end-to-end.ldg` and compare the reports. A
  reconciler status test runs it on a small journal of its own.
- `@pytest.mark.git`: nothing here uses it yet; it's kept so `conftest.py`
  matches the private fork's.

When the command isn't on the `PATH`, those tests are skipped rather than
failing, so the suite still runs on a machine without ledger. Coverage then
drops below 100%: that's the sign something was skipped. `-rs` lists skips and
their reasons; `-m "not ledger"` runs only the self-contained tests, and
`-m ledger` only the ledger ones.

## Tests that only this repo has

The private fork shares most of these files. These are this repo's own:

- `test_legacy_switches.py`: the deprecated `-f -S -r -R -s -n` form.
- `test_entry_points.py`: `ledgerbil` and `python -m ledgerbil`.
- The `settings.py` stop check and `MIGRATING.md` tests in
  `test_settings_getter.py`.
- `scripts/test_convert_settings.py`, beside the converter script.

## Conventions

- Plain functions and fixtures, no `TestCase` classes. Output is checked with
  `capsys`, not by mocking `print`.
- Input data inline, written with `dedent` and only as big as the behavior
  needs. A shared file is only for a genuine end-to-end test.
- Short expected output inline, compared with `==`; long reports as golden
  files.
- Patch objects, not strings: `mock.patch.object(reconciler, "input")` or
  `monkeypatch.setattr(...)` on the module that uses the name. Passing a value
  in (like `today=`) beats patching.
- Tests that differ only in data are one parametrized test with readable
  `ids`.
- Every test should catch a realistic bug and say what broke when it fails;
  avoid tests that only pin internal call order.
