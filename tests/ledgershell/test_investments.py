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
import shlex
from unittest import mock

import pytest

from ledgerbil import __main__ as main
from ledgerbil.colorable import Colorable
from ledgerbil.ledgershell import investments

PRICES_FILE = os.path.join("lmn", "ijk")


@pytest.fixture(autouse=True)
def investment_settings(sample_settings):
    sample_settings.LEDGER_DIR = "lmn"
    sample_settings.LEDGER_FILES = ["blarg.ldg", "glurg.ldg"]
    sample_settings.PRICES_FILE = PRICES_FILE
    sample_settings.LEDGER_COMMAND = ("ledger", "--market", "--price-db", PRICES_FILE)
    sample_settings.INVESTMENT_DEFAULT_ACCOUNTS = "abc or cba"
    sample_settings.INVESTMENT_DEFAULT_END_DATE = "xyz"


NEGATIVE_WARNING = (
    'WARNING: Negative dollar amount {amount} for "{account}". This may be a data '
    "entry mistake, or because we are looking at a date range.\n\n"
)


def plain(text):
    return Colorable.get_plain_string(text)


def test_warn_negative_dollars(capsys):
    investments.warn_negative_dollars("-10", "blah")
    assert plain(capsys.readouterr().out) == NEGATIVE_WARNING.format(
        amount="-10", account="blah"
    )


def test_get_investment_command_options_defaults():
    expected = (
        ("bal",) + tuple(shlex.split("abc or cba")) + ("--no-total",) + ("--end", "xyz")
    )
    actual = investments.get_investment_command_options(
        "abc or cba",
        "xyz",
    )
    assert actual == expected


def test_get_investment_command_options_shares():
    expected = (
        ("bal",)
        + tuple(shlex.split("abc or cba"))
        + ("--no-total", "--exchange", ".")
        + ("--end", "xyz")
    )
    actual = investments.get_investment_command_options(
        "abc or cba",
        "xyz",
        shares=True,
    )
    assert actual == expected


def test_get_investment_command_options_account_with_spaces():
    expected = (
        "bal",
        "no_space",
        "with space",
        "also with spaces",
        "--no-total",
        "--exchange",
        ".",
        "--end",
        "xyz",
    )
    actual = investments.get_investment_command_options(
        """no_space "with space" 'also with spaces'""",
        "xyz",
        shares=True,
    )
    assert actual == expected


@mock.patch.object(investments, "get_ledger_output")
def test_get_lines_default_args(mock_get_ledger_output, capsys, parse_cli):
    args, _ = parse_cli("inv")
    mock_get_ledger_output.return_value = "1\n2\n3"
    lines = investments.get_lines(args)
    assert lines == ["1", "2", "3"]
    mock_get_ledger_output.assert_called_once_with(
        ("bal",) + tuple(shlex.split("abc or cba")) + ("--no-total",) + ("--end", "xyz")
    )
    assert capsys.readouterr().out == ""


@mock.patch.object(investments, "get_ledger_output")
def test_get_lines_with_args(mock_get_ledger_output, capsys, parse_cli):
    args, _ = parse_cli("inv", "--accounts", "fu bar", "--end", "ing")
    mock_get_ledger_output.return_value = "1\n2\n3"
    lines = investments.get_lines(args)
    assert lines == ["1", "2", "3"]
    mock_get_ledger_output.assert_called_once_with(
        ("bal", "fu", "bar", "--no-total", "--end", "ing")
    )
    assert capsys.readouterr().out == ""


@mock.patch.object(investments, "get_ledger_output")
def test_get_lines_shares_and_alt_defaults(
    mock_get_ledger_output, sample_settings, capsys, parse_cli
):
    sample_settings.INVESTMENT_DEFAULT_ACCOUNTS = "fu or bar"
    sample_settings.INVESTMENT_DEFAULT_END_DATE = "blarg"
    args, _ = parse_cli("inv")
    mock_get_ledger_output.return_value = "1\n2\n3"
    lines = investments.get_lines(args, shares=True)
    assert lines == ["1", "2", "3"]
    accounts = "fu or bar"
    mock_get_ledger_output.assert_called_once_with(
        ("bal",)
        + tuple(shlex.split(accounts))
        + ("--no-total", "--exchange", ".")
        + ("--end", "blarg")
    )
    assert capsys.readouterr().out == ""


