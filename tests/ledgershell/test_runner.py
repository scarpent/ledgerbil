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
