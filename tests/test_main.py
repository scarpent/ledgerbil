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

from pathlib import Path
from unittest import mock

import pytest

from ledgerbil import __main__ as main
from ledgerbil import ledgerbil, settings_getter
from ledgerbil.colorable import Colorable
from ledgerbil.ledgershell import grid, investments

# add_parser binds each module's run function as the parser's func when the
# parser is built, so patching run before calling main.main is enough


@mock.patch.object(ledgerbil, "run_ledgerbil")
def test_no_args_prints_help(mock_run, capsys):
    assert main.main([]) == 0
    assert capsys.readouterr().out.startswith("usage: ledgerbil")
    mock_run.assert_not_called()


@mock.patch.object(ledgerbil, "run_ledgerbil")
def test_argv_none_uses_sys_argv(mock_run):
    with mock.patch("sys.argv", ["/script", "reconcile", "-s"]):
        main.main()
    assert mock_run.call_args.args[0].reconciled_status


core_defaults = {
    "file": [],
    "sort": False,
    "reconcile": None,
    "reconciled_status": False,
    "schedule": None,
    "next_scheduled_date": False,
}


@pytest.mark.parametrize(
    "argv, expected",
    [
        (
            ["reconcile", "cash", "-f", "a.ldg"],
            {"reconcile": "cash", "file": ["a.ldg"]},
        ),
        (
            ["reconcile", "cash", "-f", "a.ldg", "-f", "b.ldg"],
            {"reconcile": "cash", "file": ["a.ldg", "b.ldg"]},
        ),
        (["reconcile", "-s"], {"reconciled_status": True}),
        (["reconcile", "--status"], {"reconciled_status": True}),
        (
            ["reconcile", "--status", "-f", "a.ldg"],
            {"reconciled_status": True, "file": ["a.ldg"]},
        ),
        (["sort", "--file", "a.ldg"], {"sort": True, "file": ["a.ldg"]}),
        (
            ["schedule", "s.ldg", "-f", "a.ldg"],
            {"schedule": "s.ldg", "file": ["a.ldg"]},
        ),
        (
            ["schedule", "s.ldg", "-f", "a.ldg", "--sort"],
            {"schedule": "s.ldg", "file": ["a.ldg"], "sort": True},
        ),
        (
            ["schedule", "s.ldg", "-n"],
            {"schedule": "s.ldg", "next_scheduled_date": True},
        ),
        (
            ["schedule", "s.ldg", "--next-date"],
            {"schedule": "s.ldg", "next_scheduled_date": True},
        ),
    ],
)
@mock.patch.object(ledgerbil, "run_ledgerbil", return_value=5)
def test_core_commands(mock_run, argv, expected):
    assert main.main(argv) == 5
    args = mock_run.call_args.args[0]
    for key, default in core_defaults.items():
        assert getattr(args, key) == expected.get(key, default), key


@pytest.fixture
def no_default_files(sample_settings):
    del sample_settings.JOURNAL_FILE
    del sample_settings.SCHEDULE_FILE


