#!/usr/bin/env python3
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

"""Turn the old settings.py into a ledgerbil.toml.

Before ledgerbil.toml, settings came from a Settings class in
ledgerbil/settings.py (copied from settings.py.example). ledgerbil no
longer reads that file; this converts it once. See MIGRATING.md.

Standalone on purpose: it doesn't import ledgerbil, so it keeps working
however the package is laid out.
"""

import argparse
import json
import os
import sys
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from textwrap import dedent

REPO_DIR = Path(__file__).resolve().parent.parent

# Where settings lived before ledgerbil.toml
LEGACY_SETTINGS_FILE = REPO_DIR / "ledgerbil" / "settings.py"

# The settings that ledgerbil.toml reads relative to ledger_dir
PATH_SETTINGS = (
    "PRICES_FILE",
    "RECONCILER_CACHE_FILE",
)

# Written first, in this order; other settings follow alphabetically.
LEADING_KEYS = (
    "LEDGER_DIR",
    "LEDGER_FILES",
    "PRICES_FILE",
    "RECONCILER_CACHE_FILE",
    "LEDGER_ARGS",
)

# Settings ledgerbil no longer uses, left out of ledgerbil.toml
DROPPED_SETTINGS = ("PORTFOLIO_FILE",)

# New in ledgerbil.toml; settings.py had nothing like them.
NEW_SETTINGS_NOTE = """\
# Default files for the reconcile, sort and schedule commands (new with
# ledgerbil.toml; the deprecated legacy switches don't use them):
# journal_file = "journal.ledger"
# schedule_file = "schedule.ldg"
"""


class ConversionError(Exception):
    pass


def load_legacy_settings(path):
    """Return the settings in a settings.py, as a dict of upper-case names."""
    loader = SourceFileLoader("ledgerbil_legacy_settings", str(path))
    module = module_from_spec(spec_from_loader(loader.name, loader))
    # Importing would leave a __pycache__ next to settings.py, which is
    # usually in the user's ledger directory.
    dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = dont_write_bytecode
    legacy = module.Settings()
    return {
        name: getattr(legacy, name)
        for name in dir(legacy)
        if name.isupper() and not name.startswith("_")
    }


def _same_path(path1, path2):
    return os.path.abspath(os.path.expanduser(path1)) == os.path.abspath(
        os.path.expanduser(path2)
    )


def convert(values):
    """Return the ledgerbil.toml settings for settings.py values.

    LEDGER_COMMAND becomes LEDGER_ARGS: ledgerbil.toml builds the command
    as "ledger" + ledger_args + "--price-db <prices_file>". Paths inside
    LEDGER_DIR become relative to it. Settings ledgerbil no longer uses
    are left out.
    """
    values = {
        key: value for key, value in values.items() if key not in DROPPED_SETTINGS
    }
    ledger_dir = values.get("LEDGER_DIR")
    if ledger_dir:
        ledger_dir = values["LEDGER_DIR"] = os.path.abspath(
            os.path.expanduser(ledger_dir)
        )

    command = values.pop("LEDGER_COMMAND", None)
    if command is not None:
        command = list(command)
        if not command or command[0] != "ledger":
            raise ConversionError(
                f'LEDGER_COMMAND must start with "ledger" to convert: {command}'
            )
        args = command[1:]
        prices_file = values.get("PRICES_FILE")
        if "--price-db" in args[:-1]:
            index = args.index("--price-db")
            if prices_file and _same_path(args[index + 1], prices_file):
                del args[index : index + 2]
            else:
                values.pop("PRICES_FILE", None)  # keep the command's own --price-db
        else:
            values.pop("PRICES_FILE", None)  # it would add a --price-db
        values["LEDGER_ARGS"] = args

    for key in PATH_SETTINGS:
        if key in values:
            path = os.path.abspath(os.path.expanduser(values[key]))
            if ledger_dir:
                relative = os.path.relpath(path, ledger_dir)
                if not relative.startswith(os.pardir):
                    path = relative
            values[key] = path

    return values


def _toml_value(name, value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list | tuple):
        items = "".join(f"    {_toml_value(name, item)},\n" for item in value)
        return f"[\n{items}]" if items else "[]"
    raise ConversionError(f"can't convert {name}: {value!r}")


def to_toml(values, source):
    lines = [
        f"# ledgerbil config, converted from {source}",
        "# See sample/ledgerbil.toml for what goes here. Relative paths are",
        "# relative to ledger_dir, which defaults to this file's directory.",
        "",
    ]
    keys = [key for key in LEADING_KEYS if key in values]
    keys += sorted(key for key in values if key not in LEADING_KEYS)
    tables = [key for key in keys if isinstance(values[key], dict)]
    for key in keys:
        if key not in tables:
            lines.append(f"{key.lower()} = {_toml_value(key, values[key])}")
    lines += ["", NEW_SETTINGS_NOTE.rstrip()]
    for key in tables:
        lines += ["", f"[{key.lower()}]"]
        for name, value in values[key].items():
            quoted = json.dumps(str(name), ensure_ascii=False)
            lines.append(f"{quoted} = {_toml_value(f'{key}.{name}', value)}")
    return "\n".join(lines) + "\n"


def get_args(args):
    description = dedent("""\
        Convert the settings.py that ledgerbil used to read into a
        ledgerbil.toml. Put ledgerbil.toml with your ledger files; see
        MIGRATING.md for how ledgerbil finds it.
    """)
    parser = argparse.ArgumentParser(
        prog="scripts/convert_settings.py",
        description=description,
        formatter_class=(
            lambda prog: argparse.RawDescriptionHelpFormatter(
                prog, max_help_position=40, width=71
            )
        ),
    )
    parser.add_argument(
        "settings",
        nargs="?",
        default=str(LEGACY_SETTINGS_FILE),
        metavar="SETTINGS_PY",
        help="settings.py to convert (default: %(default)s)",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help="write the toml to FILE instead of stdout (won't overwrite)",
    )
    return parser.parse_args(args)


def main(argv=None):
    args = get_args(sys.argv[1:] if argv is None else argv)
    source = Path(args.settings).expanduser().resolve()
    if not source.is_file():
        print(f"ledgerbil: settings file not found: {source}", file=sys.stderr)
        return 1

    output = Path(args.output).expanduser() if args.output else None
    if output and output.exists():
        print(f"ledgerbil: won't overwrite {output}", file=sys.stderr)
        return 1

    try:
        values = convert(load_legacy_settings(source))
        if output and values.get("LEDGER_DIR") == str(output.parent.resolve()):
            del values["LEDGER_DIR"]  # defaults to the config file's directory
        text = to_toml(values, source)
    except ConversionError as e:
        print(f"ledgerbil: {e}", file=sys.stderr)
        return 1

    if output:
        output.write_text(text, encoding="utf-8")
        print(f"Wrote {output}; see MIGRATING.md for what's next", file=sys.stderr)
    else:
        print(text, end="")


if __name__ == "__main__":
    sys.exit(main())  # pragma: no cover
