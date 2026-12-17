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
from unittest import mock

import pytest

from ledgerbil.ledgershell import runner


@pytest.fixture(autouse=True)
def ledger_settings(sample_settings):
    sample_settings.LEDGER_COMMAND = ("ledger",)
    sample_settings.LEDGER_DIR = "xyz"
    sample_settings.LEDGER_FILES = ["blarg.ldg", "glurg.ldg"]


class MockProcess:
    def __init__(self, output=b"process output...", error=None, returncode=0):
        self.output = output
        self.error = error
        self.returncode = returncode

        if not isinstance(output, bytes):
            raise TypeError("output must be type bytes")

    def communicate(self):
        return self.output, self.error


def test_get_ledger_command():
    file1 = os.path.join("xyz", "blarg.ldg")
    file2 = os.path.join("xyz", "glurg.ldg")
    expected = ("ledger", "-f", file1, "-f", file2)
    actual = runner.get_ledger_command()
    assert actual == expected


def test_get_ledger_command_with_options():
    file1 = os.path.join("xyz", "blarg.ldg")
    file2 = os.path.join("xyz", "glurg.ldg")
    expected = ("ledger", "-f", file1, "-f", file2, "booga booga")
    actual = runner.get_ledger_command(("booga booga",))
    assert actual == expected


def test_mock_process_object():
    process = MockProcess(output=b"fu")
    assert process.output == b"fu"
    assert process.error is None

    with pytest.raises(TypeError) as excinfo:
        MockProcess(output="a string")
    assert str(excinfo.value) == "output must be type bytes"


@mock.patch.object(runner.subprocess, "Popen")
def test_get_ledger_output(mock_popen):
    mock_popen.return_value = MockProcess(output=b"blargle")
    output = runner.get_ledger_output()
    assert output == "blargle"


@mock.patch.object(runner.subprocess, "Popen")
def test_get_ledger_output_with_options(mock_popen):
    mock_popen.return_value = MockProcess(output=b"blargle")
    output = runner.get_ledger_output(("--arghh", "hooey"))
    assert output == "blargle"


@mock.patch.object(runner.subprocess, "Popen")
def test_get_ledger_output_stripping(mock_popen):
    mock_popen.return_value = MockProcess(output=b"   fubar   ")
    output = runner.get_ledger_output(("--arghh", "hooey"))
    assert output == "   fubar"


@mock.patch.object(runner.subprocess, "Popen")
def test_get_ledger_output_ledger_fails(mock_popen):
    mock_popen.return_value = MockProcess(output=b"", returncode=1)
    with pytest.raises(SystemExit) as excinfo:
        runner.get_ledger_output(("bal",))
    assert excinfo.value.code == "ledgerbil: ledger failed (exit status 1)"
