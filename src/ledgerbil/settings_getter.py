# Copyright (C) 2013-2026 Scott Carpenter
#
# This file is part of ledgerbil.
#
# ledgerbil is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the
# Free Software Foundation, either version 3 of the License, or (at your
# option) any later version.
#
# ledgerbil is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with ledgerbil. If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Settings, loaded from a ledgerbil.toml file that lives with your data.

The config file is found, in order of precedence, at:

1. the path given with the --config option
2. the path in the LEDGERBIL_CONFIG environment variable
3. ledgerbil.toml in the current directory or any parent directory
4. $XDG_CONFIG_HOME/ledgerbil/config.toml (default ~/.config/...)

If none is found, built-in defaults are used, which is enough for
sorting, the scheduler and most of the reconciler. The settings.py
that ledgerbil used before isn't read anymore: if one is found (even a
broken symlink) and no ledgerbil.toml, ledgerbil stops and points to
MIGRATING.md.

Keys are case-insensitive and map to upper-case setting names.
Relative paths are relative to ledger_dir, which itself defaults to
the directory the config file is in (after following symlinks, so
~/.config/ledgerbil/config.toml can be a symlink to the real file).
See sample/ledgerbil.toml.
"""

import os
import tomllib
from pathlib import Path
from types import SimpleNamespace

CONFIG_FILENAME = "ledgerbil.toml"
CONFIG_ENV_VAR = "LEDGERBIL_CONFIG"

PATH_SETTINGS = (
    "JOURNAL_FILE",
    "SCHEDULE_FILE",
    "PRICES_FILE",
    "PORTFOLIO_FILE",
    "RECONCILER_CACHE_FILE",
)

# The root of a clone. (In an installed copy, it's somewhere in the
# environment, and neither file below exists.)
REPO_DIR = Path(__file__).resolve().parents[2]

# Where settings lived before ledgerbil.toml, at the repo root's
# ledgerbil/settings.py, where git left it when the package moved to
# src/; see MIGRATING.md
LEGACY_SETTINGS_FILE = REPO_DIR / "ledgerbil" / "settings.py"
MIGRATING_DOC = REPO_DIR / "MIGRATING.md"

account_aliases = {
    r"^a:": "assets:",
    r"^e:": "expenses:",
    r"^i:": "income:",
    r"^l:": "liabilities:",
}

reconciler_cache_file = os.path.join(
    os.path.expanduser("~"), ".ledgerbil_reconciler_cache"
)

defaults = {
    "ACCOUNT_ALIASES": account_aliases,
    "DATE_FORMAT": "%Y/%m/%d",
    "DATE_FORMAT_MONTH": "%Y/%m",
    "DATE_FORMAT_YEAR": "%Y",
    "INVESTMENT_DEFAULT_ACCOUNTS": "401k or ira or mutual",
    "INVESTMENT_DEFAULT_END_DATE": "tomorrow",
    "NETWORTH_ACCOUNTS": "(^assets ^liabilities)",
    "RECONCILER_CACHE_FILE": reconciler_cache_file,
}

_NOT_LOADED = object()

# Loaded on first use; tests may assign any object with attributes.
settings = _NOT_LOADED


def find_config(start=None):
    env_path = os.environ.get(CONFIG_ENV_VAR)
    if env_path:
        return Path(env_path).expanduser()

    # os.path.isfile, not Path.is_file: before Python 3.14, Path.is_file
    # raises PermissionError when it can't stat the path.
    start = Path(start or Path.cwd()).resolve()
    for directory in (start, *start.parents):
        candidate = directory / CONFIG_FILENAME
        if os.path.isfile(candidate):
            return candidate

    candidate = user_config_file()
    if os.path.isfile(candidate):
        return candidate

    return None


def user_config_file():
    config_home = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(config_home) / "ledgerbil" / "config.toml"


def load_config(path):
    path = Path(path).expanduser().resolve()
    try:
        with path.open("rb") as config_file:
            raw = tomllib.load(config_file)
    except FileNotFoundError:
        raise SystemExit(f"ledgerbil: config file not found: {path}") from None
    except OSError as e:
        raise SystemExit(
            f"ledgerbil: can't read config file: {path} ({e.strerror})"
        ) from None
    loaded = settings_from_config(raw, path.parent)
    loaded.CONFIG_FILE = str(path)
    return loaded


def settings_from_config(raw, config_dir):
    """Build settings from parsed toml for a config file in config_dir."""
    values = {key.upper(): value for key, value in raw.items()}

    ledger_dir = Path(config_dir) / Path(values.get("LEDGER_DIR", ".")).expanduser()
    ledger_dir = Path(os.path.normpath(ledger_dir))
    values["LEDGER_DIR"] = str(ledger_dir)

    for key in PATH_SETTINGS:
        if key in values:
            values[key] = os.path.normpath(ledger_dir / Path(values[key]).expanduser())

    command = ("ledger", *values.pop("LEDGER_ARGS", ()))
    if "PRICES_FILE" in values:
        command += ("--price-db", values["PRICES_FILE"])
    values["LEDGER_COMMAND"] = command

    return SimpleNamespace(**values)


def use_config(path):
    """Load settings from path, ahead of any other config (--config)."""
    global settings
    settings = load_config(path)


def get_settings():
    global settings
    if settings is _NOT_LOADED:
        config_path = find_config()
        if config_path is None:
            check_legacy_settings()
        settings = load_config(config_path) if config_path else None
    return settings


def check_legacy_settings():
    path = LEGACY_SETTINGS_FILE
    if path.is_file() or path.is_symlink():
        raise SystemExit(
            f"ledgerbil: settings have moved from {path} to {CONFIG_FILENAME}, "
            f"and ledgerbil no longer reads settings.py.\n"
            f"See {MIGRATING_DOC}"
        )


def get_setting(setting, default=None):
    current = get_settings()
    if current is not None and hasattr(current, setting):
        return getattr(current, setting)

    return defaults.get(setting, default)


def require_setting(setting):
    value = get_setting(setting)
    if value is not None:
        return value

    current = get_settings()
    if current is not None:
        raise SystemExit(
            f"ledgerbil: {setting} is not set in {current.CONFIG_FILE} "
            f"(see sample/{CONFIG_FILENAME})"
        )
    raise SystemExit(
        f"ledgerbil: {setting} is not configured: no {CONFIG_FILENAME} found.\n"
        f"ledgerbil looked for:\n"
        f"  --config (not given)\n"
        f"  ${CONFIG_ENV_VAR} (not set)\n"
        f"  {CONFIG_FILENAME} in {Path.cwd()} or a parent directory\n"
        f"  {user_config_file()}\n"
        f"Create one next to your ledger files (see sample/{CONFIG_FILENAME}).\n"
        f"Used settings.py before? See {MIGRATING_DOC}"
    )