@pytest.mark.usefixtures("no_default_files")
def test_schedule_without_file_or_next_date_is_error(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main.main(["schedule", "s.ldg"])
    assert excinfo.value.code == 2
    assert "-f/--file (or set journal_file" in capsys.readouterr().err


@pytest.mark.usefixtures("no_default_files")
def test_schedule_without_schedule_file_is_error(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main.main(["schedule", "-f", "a.ldg"])
    assert excinfo.value.code == 2
    assert "SCHEDULE_FILE (or set schedule_file" in capsys.readouterr().err


@pytest.mark.parametrize(
    "argv, expected",
    [
        (["reconcile", "cash"], {"reconcile": "cash", "file": ["JOURNAL"]}),
        (["reconcile", "-s"], {"reconciled_status": True}),
        (["sort"], {"sort": True, "file": ["JOURNAL"]}),
        (["schedule"], {"schedule": "SCHEDULE", "file": ["JOURNAL"]}),
        (
            ["schedule", "s.ldg", "-n"],
            {"schedule": "s.ldg", "next_scheduled_date": True},
        ),
        (
            ["schedule", "-n"],
            {"schedule": "SCHEDULE", "next_scheduled_date": True},
        ),
        (
            ["schedule", "-f", "a.ldg", "-S"],
            {"schedule": "SCHEDULE", "file": ["a.ldg"], "sort": True},
        ),
    ],
)
@mock.patch.object(ledgerbil, "run_ledgerbil", return_value=5)
def test_core_commands_default_files(mock_run, argv, expected, sample_settings):
    paths = {
        "JOURNAL": sample_settings.JOURNAL_FILE,
        "SCHEDULE": sample_settings.SCHEDULE_FILE,
    }
    assert main.main(argv) == 5
    args = mock_run.call_args.args[0]
    for key, default in core_defaults.items():
        value = expected.get(key, default)
        if isinstance(value, list):
            value = [paths.get(v, v) for v in value]
        else:
            value = paths.get(value, value)
        assert getattr(args, key) == value, key


def test_default_files_are_relative_to_config(sample_settings):
    assert sample_settings.JOURNAL_FILE == str(
        Path(sample_settings.LEDGER_DIR) / "journal.ledger"
    )
    assert sample_settings.SCHEDULE_FILE.endswith("sample/schedule.ldg")


@mock.patch.object(ledgerbil, "print_next_scheduled_date", return_value=None)
def test_schedule_next_date_runs(mock_print):
    main.main(["schedule", "s.ldg", "-n"])
    mock_print.assert_called_once_with("s.ldg")


@pytest.mark.usefixtures("no_default_files")
@pytest.mark.parametrize("argv", [["reconcile", "cash"], ["sort"]])
def test_core_commands_require_file(argv, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main.main(argv)
    assert excinfo.value.code == 2
    assert "-f/--file" in capsys.readouterr().err


@pytest.mark.parametrize(
    "argv, message",
    [
        (["reconcile", "-f", "a.ldg"], "ACCOUNT is required"),
        (["reconcile", "cash", "-s"], "can't be used with --status"),
    ],
)
def test_reconcile_usage_errors(argv, message, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main.main(argv)
    assert excinfo.value.code == 2
    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    "argv, module, ledger_args",
    [
        (
            ["grid", "expenses", "-p", "2019", "--depth", "2"],
            "grid",
            ("expenses",),
        ),
        (
            ["pass", "bal", "-f", "x", "--command"],
            "passthrough",
            ("bal", "-f", "x"),
        ),
    ],
)
def test_passthrough_commands(argv, module, ledger_args):
    with mock.patch(f"ledgerbil.ledgershell.{module}.run", return_value=7) as mock_run:
        assert main.main(argv) == 7
    args, extras = mock_run.call_args.args
    assert args.subcommand == argv[0]
    assert extras == ledger_args


def test_grid_args_parsed():
    with mock.patch.object(grid, "run") as mock_run:
        main.main(["grid", "-m", "--depth", "2"])
    args = mock_run.call_args.args[0]
    assert args.month
    assert args.depth == 2


@pytest.mark.parametrize(
    "argv, target",
    [
        (["inv"], "ledgerbil.ledgershell.investments.run"),
        (
            ["investments", "-a", "blah", "-e", "fubar"],
            "ledgerbil.ledgershell.investments.run",
        ),
    ],
)
def test_other_commands(argv, target):
    with mock.patch(target, return_value=None) as mock_run:
        assert main.main(argv) is None
    mock_run.assert_called_once()
    assert len(mock_run.call_args.args) == 1


def test_investments_args_parsed():
    with mock.patch.object(investments, "run") as mock_run:
        main.main(["inv", "-a", "blah", "-e", "fubar"])
    args = mock_run.call_args.args[0]
    assert (args.accounts, args.end) == ("blah", "fubar")


def test_non_passthrough_command_rejects_unknown_args():
    with pytest.raises(SystemExit) as excinfo:
        main.main(["inv", "--bogus"])
    assert excinfo.value.code == 2


@pytest.mark.parametrize(
    "argv, command",
    [
        (["-f", "x", "reconcile", "-s"], "reconcile"),
        (["-S", "sort", "-f", "x"], "sort"),
    ],
)
def test_options_before_command_rejected(argv, command, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main.main(argv)
    assert excinfo.value.code == 2
    assert f"can't be combined with the {command} command" in capsys.readouterr().err


@pytest.fixture
def other_config(tmp_path):
    config = tmp_path / "other.toml"
    config.write_text('investment_default_accounts = "from other config"\n')
    return str(config)


@pytest.mark.parametrize(
    "position",
    ["before", "before_equals", "after"],
)
def test_config_option(other_config, position):
    argv = {
        "before": ["--config", other_config, "inv"],
        "before_equals": [f"--config={other_config}", "inv"],
        "after": ["inv", "--config", other_config],
    }[position]
    with mock.patch.object(investments, "run") as mock_run:
        main.main(argv)
    # loaded before the parser was built, so it supplies the default
    assert mock_run.call_args.args[0].accounts == "from other config"
    assert settings_getter.get_setting("INVESTMENT_DEFAULT_ACCOUNTS") == (
        "from other config"
    )


def test_config_option_with_core_command(other_config):
    with mock.patch.object(ledgerbil, "run_ledgerbil") as mock_run:
        main.main(["--config", other_config, "reconcile", "-s"])
    assert mock_run.call_args.args[0].reconciled_status
    assert settings_getter.get_setting("INVESTMENT_DEFAULT_ACCOUNTS") == (
        "from other config"
    )


@pytest.mark.parametrize("argv", [["sort", "-f", "x"], ["-f", "x", "-S"]])
@pytest.mark.parametrize(
    "variable, colored", [("FORCE_COLOR", True), ("NO_COLOR", False)]
)
@mock.patch.object(ledgerbil, "run_ledgerbil")
def test_color_environment_variables(mock_run, variable, colored, argv, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.setenv(variable, "1")
    main.main(argv)
    assert Colorable.enabled is colored
