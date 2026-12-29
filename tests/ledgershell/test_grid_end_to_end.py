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

# These tests actually run ledger for a bit of integration testing.
# We'll try to have test_grid.py continue to test 100% of grid.py.
from pathlib import Path
from textwrap import dedent

import pytest

from ledgerbil import settings_getter
from ledgerbil.colorable import Colorable
from ledgerbil.ledgershell import grid

pytestmark = pytest.mark.ledger

LEDGER = "ledger"


@pytest.fixture(autouse=True)
def grid_ledger(sample_settings):
    sample_settings.LEDGER_COMMAND = (LEDGER,)
    sample_settings.LEDGER_DIR = str(Path(__file__).parent / "files")
    sample_settings.LEDGER_FILES = ["grid-end-to-end.ldg"]
    sample_settings.NETWORTH_ACCOUNTS = settings_getter.defaults["NETWORTH_ACCOUNTS"]
    sample_settings.DATE_FORMAT_MONTH = settings_getter.defaults["DATE_FORMAT_MONTH"]


def test_get_grid_report_flat_report_expenses(golden, parse_cli):
    args, ledger_args = parse_cli("grid", "expenses", "--sort", "row", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    golden(report)


def test_get_grid_report_flat_report_transposed(golden, parse_cli):
    args, ledger_args = parse_cli("grid", "food")
    report = grid.get_grid_report(args, ledger_args)
    golden(report)


def test_get_grid_report_flat_report_expenses_monthly(golden, parse_cli):
    args, ledger_args = parse_cli(
        "grid", "expenses", "--sort", "row", "--month", "--transpose"
    )
    report = grid.get_grid_report(args, ledger_args)
    golden(report)


def test_get_grid_report_flat_report_single_column(parse_cli):
    args, ledger_args = parse_cli("grid", "food", "--period", "2018", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    expected = (
        "          2018\n"
        "       $ 57.40  expenses: food: groceries\n"
        "       $ 42.17  expenses: food: dining out\n"
        "  ------------\n"
        "       $ 99.57\n"
    )
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_flat_report_single_column_transposed(parse_cli):
    args, ledger_args = parse_cli("grid", "food", "--period", "2018")
    report = grid.get_grid_report(args, ledger_args)
    expected = (
        "     expenses:     expenses:              \n"
        "         food:         food:              \n"
        "     groceries    dining out         Total\n"
        "       $ 57.40       $ 42.17       $ 99.57  2018\n"
    )
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_flat_report_single_row(parse_cli):
    args, ledger_args = parse_cli("grid", "groceries", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    expected = (
        "          2017          2018         Total\n"
        "       $ 34.63       $ 57.40       $ 92.03  expenses: food: groceries\n"
    )
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_flat_report_single_row_transposed(parse_cli):
    args, ledger_args = parse_cli("grid", "groceries")
    report = grid.get_grid_report(args, ledger_args)
    expected = (
        "     expenses:\n"
        "         food:\n"
        "     groceries\n"
        "       $ 34.63  2017\n"
        "       $ 57.40  2018\n"
        "  ------------\n"
        "       $ 92.03\n"
    )
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_flat_report_single_row_and_column(parse_cli):
    args, ledger_args = parse_cli(
        "grid", "groceries", "--period", "2018", "--transpose"
    )
    report = grid.get_grid_report(args, ledger_args)
    expected = "          2018\n       $ 57.40  expenses: food: groceries\n"
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_flat_report_payees(parse_cli):
    args, ledger_args = parse_cli("grid", "--payees", "expenses", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    assert Colorable.get_plain_string(report) == (
        "          2017          2018         Total\n"
        "      $ 690.66        $ 0.00      $ 690.66  johnny paycheck\n"
        "       $ 44.63       $ 57.40      $ 102.03  food and stuff\n"
        "        $ 0.00       $ 42.17       $ 42.17  jurassic fork\n"
        "        $ 0.00       $ 23.87       $ 23.87  gas n go\n"
        "  ------------  ------------  ------------\n"
        "      $ 735.29      $ 123.44      $ 858.73\n"
    )


def test_get_grid_report_csv_report_all(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    assert Colorable.get_plain_string(report) == (
        ",2017,2018,Total\n"
        "assets: checking,1241.67,0,1241.67\n"
        "expenses: healthcare: medical insurance,231.89,0,231.89\n"
        "assets: 401k: cash,189.0,0,189.0\n"
        "expenses: taxes: federal,171.46,0,171.46\n"
        "expenses: taxes: social security,130.2,0,130.2\n"
        "expenses: taxes: state,126.66,0,126.66\n"
        "expenses: food: groceries,34.63,57.4,92.03\n"
        "expenses: food: dining out,0,42.17,42.17\n"
        "assets: fsa,41.67,0,41.67\n"
        "expenses: taxes: medicare,30.45,0,30.45\n"
        "expenses: car: gas,0,17.37,17.37\n"
        "expenses: home: stuff: in,10.0,0,10.0\n"
        "expenses: car: maintenance,0,6.5,6.5\n"
        "assets: checking out,-11.76,0,-11.76\n"
        "i: wages: employer match,-63.0,0,-63.0\n"
        "liabilities: credit card: mega,-32.87,-123.44,-156.31\n"
        "i: wages: gross pay,-2100.0,0,-2100.0\n"
        "Total,0.0,0.0,0.0\n"
    )


def test_get_grid_report_csv_report_transposed(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "food")
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,expenses: food: groceries,expenses: food: dining out,Total
        2017,34.63,0,34.63
        2018,57.4,42.17,99.57
        Total,92.03,42.17,134.2
    """)
    assert report == expected


def test_get_grid_report_csv_report_single_column(parse_cli):
    args, ledger_args = parse_cli(
        "grid", "--csv", "--period", "2018", "food", "--transpose"
    )
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,2018
        expenses: food: groceries,57.4
        expenses: food: dining out,42.17
        Total,99.57
    """)
    assert report == expected


def test_get_grid_report_csv_report_single_column_transposed_to_single_row(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "--period", "2018", "food")
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,expenses: food: groceries,expenses: food: dining out,Total
        2018,57.4,42.17,99.57
    """)
    assert report == expected


def test_get_grid_report_csv_report_single_row(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "groceries", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,2017,2018,Total
        expenses: food: groceries,34.63,57.4,92.03
    """)
    assert report == expected


def test_get_grid_report_csv_report_single_row_transposed_to_single_column(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "groceries")
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,expenses: food: groceries
        2017,34.63
        2018,57.4
        Total,92.03
    """)
    assert report == expected


def test_get_grid_report_csv_report_single_row_and_column(parse_cli):
    args, ledger_args = parse_cli(
        "grid", "--csv", "groceries", "--period", "2018", "--transpose"
    )
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,2018
        expenses: food: groceries,57.4
    """)
    assert report == expected


def test_get_grid_report_csv_report_single_row_and_column_transposed(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "groceries", "--period", "2018")
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,expenses: food: groceries
        2018,57.4
    """)
    assert report == expected


def test_get_grid_report_csv_total_only(parse_cli):
    args, ledger_args = parse_cli(
        "grid", "--csv", "food", "--total-only", "--transpose"
    )
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,Total
        expenses: food: groceries,92.03
        expenses: food: dining out,42.17
        Total,134.2
    """)
    assert report == expected


def test_get_grid_report_csv_total_only_transposed(parse_cli):
    args, ledger_args = parse_cli("grid", "--csv", "food", "--total-only")
    report = grid.get_grid_report(args, ledger_args)
    expected = dedent("""\
        ,expenses: food: groceries,expenses: food: dining out,Total
        Total,92.03,42.17,134.2
    """)
    assert report == expected


def test_get_grid_report_networth_flat_report(parse_cli):
    args, ledger_args = parse_cli("grid", "--net-worth", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    expected = "          2017          2018\n    $ 1,427.71    $ 1,304.27  net worth\n"
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_networth_flat_report_transposed(parse_cli):
    args, ledger_args = parse_cli("grid", "--net-worth")
    report = grid.get_grid_report(args, ledger_args)
    expected = "     net worth\n    $ 1,427.71  2017\n    $ 1,304.27  2018\n"
    assert Colorable.get_plain_string(report) == expected


def test_get_grid_report_networth_flat_report_different_date_format(
    sample_settings, parse_cli
):
    sample_settings.DATE_FORMAT_MONTH = "%Y-%m"
    args, ledger_args = parse_cli(
        "grid", "--net-worth", "--month", "--begin", "2017/01", "--end", "2018"
    )
    report = grid.get_grid_report(args, ledger_args)
    expected = "     net worth\n    $ 1,439.47  2017-11\n    $ 1,427.71  2017-12\n"
    assert Colorable.get_plain_string(report) == expected


def test_empty_months_at_either_end_are_left_out(
    ledger_file, sample_settings, parse_cli
):
    """But not the ones in between"""
    path = ledger_file("""\
        2018/03/05 fruit stand
            e: fruit                    $5.00
            a: cash

        2018/05/05 fruit stand
            e: fruit                    $7.00
            a: cash
        """)
    sample_settings.LEDGER_FILES = [path]
    args, ledger_args = parse_cli(
        "grid", "e:", "--month", "--begin", "2018/01", "--end", "2018/08"
    )
    names, _ = grid.get_period_names(args, ledger_args, "month")
    assert names == ("2018/03", "2018/04", "2018/05")


def test_payees_leave_out_changes_in_market_value(ledger_file, sample_settings):
    """Ledger 3.5.0 lists them unless it's told not to"""
    path = ledger_file("""\
        P 2018/01/01 abc $10.00
        P 2018/02/01 abc $15.00

        2018/01/01 opening balance
            a: fund                     2 abc @ $10.00
            equity

        2018/02/05 fruit stand
            a: fund                     1 abc @ $15.00
            a: cash
        """)
    sample_settings.LEDGER_FILES = [path]
    assert grid.get_column_payees("2018", ("fund", "--market")) == {
        "opening balance": 20,
        "fruit stand": 15,
    }


def test_get_grid_report_networth_csv(parse_cli):
    args, ledger_args = parse_cli("grid", "--net-worth", "--csv", "--transpose")
    report = grid.get_grid_report(args, ledger_args)
    expected = ",2017,2018\n    $ 1,427.71    $ 1,304.27  net worth\n"
    expected = dedent("""\
        ,2017,2018
        net worth,1427.71,1304.27
    """)
    assert Colorable.get_plain_string(report) == expected


def test_get_column_accounts_parent_and_child(sample_settings, ledger_file, capfd):
    """each account has its own amount, without its subaccounts"""
    journal = ledger_file("""\
        2020/01/01 test
            expenses: parent                       $100
            expenses: parent: child                 $20
            expenses: parent: child: baby            $5
            expenses: parent: child2                 $3
            assets: cash
        """)
    sample_settings.LEDGER_DIR = str(Path(journal).parent)
    sample_settings.LEDGER_FILES = [Path(journal).name]

    assert grid.get_column_accounts("2020", ("expenses",)) == {
        "expenses: parent": 100,
        "expenses: parent: child": 20,
        "expenses: parent: child: baby": 5,
        "expenses: parent: child2": 3,
    }
    assert grid.get_column_accounts("2020", ("expenses",), depth=2) == {
        "expenses: parent": 128
    }
    # no warning of a difference from ledger's total
    assert capfd.readouterr().err == ""
