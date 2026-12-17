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

"""The ways to start ledgerbil."""

import subprocess
import sys
from pathlib import Path

import pytest

from ledgerbil import settings_getter

REPO = Path(__file__).resolve().parents[1]
SAMPLE_CONFIG = str(REPO / "sample" / "ledgerbil.toml")


@pytest.mark.parametrize(
    "command",
    [
        [str(Path(sys.executable).parent / "ledgerbil")],
        [sys.executable, "-m", "ledgerbil"],
    ],
    ids=["entry point", "python -m"],
)
def test_ways_to_run(command, monkeypatch):
    monkeypatch.setenv(settings_getter.CONFIG_ENV_VAR, SAMPLE_CONFIG)
    result = subprocess.run(
        [*command, "--help"], capture_output=True, text=True, check=True
    )
    assert result.stdout.startswith("usage: ")
