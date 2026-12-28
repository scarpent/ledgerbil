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

"""The reconciled-status report: cached balances versus ledger."""

from pathlib import Path
from textwrap import dedent
from unittest import mock

import pytest

from ledgerbil import reconciler, util
from ledgerbil.ledgershell.util import OWN_AMOUNTS


@pytest.fixture(autouse=True)
def aliases(sample_settings):
    sample_settings.ACCOUNT_ALIASES = {r"^sna:": "snafu:", r"^fu:": "fubar:"}


@pytest.mark.parametrize(
    "test_input, expected",
    [
        (("a", "b", "c", "d"), "         a             b             c  d"),
        (("a", 2.0, 0, "d"), "         a           2.0             0  d"),
    ],
)
def test_print_reconciled_status_line(test_input, expected, capsys):
    reconciler.print_reconciled_status_line(*test_input)
    assert capsys.readouterr().out == expected + "\n"


@pytest.mark.parametrize(
    "test_input, expected",
    [
        ("fu: blah", "fubar: blah"),
        ("sna: glarg", "snafu: glarg"),
        ("ra: dar", "ra: dar"),
    ],
)
def test_get_expanded_account_name(test_input, expected):
    assert reconciler.get_expanded_account_name(test_input) == expected


def test_get_expanded_account_name_aliases_not_defined(sample_settings):
    del sample_settings.ACCOUNT_ALIASES
    assert reconciler.get_expanded_account_name("abc: def") == "abc: def"


@pytest.mark.parametrize(
    "accounts, count",
    [
        ({"a": reconciler.ReconData("fu: bar", "1997/01/01", 10.0, 10.0)}, 1),
        ({}, 0),
    ],
    ids=["one account", "no accounts"],
)
def test_reconciled_status_report_no_mismatches(accounts, count, capsys):
    assert reconciler.reconciled_status_report(accounts) is None
    assert capsys.readouterr().out == (
        "Previous balances match cleared balances from ledger "
        f"for {count} accounts found in reconciler cache.\n"
    )


def test_reconciled_status_report_mismatch(capsys, golden):
    accounts = {
        "fu: bar": reconciler.ReconData("f: bar", "1997/01/01", 10.0, 10.0),
        "abc: def": reconciler.ReconData("a: def", "2007/07/07", 15.0, 10.0),
    }
    reconciler.reconciled_status_report(accounts)
    out, err = capsys.readouterr()
    golden(out)
    assert err == (
        "Accounts found in reconciler cache with differing amounts "
        "between previous balance and cleared balance from ledger.\n"
    )


def test_reconciled_status_report_mismatch_return_value():
    accounts = {
        "fu: bar": reconciler.ReconData("f: bar", "1997/01/01", 10.0, 10.0),
        "abc: def": reconciler.ReconData("a: def", "2007/07/07", 15.0, 10.0),
    }
    assert reconciler.reconciled_status_report(accounts) == util.ERROR_RETURN_VALUE

    # TODO: Would like also to have a test in test_ledgerbil.py that confirms this
    #       propagates back to command line...


@mock.patch.object(reconciler, "get_reconciler_cache")
def test_get_accounts_reconciled_data(mock_get_cache):
    mock_get_cache.return_value = {
        "a: 401k: big co 500 idx": {},  # not sure if can happen
        "a: 401k: bonds idx": {  # account has been reconciled
            "ending_balance": -59.0,
            "ending_date": "2018/01/16",
            "previous_balance": 22.357,
            "previous_date": "2018/01/16",
        },
        # account reconciling in progress, never fully reconciled
        "fu: glurg": {  # alias fu: = expanded fubar:
            "ending_balance": 500.0,
            "ending_date": "2018/07/13",
        },
        # shares example although we don't care about this for recon status
        "a: ira: glass idx": {
            "previous_balance": 15.0,
            "previous_date": "2018/07/15",
            "shares": True,
        },
    }
    accounts = reconciler.get_accounts_reconciled_data()
    expected = {
        "a: 401k: big co 500 idx": reconciler.ReconData(
            account="a: 401k: big co 500 idx",
            previous_date="-",
            previous_balance=0,
            ledger_balance=0,
        ),
        "a: 401k: bonds idx": reconciler.ReconData(
            account="a: 401k: bonds idx",
            previous_date="2018/01/16",
            previous_balance=22.357,
            ledger_balance=0,
        ),
        "fubar: glurg": reconciler.ReconData(
            account="fu: glurg", previous_date="-", previous_balance=0, ledger_balance=0
        ),
        "a: ira: glass idx": reconciler.ReconData(
            account="a: ira: glass idx",
            previous_date="2018/07/15",
            previous_balance=15.0,
            ledger_balance=0,
        ),
    }
    assert accounts == expected


