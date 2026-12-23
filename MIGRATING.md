# Upgrading from settings.py

These steps are for an existing install that reads its settings from
`ledgerbil/settings.py` (a copy of `settings.py.example`, or a symlink to
one). ledgerbil now reads a `ledgerbil.toml` that lives with your ledger
files. New users can skip this page and start with
[ledgerbil.toml](README.md#ledgerbiltoml) in the readme.

The commands changed too, but the old ones still work; see
[Commands](#commands) at the end.

> [!WARNING]
> **Do all five steps before you use ledgerbil for real again, and remove
> the old settings.py last.** ledgerbil no longer reads
> `ledgerbil/settings.py`. While that file (or a symlink to it, even a
> broken one) is in place and ledgerbil finds no `ledgerbil.toml`, every
> command stops and points here. After you remove it, a ledgerbil that
> can't find your `ledgerbil.toml` runs sort, schedule and reconcile on
> built-in defaults, without a warning:
>
> - The reconciler uses `~/.ledgerbil_reconciler_cache`, not the file
>   your `RECONCILER_CACHE_FILE` named, so a reconciliation in progress
>   doesn't show. ledgerbil doesn't change or delete the old cache file;
>   the reconciler uses it again once ledgerbil finds your config.
> - `DATE_FORMAT` is `%Y/%m/%d`. The sorter and scheduler use it to read
>   the dates in your journal.

The examples use `~/ledgerbil` for your clone and `~/ledger` for the
directory with your ledger files.

## 1. Update ledgerbil and its dependencies

ledgerbil uses [uv](https://docs.astral.sh/uv/) for Python and its
packages; `requirements.txt` is gone. Install uv, then:

```
cd ~/ledgerbil
git pull
uv sync
```

`uv sync` makes a `.venv` in the clone and installs ledgerbil into it.
Run ledgerbil with `uv run ledgerbil ...`, or activate `.venv` and run
`ledgerbil ...`. `main.py` is gone: use `ledgerbil` wherever you ran
`python main.py` or `./main.py`, including in scripts. If you made a
virtualenv inside the clone from `requirements.txt`, under a name other
than `.venv`, delete it.

## 2. Create ledgerbil.toml in your ledger directory

Either convert `settings.py` with the script, or write the toml by hand.

### With the script

```
uv run scripts/convert_settings.py -o ~/ledger/ledgerbil.toml
```

The script reads `ledgerbil/settings.py` (following a symlink) and writes
the same settings as toml. Give it a path to read another `settings.py`,
and leave out `-o` to print the toml instead. It won't overwrite an
existing file. Check the result against your `settings.py`.

`settings.py` has no setting for the default journal and schedule
files, so the result has `journal_file` and `schedule_file` as comments
with example names. To run `ledgerbil sort`, `ledgerbil reconcile` and
`ledgerbil schedule` without file arguments, uncomment them and put in
your own file names.

### By hand

Copy [`sample/ledgerbil.toml`](sample/ledgerbil.toml) to
`~/ledger/ledgerbil.toml`, then carry your values over:

| settings.py | ledgerbil.toml |
|---|---|
| `LEDGER_DIR` | `ledger_dir`. Leave it out when `ledgerbil.toml` is in that directory: it defaults to the toml's own directory. |
| `LEDGER_FILES` | `ledger_files` |
| `PRICES_FILE`, `RECONCILER_CACHE_FILE` | `prices_file`, `reconciler_cache_file`. Relative paths are relative to `ledger_dir`. Keep `reconciler_cache_file` pointing at your existing cache. |
| `PORTFOLIO_FILE` | nothing: the `portfolio` command has been removed |
| `LEDGER_COMMAND` | `ledger_args`: the command without `"ledger"` and without `"--price-db", PRICES_FILE`. ledgerbil adds both. |
| `ACCOUNT_ALIASES` | an `[account_aliases]` table |
| `DATE_FORMAT`, `DATE_FORMAT_MONTH`, `INVESTMENT_DEFAULT_ACCOUNTS`, `INVESTMENT_DEFAULT_END_DATE`, `NETWORTH_ACCOUNTS` | the same name in lower case |

For example, this `settings.py`:

```python
class Settings:
    LEDGER_DIR = os.path.join(os.path.expanduser("~"), "ledger")
    PRICES_FILE = os.path.join(LEDGER_DIR, "prices.db.ldg")
    LEDGER_COMMAND = (
        "ledger",
        "--strict",
        "--columns",
        "120",
        "--price-db",
        PRICES_FILE,
    )
    ACCOUNT_ALIASES = {
        r"^a:": "assets:",
        r"^e:": "expenses:",
    }
```

becomes, in `~/ledger/ledgerbil.toml`:

```toml
prices_file = "prices.db.ldg"
ledger_args = ["--strict", "--columns", "120"]

[account_aliases]
"^a:" = "assets:"
"^e:" = "expenses:"
```

If your `LEDGER_COMMAND` has no `--price-db`, leave out `prices_file`:
ledgerbil adds `--price-db <prices_file>` whenever `prices_file` is set.

## 3. Let ledgerbil find ledgerbil.toml

ledgerbil looks for `ledgerbil.toml` in the current directory and its
parents, so from the clone it doesn't find `~/ledger/ledgerbil.toml`. To
keep running ledgerbil from the clone (or from anywhere), link the file
from `~/.config`:

```
mkdir -p ~/.config/ledgerbil
ln -s ~/ledger/ledgerbil.toml ~/.config/ledgerbil/config.toml
```

This link replaces the `ledgerbil/settings.py` symlink. Two other ways
work too: run ledgerbil from `~/ledger` or a directory under it, or set
`LEDGERBIL_CONFIG` to the file's path. The readme's
[ledgerbil.toml](README.md#ledgerbiltoml) section gives the order
ledgerbil searches in.

## 4. Remove ledgerbil/settings.py

```
rm ~/ledgerbil/ledgerbil/settings.py
```

If it's a symlink, this removes only the link; the file it points to
stays. ledgerbil doesn't read that file, so keep it for reference or
delete it. If you already deleted the file the link pointed to, remove
the broken link anyway.

The ledgerbil code is in `src/ledgerbil/` now. git left the root
`ledgerbil/` directory in place only because it held files that git
doesn't track. After you remove `settings.py`, the directory usually
holds only `__pycache__` folders. Check that nothing of yours is in it,
then remove it:

```
rm -r ~/ledgerbil/ledgerbil
```

## 5. Check

From the clone:

```
cd ~/ledgerbil
uv run ledgerbil pass bal --depth 1
```

This runs ledger with your `ledger_files` and `ledger_args`, so it shows
whether ledgerbil found your config. If it didn't, the error lists every
place ledgerbil looked.

If you had a reconciliation in progress, start the reconciler for that
account and check that your marked entries are still marked.

## Commands

ledgerbil has subcommands, and `ledgerbil` is the command name
(`uv run ledgerbil`, or plain `ledgerbil` with `.venv` activated), in
place of `main.py`. The old switches still work exactly as before,
listed in `--help` as "deprecated legacy switches", so scripts that use
them keep working once they call `ledgerbil`. A subcommand and the old
switches can't be mixed in one command line.

| Old switches | Subcommand |
|---|---|
| `-f journal.ledger -S` | `sort -f journal.ledger` |
| `-f journal.ledger -r cash` | `reconcile cash -f journal.ledger` |
| `-R` | `reconcile --status` (or `-s`) |
| `-f journal.ledger -s schedule.ldg` | `schedule schedule.ldg -f journal.ledger` |
| `-f journal.ledger -s schedule.ldg -S` | `schedule schedule.ldg -f journal.ledger --sort` |
| `-s schedule.ldg -n` | `schedule schedule.ldg --next-date` (or `-n`) |

`grid`, `inv`, `pass` and `port` are unchanged.

Output is no longer colored when it's piped or sent to a file. Set
`FORCE_COLOR=1` to keep the color; see [Color](README.md#color).

The short options mean different things in the two forms. In the
`reconcile` command, `-s` is `--status`, not a schedule file; in the
`schedule` command, `-S` is `--sort`.

Only the subcommands use the `journal_file` and `schedule_file` defaults
from `ledgerbil.toml`: with them set, `ledgerbil reconcile cash`,
`ledgerbil sort` and `ledgerbil schedule` need no file arguments. The old
switches never use them.

`--config PATH` (before or after the command) picks a `ledgerbil.toml`
ahead of every other place ledgerbil looks.
