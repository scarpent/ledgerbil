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

import difflib
import os
import shutil
from datetime import date
from pathlib import Path
from textwrap import dedent
from types import SimpleNamespace

import pytest

from ledgerbil import settings_getter, util
from ledgerbil.colorable import Colorable

SAMPLE_CONFIG = Path(__file__).parent.parent / "sample" / "ledgerbil.toml"

# Settings read at import/collection time, before the fixture below runs,
# would otherwise fall through to a real config (e.g. ~/.config/ledgerbil).
os.environ[settings_getter.CONFIG_ENV_VAR] = str(SAMPLE_CONFIG)


@pytest.fixture(autouse=True)
def color_enabled(monkeypatch):
    """Color is on for every test; main() may turn it off, so restore it."""
    monkeypatch.setattr(Colorable, "enabled", True)


@pytest.fixture(autouse=True)
def sample_settings(monkeypatch, tmp_path):
    """Run every test against the sample config, never a real one.

    Tests may still assign settings_getter.settings; monkeypatch
    restores it afterwards.
    """
    monkeypatch.delenv(settings_getter.CONFIG_ENV_VAR, raising=False)
    test_settings = settings_getter.load_config(SAMPLE_CONFIG)
    test_settings.RECONCILER_CACHE_FILE = str(tmp_path / "reconciler_cache")
    monkeypatch.setattr(settings_getter, "settings", test_settings)
    return test_settings


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """Pin util.today() for every test.

    Defaults to 2026/01/15; a test that depends on the date sets its own,
    in plain view: clock.today = date(2016, 10, 27).
    """
    pinned = SimpleNamespace(today=date(2026, 1, 15))
    monkeypatch.setattr(util, "today", lambda: pinned.today)
    return pinned


def pytest_addoption(parser):
    parser.addoption(
        "--update-golden",
        action="store_true",
        help="rewrite golden files with the actual output (review with git diff)",
    )


@pytest.fixture
def golden(request):
    """Compare text with golden/<test module>/<test name>.txt beside the test.

    Pass name to use another file, e.g. to share one across parametrized
    cases. Colors are stripped first. Run pytest --update-golden to write the
    files, then review the changes with git diff.
    """
    test_file = Path(request.node.fspath)
    update = request.config.getoption("--update-golden")

    def check(text, name=None):
        name = name or request.node.name
        path = test_file.parent / "golden" / test_file.stem / f"{name}.txt"
        text = Colorable.get_plain_string(text)
        if update:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            return
        if not path.exists():
            pytest.fail(f"no golden file {path}; run pytest --update-golden")
        expected = path.read_text(encoding="utf-8")
        if text != expected:
            diff = difflib.unified_diff(
                expected.splitlines(keepends=True),
                text.splitlines(keepends=True),
                "expected",
                "actual",
            )
            pytest.fail(
                f"output differs from {path}\n"
                "(if the change is right: pytest --update-golden)\n\n" + "".join(diff),
                pytrace=False,
            )

    return check


# Marker name -> the command its tests run.
REQUIRED_COMMANDS = {"ledger": "ledger", "git": "git"}


def pytest_runtest_setup(item):
    for marker, command in REQUIRED_COMMANDS.items():
        if item.get_closest_marker(marker) and not shutil.which(command):
            pytest.skip(f"{command} not found")


@pytest.fixture
def ledger_file(tmp_path):
    """Write (dedented) text to a file under tmp_path; returns its path as a str."""

    def write(text, name="journal.ledger"):
        path = tmp_path / name
        path.write_text(dedent(text), encoding="utf-8")
        return str(path)

    return write


@pytest.fixture
def parse_cli():
    """Parse argv with ledgerbil's real parser, without running the command.

    Returns (args, extras); extras are what passthrough commands send on
    to ledger.
    """
    from ledgerbil.__main__ import get_parser

    def parse(*argv):
        args, extras = get_parser().parse_known_args(argv)
        return args, tuple(extras)

    return parse