@mock.patch.object(investments, "get_ledger_output")
def test_get_lines_print_command(mock_get_ledger_output, capsys, parse_cli):
    args, _ = parse_cli("inv", "--command")
    mock_get_ledger_output.return_value = "1\n2\n3"
    lines = investments.get_lines(args)
    assert lines == ["1", "2", "3"]
    mock_get_ledger_output.assert_called_once_with(
        ("bal",) + tuple(shlex.split("abc or cba")) + ("--no-total",) + ("--end", "xyz")
    )
    expected_print = (
        "ledger --market --price-db lmn/ijk -f lmn/blarg.ldg "
        "-f lmn/glurg.ldg bal abc or cba --no-total --end xyz"
    )
    assert capsys.readouterr().out == expected_print + "\n"


@mock.patch.object(investments, "get_lines")
def test_get_investment_report(mock_ledger_output, parse_cli):
    shares = [
        "            $ 189.00",
        "     1,019.897 abcdx",
        "        20.000 lmnop",
        "        15.000 qwrty",
        "         5.000 yyzxx  assets",
        "            $ 189.00",
        "     1,019.897 abcdx",
        "        20.000 lmnop     401k",
        "     1,019.897 abcdx       big co 500 idx",
        "        20.000 lmnop       bonds idx",
        "            $ 189.00       cash",
        "        15.000 qwrty     ira: glass idx",
        "         5.000 yyzxx     mutual: total idx",
    ]
    dollars = [
        "          $ 1,737.19  assets",
        "          $ 1,387.19     401k",
        "             $798.19       big co 500 idx",
        "           $  400.00       bonds idx",
        "            $ 189.00       cash",
        "            $ 150.00     ira: glass idx",
        "            $ 200.00     mutual: total idx",
    ]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    expected = """$ 1,737.19   assets
                         $ 1,387.19      401k
   1,019.897 abcdx         $ 798.19        big co 500 idx
        20.0 lmnop         $ 400.00        bonds idx
                           $ 189.00        cash
        15.0 qwrty         $ 150.00      ira: glass idx
         5.0 yyzxx         $ 200.00      mutual: total idx"""
    assert report.strip() == expected


@mock.patch.object(investments, "get_lines")
def test_get_investment_report_matching_shares_and_symbol(
    mock_ledger_output, parse_cli
):
    shares = [
        "            $ 189.00",
        "        19.796 abcdx",
        "        40.000 lmnop  assets",
        "            $ 189.00",
        "         9.898 abcdx",
        "        20.000 lmnop     401k",
        "         9.898 abcdx       big co 500 idx",
        "        20.000 lmnop       bonds idx",
        "            $ 189.00       cash",
        "         9.898 abcdx",
        "        20.000 lmnop     abc: xyz",
        "         9.898 abcdx       big co 500 idx",
        "        20.000 lmnop       bonds idx",
    ]
    dollars = [
        "          $ 2,592.87  assets",
        "          $ 1,390.94     401k",
        "            $ 801.94       big co 500 idx",
        "            $ 400.00       bonds idx",
        "            $ 189.00       cash",
        "          $ 1,201.94     abc: xyz",
        "            $ 801.94       big co 500 idx",
        "            $ 400.00       bonds idx",
    ]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    expected = """$ 2,592.87   assets
                         $ 1,390.94      401k
       9.898 abcdx         $ 801.94        big co 500 idx
        20.0 lmnop         $ 400.00        bonds idx
                           $ 189.00        cash
                         $ 1,201.94      abc: xyz
       9.898 abcdx         $ 801.94        big co 500 idx
        20.0 lmnop         $ 400.00        bonds idx"""
    assert report.strip() == expected


@mock.patch.object(investments, "get_lines")
def test_zero_dollar_amount(mock_ledger_output, parse_cli):
    shares = [
        "        10.000 abcdx",
        "       -40.000 lmnop  assets: 401k",
        "        10.000 abcdx     big co 500 idx",
        "       -40.000 lmnop     bonds idx",
    ]
    dollars = [
        "                   0  assets: 401k",
        "            $ 800.00     big co 500 idx",
        "           $ -800.00     bonds idx",
    ]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    expected = """0   assets: 401k
        10.0 abcdx         $ 800.00      big co 500 idx
       -40.0 lmnop        $ -800.00      bonds idx"""
    assert report.strip() == expected


