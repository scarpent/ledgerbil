# Testing

```
uv run pytest
```

Tests run against `sample/ledgerbil.toml` (see the autouse `sample_settings`
fixture in the top-level `conftest.py`), never a real config. Coverage must
stay at 100% (branch).

The clock is pinned too: `util.today()` returns 2026/01/15 in tests unless a
test sets `clock.today` (the autouse `clock` fixture).

Long expected output lives in `golden/<test module>/<test name>.txt` files
beside the tests (the `golden` fixture). When output changes on purpose, run
`uv run pytest --update-golden` and review the result with `git diff`.

Tests marked `ledger` or `git` run those commands and are skipped if the
command isn't installed.

The older tests are being converted to current pytest style a file at a time;
see [modernize/modernize-tests-plan.md](../../../modernize/modernize-tests-plan.md) for
the conventions new and converted tests follow.
