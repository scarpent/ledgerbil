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

import os
import sys
import tomllib
from pathlib import Path
from textwrap import dedent, indent

import pytest

import convert_settings
from ledgerbil import settings_getter

REPO = Path(__file__).resolve().parents[1]
SAMPLE_CONFIG = REPO / "sample" / "ledgerbil.toml"


def write_settings(directory, body):
    path = directory / "settings.py"
    path.write_text("import os\n\n\nclass Settings:\n" + indent(dedent(body), "    "))
    return path


def converted_settings(path):
    """Convert settings.py at path and load the result as ledgerbil does."""
    values = convert_settings.convert(convert_settings.load_legacy_settings(path))
    text = convert_settings.to_toml(values, path)
    return settings_getter.settings_from_config(tomllib.loads(text), path.parent)


@pytest.fixture
def example(tmp_path):
    """The old settings.py.example, pointed at the sample data."""
    return write_settings(
        tmp_path,
        f"""\
        LEDGER_DIR = "{REPO / "sample"}"

        LEDGER_FILES = [
            "accounts.ldg",
            "payees.ldg",
            "misc.ldg",
            "investments.ledger",
            "journal.ledger",
        ]
        PRICES_FILE = os.path.join(LEDGER_DIR, "prices.db.ldg")
        PORTFOLIO_FILE = os.path.join(LEDGER_DIR, "portfolio.json")
        RECONCILER_CACHE_FILE = os.path.join(LEDGER_DIR, ".reconciler_cache")

        LEDGER_COMMAND = (
            "ledger",
            "--strict",
            "--check-payees",
            "--pedantic",
            "--explicit",
            "--columns",
            "120",
            "--market",
            "--price-db",
            PRICES_FILE,
        )
        DATE_FORMAT = "%Y/%m/%d"
        DATE_FORMAT_MONTH = "%Y/%m"
        INVESTMENT_DEFAULT_ACCOUNTS = "401k or ira or mutual"
        INVESTMENT_DEFAULT_END_DATE = "tomorrow"
        NETWORTH_ACCOUNTS = "(^assets ^liabilities)"
        ACCOUNT_ALIASES = {{
            r"^a:": "assets:",
            r"^e:": "expenses:",
            r"^i:": "income:",
            r"^l:": "liabilities:",
        }}
        """,
    )


def test_example_converts_to_the_sample_config(example, tmp_path, capsys):
    output = tmp_path / "out" / "ledgerbil.toml"
    output.parent.mkdir()
    assert convert_settings.main([str(example), "-o", str(output)]) is None
    assert f"Wrote {output}" in capsys.readouterr().err

    converted = settings_getter.load_config(output)
    sample = settings_getter.load_config(SAMPLE_CONFIG)
    # journal_file and schedule_file are new; settings.py never had them
    del sample.JOURNAL_FILE, sample.SCHEDULE_FILE
    del converted.CONFIG_FILE, sample.CONFIG_FILE
    names = set(vars(converted)) | set(vars(sample)) | set(settings_getter.defaults)

    def effective(loaded, name):
        return getattr(loaded, name, settings_getter.defaults.get(name))

    assert {name: effective(converted, name) for name in names} == {
        name: effective(sample, name) for name in names
    }


def test_output_beside_ledger_files_leaves_out_ledger_dir(tmp_path, capsys):
    ledger_dir = tmp_path / "ledger"
    ledger_dir.mkdir()
    settings_py = write_settings(
        tmp_path,
        f"""\
        LEDGER_DIR = "{ledger_dir}"
        LEDGER_FILES = ["journal.ledger"]
        PRICES_FILE = os.path.join(LEDGER_DIR, "prices.db")
        LEDGER_COMMAND = ("ledger", "--strict", "--price-db", PRICES_FILE)
        """,
    )
    output = ledger_dir / "ledgerbil.toml"
    convert_settings.main([str(settings_py), "-o", str(output)])

    expected = dedent(f"""\
        # ledgerbil config, converted from {settings_py.resolve()}
        # See sample/ledgerbil.toml for what goes here. Relative paths are
        # relative to ledger_dir, which defaults to this file's directory.

        ledger_files = [
            "journal.ledger",
        ]
        prices_file = "prices.db"
        ledger_args = [
            "--strict",
        ]

        """)
    assert output.read_text() == expected + convert_settings.NEW_SETTINGS_NOTE


def test_leaves_no_pycache(example, tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "dont_write_bytecode", False)
    convert_settings.load_legacy_settings(example)
    assert not (tmp_path / "__pycache__").exists()
    assert sys.dont_write_bytecode is False