@mock.patch.object(investments, "get_lines")
def test_get_investment_report_single_line(mock_ledger_output, parse_cli):
    shares = ["        15.000 qwrty  assets: ira: glass idx"]
    dollars = ["            $ 150.00  assets: ira: glass idx"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    expected = "15.0 qwrty         $ 150.00   assets: ira: glass idx"
    assert report.strip() == expected


@mock.patch.object(investments, "get_lines")
def test_less_than_zero(mock_ledger_output, capsys, parse_cli):
    shares = ["        -0.103 abcdx  assets: 401k: big co 500 idx"]
    dollars = ["             $ -8.31  assets: 401k: big co 500 idx"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")

    expected_report = "-0.103 abcdx          $ -8.31   assets: 401k: big co 500 idx"
    expected_print = 'Negative dollar amount -8.31 for "assets: 401k: big co 500 idx".'
    actual_report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    actual_print = plain(capsys.readouterr().out)

    assert actual_report.strip() == expected_report
    assert expected_print in actual_print


@mock.patch.object(investments, "get_lines")
def test_less_than_zero_cash(mock_ledger_output, capsys, parse_cli):
    shares = ["        $ -10.00  cash"]
    dollars = ["             $ -10.00  cash"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")

    expected_report = "$ -10.00   cash"
    expected_print = 'Negative dollar amount -10.0 for "cash".'
    actual_report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    actual_print = plain(capsys.readouterr().out)

    assert actual_report.strip() == expected_report
    assert expected_print in actual_print


@mock.patch.object(investments, "get_lines")
def test_less_than_one_share(mock_ledger_output, parse_cli):
    shares = ["         0.001 abcdx  assets: 401k: big co 500 idx"]
    dollars = ["              $ 0.08  assets: 401k: big co 500 idx"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    report = investments.Colorable.get_plain_string(
        investments.get_investment_report(args)
    )
    expected = "0.001 abcdx           $ 0.08   assets: 401k: big co 500 idx"
    assert report.strip() == expected


@mock.patch.object(investments, "get_lines")
def test_assertion_for_non_matching_shares_regex(mock_ledger_output, parse_cli):
    shares = ["bad abcdx  assets: blah: blah"]
    dollars = ["              $ 0.08  assets: 401k: big co 500 idx"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    with pytest.raises(AssertionError) as excinfo:
        investments.get_investment_report(args)
    expected = "Did not find expected account and shares: bad abcdx  assets: blah: blah"
    assert str(excinfo.value) == expected


@mock.patch.object(investments, "get_lines")
def test_assertion_for_non_matching_dollar_regex(mock_ledger_output, parse_cli):
    shares = ["         0.001 abcdx  assets: 401k: big co 500 idx"]
    dollars = ["bad assets: fu: bar"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    with pytest.raises(AssertionError) as excinfo:
        investments.get_investment_report(args)
    expected = "Did not find expected account and dollars: bad assets: fu: bar"
    assert str(excinfo.value) == expected


@mock.patch.object(investments, "get_lines")
def test_assertion_for_non_matching_accounts(mock_ledger_output, parse_cli):
    shares = ["         0.001 abcdx  assets: fu"]
    dollars = ["              $ 0.08  assets: bar"]
    mock_ledger_output.side_effect = [shares, dollars]
    args, _ = parse_cli("inv")
    with pytest.raises(AssertionError) as excinfo:
        investments.get_investment_report(args)
    expected = "Non-matching accounts. Shares:   assets: fu, Dollars:   assets: bar"
    assert str(excinfo.value) == expected


@mock.patch.object(investments, "get_lines")
def test_main(mock_get_lines, capsys):
    shares = ["        15.000 qwrty  assets: ira: glass idx"]
    dollars = ["            $ 150.00  assets: ira: glass idx"]
    mock_get_lines.side_effect = [shares, dollars]
    main.main(["inv"])
    assert plain(capsys.readouterr().out) == (
        "        15.0 qwrty         $ 150.00   assets: ira: glass idx\n"
    )


# accounts and end default to settings (investment_settings here)
INVESTMENTS_DEFAULTS = {"accounts": "abc or cba", "end": "xyz", "command": False}


INVESTMENTS_OPTIONS = [
    ([], {}),
    (["-a", "blah or blarg"], {"accounts": "blah or blarg"}),
    (["--accounts", "fu or bar"], {"accounts": "fu or bar"}),
    (["-e", "yesterday"], {"end": "yesterday"}),
    (["--end", "2017/10/05"], {"end": "2017/10/05"}),
    (["-c"], {"command": True}),
    (["--command"], {"command": True}),
]


@pytest.mark.parametrize(
    "argv, changes",
    INVESTMENTS_OPTIONS,
    ids=[" ".join(argv) or "defaults" for argv, _ in INVESTMENTS_OPTIONS],
)
def test_options(parse_cli, argv, changes):
    args, _ = parse_cli("inv", *argv)
    assert {name: getattr(args, name) for name in INVESTMENTS_DEFAULTS} == (
        INVESTMENTS_DEFAULTS | changes
    )