@mock.patch.object(reconciler, "get_ledger_output")
@mock.patch.object(reconciler, "reconciled_status_report")
@mock.patch.object(reconciler, "get_accounts_reconciled_data")
def test_reconciled_status(mock_get_accounts, mock_status_report, mock_ledger_output):
    # 'x: y' account with a 0 previous balance tests where ledger won't return
    # a balance line for it so that we need to check if the account is in the
    # ledger_balances dictionary.
    accounts = {
        "fu: bar": reconciler.ReconData("f: bar", "1997/01/01", 10.0, 0),
        "abc: def": reconciler.ReconData("a: def", "2007/07/07", 15.0, 0),
        "x: y": reconciler.ReconData("x: y", "2012/09/09", 0.0, 0),
    }
    mock_get_accounts.return_value = accounts
    mock_ledger_output.return_value = dedent("""\
        1.234 abc  fu: bar
        $ -98.76 abc: def""")

    reconciler.reconciled_status()

    mock_ledger_output.assert_called_once_with(
        (
            "balance",
            "--cleared",
            "--no-total",
            "--flat",
            "--exchange",
            ".",
            *OWN_AMOUNTS,
        )
    )

    accounts["fu: bar"].ledger_balance = 1.234
    accounts["abc: def"].ledger_balance = -98.76
    mock_status_report.assert_called_once_with(accounts)


@mock.patch.object(reconciler, "get_ledger_output")
@mock.patch.object(reconciler, "get_accounts_reconciled_data")
def test_reconciled_status_no_previously_reconciled(
    mock_get_accounts_reconciled_data, mock_get_ledger_output, capsys
):
    accounts = {"fu: bar": reconciler.ReconData("f: bar", "-", 0, 0)}
    mock_get_accounts_reconciled_data.return_value = accounts

    reconciler.reconciled_status()

    assert capsys.readouterr().out == "No previously reconciled accounts found\n"
    assert not mock_get_ledger_output.called


@mock.patch.object(reconciler, "reconciled_status_report")
@mock.patch.object(reconciler, "get_ledger_output")
@mock.patch.object(reconciler, "get_accounts_reconciled_data")
def test_reconciled_status_no_cleared_balance_for_previously_reconciled(
    mock_get_accounts_reconciled_data, mock_get_ledger_output, mock_status_report
):
    # This test covers the exceedingly unlikely event that we have a previous
    # balance in reconciler cache, but no --cleared balances. We don't want to
    # blow up accessing a None. We'll still accurately report a problem with
    # the balance in the report.
    accounts = {"fu: bar": reconciler.ReconData("f: bar", "1997/01/01", 10.0, 0.0)}
    mock_get_accounts_reconciled_data.return_value = accounts
    mock_get_ledger_output.return_value = ""

    reconciler.reconciled_status()

    mock_status_report.assert_called_once_with(accounts)


@pytest.mark.ledger
@mock.patch.object(reconciler, "reconciled_status_report")
@mock.patch.object(reconciler, "get_accounts_reconciled_data")
def test_reconciled_status_parent_and_child(
    mock_get_accounts, mock_status_report, sample_settings, ledger_file
):
    """an account's balance shouldn't include its subaccounts"""
    journal = ledger_file("""\
        2020/01/01 * test
            a: savings                             $300
            a: savings: vacation                    $50
            income
        """)
    sample_settings.LEDGER_COMMAND = ("ledger",)
    sample_settings.LEDGER_DIR = str(Path(journal).parent)
    sample_settings.LEDGER_FILES = [Path(journal).name]
    accounts = {
        "a: savings": reconciler.ReconData("a: savings", "2020/01/01", 300.0),
        "a: savings: vacation": reconciler.ReconData(
            "a: savings: vacation", "2020/01/01", 50.0
        ),
    }
    mock_get_accounts.return_value = accounts

    reconciler.reconciled_status()

    mock_status_report.assert_called_once_with(accounts)
    assert accounts["a: savings"].ledger_balance == 300
    assert accounts["a: savings: vacation"].ledger_balance == 50
