"""Settings, loaded from a ledgerbil.toml file that lives with your data.

The config file is found, in order of precedence, at:

1. the path in the LEDGERBIL_CONFIG environment variable
2. ledgerbil.toml in the current directory or any parent directory
3. $XDG_CONFIG_HOME/ledgerbil/config.toml (default ~/.config/...)

If none is found, built-in defaults are used, which is enough for
sorting, the scheduler and most of the reconciler. The settings.py
that ledgerbil used before isn't read anymore: if one is found and no
ledgerbil.toml, ledgerbil stops and asks you to run convert-settings.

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

# Where settings lived before ledgerbil.toml; see legacy_settings.py
LEGACY_SETTINGS_FILE = Path(__file__).parent / "settings.py"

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

    start = Path(start or Path.cwd()).resolve()
    for directory in (start, *start.parents):
        candidate = directory / CONFIG_FILENAME
        if candidate.is_file():
            return candidate

    config_home = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    candidate = Path(config_home) / "ledgerbil" / "config.toml"
    if candidate.is_file():
        return candidate

    return None


def load_config(path):
    path = Path(path).expanduser().resolve()
    with path.open("rb") as config_file:
        raw = tomllib.load(config_file)
    return settings_from_config(raw, path.parent)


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
    if path.is_file():
        raise SystemExit(
            f"ledgerbil: settings have moved from {path} to {CONFIG_FILENAME}.\n"
            f"Convert it with: main.py convert-settings -o "
            f"<your ledger dir>/{CONFIG_FILENAME}\n"
            f"(or set {CONFIG_ENV_VAR} to an existing {CONFIG_FILENAME})"
        )


def get_setting(setting, default=None):
    current = get_settings()
    if current is not None and hasattr(current, setting):
        return getattr(current, setting)

    return defaults.get(setting, default)


def require_setting(setting):
    value = get_setting(setting)
    if value is None:
        raise SystemExit(
            f"ledgerbil: {setting} is not configured. Create a {CONFIG_FILENAME} "
            f"next to your ledger files (see sample/{CONFIG_FILENAME}), or set "
            f"{CONFIG_ENV_VAR} to its path."
        )
    return value