def test_prints_to_stdout(example, capsys):
    convert_settings.main([str(example)])
    out = capsys.readouterr().out
    assert out.startswith(f"# ledgerbil config, converted from {example}\n")
    assert f'ledger_dir = "{REPO / "sample"}"\n' in out
    assert '\n[account_aliases]\n"^a:" = "assets:"\n' in out


def test_settings_file_not_found(tmp_path, capsys):
    assert convert_settings.main([str(tmp_path / "nope.py")]) == 1
    assert "settings file not found" in capsys.readouterr().err


def test_default_input_is_the_old_settings_path():
    assert convert_settings.get_args([]).settings == str(
        REPO / "ledgerbil" / "settings.py"
    )


def test_won_t_overwrite(example, tmp_path, capsys):
    output = tmp_path / "ledgerbil.toml"
    output.write_text("keep me")
    assert convert_settings.main([str(example), "-o", str(output)]) == 1
    assert "won't overwrite" in capsys.readouterr().err
    assert output.read_text() == "keep me"


@pytest.mark.parametrize(
    "command, has_prices_file, ledger_command",
    [
        (
            '("ledger", "--market", "--price-db", PRICES_FILE)',
            True,
            ("ledger", "--market", "--price-db", "{prices}"),
        ),
        # No --price-db: a prices_file setting would add one, so it's left out
        ('["ledger", "--market"]', False, ("ledger", "--market")),
        # A different --price-db stays in the args, and prices_file goes
        (
            '("ledger", "--price-db", "/other/prices.db")',
            False,
            ("ledger", "--price-db", "/other/prices.db"),
        ),
    ],
    ids=["matching price-db", "no price-db", "other price-db"],
)
def test_ledger_command(tmp_path, command, has_prices_file, ledger_command):
    settings_py = write_settings(
        tmp_path,
        f"""\
        LEDGER_DIR = "{tmp_path}"
        PRICES_FILE = os.path.join(LEDGER_DIR, "prices.db")
        LEDGER_COMMAND = {command}
        """,
    )
    loaded = converted_settings(settings_py)
    prices = str(tmp_path / "prices.db")
    assert hasattr(loaded, "PRICES_FILE") is has_prices_file
    assert loaded.LEDGER_COMMAND == tuple(
        arg.format(prices=prices) for arg in ledger_command
    )


def test_paths_outside_ledger_dir_stay_absolute(tmp_path):
    settings_py = write_settings(
        tmp_path,
        f"""\
        LEDGER_DIR = "{tmp_path / "ledger"}"
        PORTFOLIO_FILE = "{tmp_path / "elsewhere" / "portfolio.json"}"
        RECONCILER_CACHE_FILE = "~/.cache_file"
        """,
    )
    legacy = convert_settings.load_legacy_settings(settings_py)
    values = convert_settings.convert(legacy)
    assert values["PORTFOLIO_FILE"] == str(tmp_path / "elsewhere" / "portfolio.json")
    assert values["RECONCILER_CACHE_FILE"] == os.path.expanduser("~/.cache_file")


def test_without_ledger_dir_paths_are_absolute(tmp_path):
    settings_py = write_settings(tmp_path, '    PORTFOLIO_FILE = "/a/b.json"\n')
    loaded = converted_settings(settings_py)
    assert loaded.PORTFOLIO_FILE == "/a/b.json"
    assert loaded.LEDGER_DIR == str(tmp_path)  # the config's own directory


def test_other_value_types(tmp_path):
    settings_py = write_settings(
        tmp_path,
        """\
        FLAG = True
        COUNT = 3
        RATIO = 1.5
        EMPTY = []
        _PRIVATE = "skipped"
        lower = "skipped"
        """,
    )
    loaded = converted_settings(settings_py)
    assert (loaded.FLAG, loaded.COUNT, loaded.RATIO, loaded.EMPTY) == (
        True,
        3,
        1.5,
        [],
    )
    assert not hasattr(loaded, "_PRIVATE")
    assert not hasattr(loaded, "LOWER")


@pytest.mark.parametrize(
    "body, message",
    [
        ('    LEDGER_COMMAND = ("/usr/bin/ledger",)\n', 'must start with "ledger"'),
        ("    LEDGER_COMMAND = ()\n", 'must start with "ledger"'),
        ("    THING = None\n", "can't convert THING: None"),
    ],
    ids=["other ledger", "empty command", "unsupported type"],
)
def test_conversion_errors(tmp_path, capsys, body, message):
    settings_py = write_settings(tmp_path, body)
    output = tmp_path / "ledgerbil.toml"
    assert convert_settings.main([str(settings_py), "-o", str(output)]) == 1
    assert message in capsys.readouterr().err
    assert not output.exists()
