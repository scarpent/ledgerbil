# Manual migration test plan

> **Temporary.** Delete with the rest of `modernize/` before merging.

Walk through what an existing user of the public ledgerbil goes through when
`main` gains the `modernize` work. Do it on a clean machine: no ledgerbil, and
ideally no ledger at first. Record each step's output in a notes file so the
"before" and "after" can be diffed.

This covers the branch as it stands after Phase 2 items 1 and 3 (src
layout and the `ledgerbil` command; the settings move, with migration as a
doc: `MIGRATING.md`) and the grid fix. Rerun it when Phase 2 is done, and
add the subcommands and the deprecated legacy switches (section 5).

## 0. Prerequisites

- git, and [uv](https://docs.astral.sh/uv/) (it supplies Python; nothing
  else needs to be installed for Python).
- Push the `modernize` branch first, so the clean machine can fetch it.
- Confirm that nothing from another ledgerbil setup is around:

  ```
  ls ~/.config/ledgerbil          # should not exist
  echo "$LEDGERBIL_CONFIG"        # should be empty
  ls ~/.ledgerbil_reconciler_cache  # should not exist
  which ledger ledgerbil          # neither yet
  ```

Paths below: the clone is `~/ledgerbil`; the live data folder is
`~/ledger-live`. Use others if you like, but keep the live data outside the
clone.

## 1. The old way, on `main`

### 1a. Install

```
git clone https://github.com/scarpent/ledgerbil.git ~/ledgerbil
cd ~/ledgerbil
git switch main
uv venv -p 3.13 .venv
uv pip install -p .venv -r requirements.txt
source .venv/bin/activate
```

(`main` predates uv, so the venv is made by hand from `requirements.txt`.
Python 3.13 is the newest version whose pinned packages are known to work
with it.)

### 1b. Live data and custom settings

```
mkdir ~/ledger-live
cp sample/* sample/.reconciler_cache ~/ledger-live/
cp ledgerbil/settings.py.example ~/ledger-live/settings.py
```

Edit `~/ledger-live/settings.py` so it differs from the example in ways the
converter has to carry over:

