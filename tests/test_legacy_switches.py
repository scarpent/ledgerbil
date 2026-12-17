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

"""The deprecated legacy switches: -f -S -r -R -s -n with no command.

The private fork dropped this form; this repo keeps it, exactly as it
was, with no ledgerbil.toml file defaults. What the subcommands share
with it is tested in test_ledgerbil.py, and its parsing in test_main.py;
this file covers running it, and the checks only it needs.
"""

from pathlib import Path
from textwrap import dedent
from unittest import mock

import pytest

from ledgerbil import __main__ as main
from ledgerbil import ledgerbil, settings_getter
from ledgerbil.ledgerbilexceptions import ERROR_RETURN_VALUE

from .test_ledgerbil import BAD_SCHEDULE_CONFIG_ERROR, SORTED, UNSORTED
from .test_schedulefile import schedule_testdata


def read(path):
    return Path(path).read_text(encoding="utf-8")


def test_file_alone_leaves_it_unchanged(ledger_file):
    journal = ledger_file(UNSORTED)
    main.main(["--file", journal])
    assert read(journal) == dedent(UNSORTED)


def test_sort(ledger_file):
    journal = ledger_file(UNSORTED)
    main.main(["--file", journal, "--sort"])
    assert read(journal) == dedent(SORTED)


def test_next_scheduled_date(ledger_file, capsys):
    schedule = ledger_file(schedule_testdata, "schedule.ldg")
    main.main(["-n", "-s", schedule])
    assert capsys.readouterr().out == "2007/07/07\n"


def test_scheduler_error(ledger_file, capsys):
    schedule = ledger_file(";; scheduler enter 321 days", "schedule.ldg")
    journal = ledger_file("")
    assert main.main(["--schedule", schedule, "-f", journal]) == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == BAD_SCHEDULE_CONFIG_ERROR


def test_reconciled_status():
    with mock.patch.object(ledgerbil, "reconciled_status") as reconciled_status:
        main.main(["--reconciled-status"])
    reconciled_status.assert_called_once_with()


@pytest.mark.parametrize(
    "argv, message",
    [
        (["--next-scheduled-date"], "error: -s/--schedule is required\n"),
        (["--sort"], "error: -f/--file is required\n"),
    ],
    ids=["next date without schedule", "no file"],
)
def test_required_switches(argv, message, sample_settings, capsys):
    # the subcommands would take these from ledgerbil.toml; this form doesn't
    assert sample_settings.JOURNAL_FILE and sample_settings.SCHEDULE_FILE
    assert main.main(argv) == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == message


def test_reconcile_takes_precedence_over_schedule_and_sort(ledger_file):
    schedule = ledger_file(schedule_testdata, "schedule.ldg")
    journal = ledger_file(UNSORTED)
    with (
        mock.patch.object(ledgerbil, "matching_account_found", return_value=True),
        mock.patch.object(ledgerbil, "run_reconciler") as run_reconciler,
        mock.patch.object(ledgerbil, "run_scheduler") as run_scheduler,
    ):
        main.main(["-f", journal, "-s", schedule, "-r", "abc", "-S"])
    run_reconciler.assert_called_once()
    run_scheduler.assert_not_called()
    assert read(journal) == dedent(UNSORTED)


def test_parsed():
    with mock.patch.object(ledgerbil, "run_ledgerbil", return_value=3) as run:
        assert main.main(["-r", "blah", "-f", "fubar", "-f", "two"]) == 3
    args = run.call_args.args[0]
    assert args.subcommand is None
    assert args.reconcile == "blah"
    assert args.file == ["fubar", "two"]


def test_returns_error_code():
    assert main.main(["-r", "borogoves"]) == ERROR_RETURN_VALUE


def test_unrecognized_argument():
    with pytest.raises(SystemExit) as excinfo:
        main.main(["-f", "fubar", "--bogus"])
    assert excinfo.value.code == 2


def test_config_option(tmp_path):
    config = tmp_path / "other.toml"
    config.write_text('investment_default_accounts = "from other config"\n')
    with mock.patch.object(ledgerbil, "run_ledgerbil") as run:
        main.main(["--config", str(config), "-R"])
    assert run.call_args.args[0].reconciled_status
    assert settings_getter.get_setting("INVESTMENT_DEFAULT_ACCOUNTS") == (
        "from other config"
    )