- `LEDGER_DIR = os.path.join(os.path.expanduser("~"), "ledger-live")`
- `RECONCILER_CACHE_FILE`: leave it as `os.path.join(LEDGER_DIR, ".reconciler_cache")`
- `LEDGER_COMMAND`: drop `"--pedantic"` (or change `"120"` to `"100"`)
- `INVESTMENT_DEFAULT_ACCOUNTS = "401k or ira"` (so `inv` leaves out the
  sample's mutual fund)
- `NETWORTH_ACCOUNTS = "(^assets ^liabilities and not home)"`
- add an alias: `r"^x:": "expenses:"` in `ACCOUNT_ALIASES` (aliases only
  affect `-R`, which expands cached account names; this one just has to
  survive the conversion)

Link it in, the way the old README describes:

```
ln -s ~/ledger-live/settings.py ledgerbil/settings.py
```

### 1c. Tests without ledger

```
pytest
```

Expected: most tests pass. The grid end-to-end tests are skipped because
ledger isn't installed. Other failures are possible, because `main` expects
`settings.py` to be a copy of the example, and this one has custom settings.
Note what fails and why; it's a baseline, not a bug to fix.

### 1d. Install ledger, run tests again

Install ledger (`brew install ledger`, `apt install ledger`, ...), then:

```
pytest
```

Expected: the grid end-to-end tests run now. If something fails, check
whether it fails with the plain example too (`rm ledgerbil/settings.py; cp
ledgerbil/settings.py.example ledgerbil/settings.py`, rerun, then restore the
symlink). Only failures with the example are real problems.

### 1e. Baseline outputs

Run each command and save its output (`> ~/before-<name>.txt 2>&1`):

```
python main.py --help
python main.py grid expenses --depth 1
python main.py grid --net-worth
python main.py inv
python main.py port
python main.py pass bal ^assets --depth 2
python main.py -f ~/ledger-live/journal.ledger -s ~/ledger-live/schedule.ldg -n
python main.py -R
```

Commands that change files: copy the journal first and run them on the copy.

```
cp ~/ledger-live/journal.ledger /tmp/sort-test.ledger
python main.py -f /tmp/sort-test.ledger -S
python main.py -f ~/ledger-live/journal.ledger -r cash   # list, then quit
```

Check that the custom settings take effect: `inv` shows no `mutual`
account, and the ledger output's column width follows your
`LEDGER_COMMAND`.

## 2. Switch to `modernize`

```
deactivate
git fetch origin
git switch modernize
rm -rf .venv
uv sync
```

Check:

- `ledgerbil/settings.py` (the symlink) is still there, at the root, though
  the package is now in `src/ledgerbil/`: it's untracked, so switching
  branches leaves it (and any `__pycache__`) alone. `git status` stays
  clean.
- `uv run ledgerbil --help`, `uv run python -m ledgerbil --help` and
  `uv run main.py --help` all show `usage: ledgerbil ...`. With `.venv`
  activated, plain `ledgerbil` works too.
- `requirements.txt`, `Dockerfile`, `settings.py.example` are gone;
  `uv.lock` and `sample/ledgerbil.toml` are new.

From here on, follow [MIGRATING.md](../MIGRATING.md) the way a user would
(its step 1 is the switch above). The sections below say what to check
along the way, and also try the steps in the wrong order, because that's
what the first run of this test did.

### 2a. Old settings are refused

```
uv run main.py inv
```

Expected: no report. A message that settings have moved from
`.../ledgerbil/settings.py` to `ledgerbil.toml`, the full path to
`MIGRATING.md`, and exit code 1 (`echo $?`). Any command that reads
settings does the same, e.g. `uv run main.py -R`.

### 2b. Convert (MIGRATING.md step 2)

```
uv run scripts/convert_settings.py         # prints the toml
uv run scripts/convert_settings.py -o ~/ledger-live/ledgerbil.toml
cat ~/ledger-live/ledgerbil.toml
```

The `-o` run says to see `MIGRATING.md`, and does not say to remove a
file. Check the file against your `settings.py`:

- no `ledger_dir` (the file sits in the ledger directory, its default)
- `prices_file`, `portfolio_file`, `reconciler_cache_file` relative
- `ledger_args` is `LEDGER_COMMAND` without `"ledger"` and without
  `--price-db <prices file>`; your custom changes are there
- your custom `investment_default_accounts`, `networth_accounts` and the
  `[account_aliases]` table, including `"^x:"`
- commented `journal_file` / `schedule_file` lines at the end

Running the `-o` command again refuses to overwrite the file.

Also write one by hand from MIGRATING.md's table (to a scratch path, e.g.
`/tmp/by-hand.toml`), and check that it loads the same:
`LEDGERBIL_CONFIG=/tmp/by-hand.toml uv run main.py inv` matches the
`before` output. (Paths in it are relative to `/tmp` unless you set
`ledger_dir = "~/ledger-live"`.)

### 2c. The wrong order: remove the target first, from the clone

Before MIGRATING.md step 3, in `~/ledgerbil`:

```
mv ~/ledger-live/settings.py ~/settings.py.bak   # the symlink now dangles
uv run main.py inv
```

Expected: the 2a message again; the broken symlink still counts.

```
rm ledgerbil/settings.py
uv run main.py inv
```

Expected: `LEDGER_FILES is not configured: no ledgerbil.toml found`,
then the places ledgerbil looked (`$LEDGERBIL_CONFIG (not set)`,
`ledgerbil.toml in .../ledgerbil or a parent directory`,
`~/.config/ledgerbil/config.toml`) and the path to `MIGRATING.md`.

```
uv run main.py -f ~/ledger-live/journal.ledger -r cash   # then quit
```

Expected: it runs, on `~/.ledgerbil_reconciler_cache`, not
`~/ledger-live/.reconciler_cache`: the case MIGRATING.md's warning
describes. Put things back:

```
mv ~/settings.py.bak ~/ledger-live/settings.py
ln -s ~/ledger-live/settings.py ledgerbil/settings.py
rm -f ~/.ledgerbil_reconciler_cache
```

### 2d. Find the config (MIGRATING.md steps 3 and 4)

```
cd ~/ledger-live
uv run --project ~/ledgerbil ~/ledgerbil/main.py inv
```

Expected: the report, found through `./ledgerbil.toml`, while the old
`settings.py` symlink still exists (a toml wins). Now from another folder:

```
cd ~
uv run --project ~/ledgerbil ~/ledgerbil/main.py inv     # the 2a message again
LEDGERBIL_CONFIG=~/ledger-live/ledgerbil.toml uv run --project ~/ledgerbil ~/ledgerbil/main.py inv
mkdir -p ~/.config/ledgerbil
ln -s ~/ledger-live/ledgerbil.toml ~/.config/ledgerbil/config.toml
uv run --project ~/ledgerbil ~/ledgerbil/main.py inv     # works from anywhere
```

Then MIGRATING.md step 4:

```
rm ~/ledgerbil/ledgerbil/settings.py
ls -A ~/ledgerbil/ledgerbil     # only __pycache__ folders
rm -r ~/ledgerbil/ledgerbil
```

Then step 5 (`uv run ledgerbil pass bal --depth 1` from the clone) works.
To see the other error, comment out `ledger_files` in the toml: `pass`
says `LEDGER_FILES is not set in .../ledger-live/ledgerbil.toml`. Put it
back.

### 2e. Compare outputs

Rerun every command from 1e (`uv run main.py ...` in `~/ledgerbil`), save
them as `~/after-<name>.txt`, and diff each pair. Expected differences:

- `grid expenses`: 2019 is `$50.00`, not `$80.00`, and the "Differing
  total" warning is gone (the grid double-count fix). Totals change to
  match.
- `--help`: mentions `sample/ledgerbil.toml`. (`convert-settings` is not
  a command; the converter is `scripts/convert_settings.py`.)
- `-R` and the reconciler: same results. They use the cache at
  `reconciler_cache_file`, which still points at `~/ledger-live/.reconciler_cache`.

Anything else that differs is a bug.

## 3. Tests on `modernize`

```
cd ~/ledgerbil
uv run pytest
```

Expected: all pass with 100% coverage. Tests use `sample/ledgerbil.toml` no
matter what's in `~/.config/ledgerbil`, `LEDGERBIL_CONFIG` or
`ledgerbil/settings.py`. Try it with each of those set up, and check that
`~/ledger-live` is untouched afterwards (`git status` there if it's a repo,
or compare file times).

Without ledger (uninstall it, or hide it with `PATH`; the venv's pytest
doesn't need anything else on the `PATH`):

```
PATH=/usr/bin:/bin .venv/bin/pytest
```

Expected: about two dozen tests skipped, none failing. Commands that need
ledger (`inv`, `grid`, `pass`, `-R`) fail without it; note how. That's
unchanged from `main`, but worth seeing.

Also on the branch:

```
uv run ruff check . && uv run ruff format --check .
git config core.hooksPath .githooks       # then a trivial commit runs the hook
```

## 4. A new user, no settings.py

In a fresh clone (the sample's own `ledgerbil.toml` is found first from
`sample/`, even with `~/.config/ledgerbil` set up):

```
cd ~/ledgerbil/sample
uv run --project ~/ledgerbil ~/ledgerbil/main.py inv
```

Expected: the sample report, found through `sample/ledgerbil.toml`. Then
follow the README's `ledgerbil.toml` section from scratch: copy the sample
toml next to a journal, edit it, run from there.

## 5. Subcommands (Phase 2 item 2)

- `uv run ledgerbil --help`: the commands listed, plus a group titled
  "deprecated legacy switches" with `-f -S -r -R -s -n`.
- Every command from 1e, run with the old switches: output identical to the
  `before` files (besides the expected differences above). This is 2e.
- The same through the subcommands, following MIGRATING.md's Commands
  table (`sort -f`, `reconcile cash -f`, `reconcile --status`, `schedule
  ... --next-date`, `schedule ... -f`): output identical to the old
  switches'.
- Uncomment `journal_file` / `schedule_file` in
  `~/ledger-live/ledgerbil.toml`. Then `uv run ledgerbil schedule -n` and
  `uv run ledgerbil reconcile cash` need no file arguments, and the old
  `-n` without `-s` still says `-s/--schedule is required`.
- `uv run ledgerbil --config ~/ledger-live/ledgerbil.toml inv` from `~`
  with the `~/.config` link removed; `--config /nope` says
  `config file not found`.
- `uv run ledgerbil -f x sort` says `-f can't be combined with the sort
  command`.
