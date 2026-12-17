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

import datetime
from pathlib import Path
from textwrap import dedent

import pytest

from ledgerbil.ledgerbilexceptions import LdgReconcilerError
from ledgerbil.ledgerfile import LedgerFile
from ledgerbil.ledgerthing import LedgerThing

# a realistic journal: parsing then printing/writing it must reproduce it exactly
ROUND_TRIP_FILE = Path(__file__).parent / "files" / "round-trip.ledger"
ROUND_TRIP = ROUND_TRIP_FILE.read_text(encoding="utf-8")


def test_file_problem(tmp_path, capsys):
    missing = tmp_path / "missing.ledger"
    with pytest.raises(SystemExit) as excinfo:
        LedgerFile(str(missing))
    assert excinfo.value.code == -1
    assert capsys.readouterr().err == (
        f"error: [Errno 2] No such file or directory: '{missing}'\n"
    )


# parsing then printing, writing, or sorting an already sorted file
# reproduces the file exactly


def test_round_trip_print(capsys):
    lfile = LedgerFile(str(ROUND_TRIP_FILE))
    lfile.print_file()
    assert capsys.readouterr().out == ROUND_TRIP
    assert lfile.rec_account_matched is None


@pytest.mark.parametrize("sort", [False, True], ids=["write", "sort and write"])
def test_round_trip_write(ledger_file, sort):
    journal = ledger_file(ROUND_TRIP)
    lfile = LedgerFile(journal)
    if sort:
        lfile.sort()
    lfile.write_file()
    assert Path(journal).read_text(encoding="utf-8") == ROUND_TRIP


def test_count_initial_non_transaction(ledger_file):
    """counts initial non-transaction (probably a comment)
    first two comment lines are thing_number 0, rest are #1
    thing_counter will then be at #1"""
    testdata = dedent("""\
        ; blah
        ; blah blah blah
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-50
    """)
    lfile = LedgerFile(ledger_file(testdata))

    assert len(lfile.things) == 2


def test_count_initial_transaction(ledger_file):
    testdata = dedent("""\
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-50
        ; blah blah blah this is lumped with previous as thing_number 0
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-50
        2013/02/30 invalid date (bonus test for thing date checking cov)
            (will be lumped with previous; note is invalid ledger file...)
        """)
    lfile = LedgerFile(ledger_file(testdata))

    assert len(lfile.things) == 2


def test_assigned_thing_numbers(ledger_file):
    """the leading comment is thing 0; numbers then go up in sequence"""
    testdata = dedent("""\
        ; blah
        ; blah blah blah
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-50
    """)
    lfile = LedgerFile(ledger_file(testdata))

    thing = LedgerThing(
        [
            "2011/01/01 beezlebub",
            "    assets: soul",
            "    liabilities: credit card  $666",
        ]
    )
    lfile.add_things([thing])
    assert [thing.thing_number for thing in lfile.things] == [0, 1, 2]


def test_initial_non_transaction_date(ledger_file):
    """1st thing in file is a non-transaction, has default date"""
    lfile = LedgerFile(ledger_file("blah\nblah blah blah"))

    # non-transaction dates are only populated with sort
    lfile.sort()
    assert lfile.things[0].thing_date == LedgerFile.STARTING_DATE


def test_later_non_transaction_date(ledger_file):
    """later non-transaction things inherit preceding thing date"""
    testdata = dedent("""\
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-1
        2013/05/07 payee name
            expenses: misc
            liabilities: credit card  $-2
        """)
    lfile = LedgerFile(ledger_file(testdata))

    lfile.add_thing_from_lines(["; blah blah blah", "; and so on..."])
    # non-transaction dates are only populated with sort
    lfile.sort()
    assert lfile.things[0].thing_date == datetime.date(2013, 5, 6)
    assert lfile.things[1].thing_date == datetime.date(2013, 5, 7)
    assert lfile.things[2].thing_date == datetime.date(2013, 5, 7)


def test_sorting(ledger_file):
    """Leading non-transactions stay put; same-date transactions keep their order."""
    journal = ledger_file("""\
        ; * * * * * * * * * * * * * * * * * * * *
        ; *           ledger: sorting           *
        ; * * * * * * * * * * * * * * * * * * * *

        account equity
        account equity: opening balances

        2013/03/30 (1500) flubbery
            expenses: misc: shrubberies
            expenses: misc: tools                   $5.12
            assets: cash                            $-18.16

        2013/03/25 abc store
            expenses: leisure: games
            liabilities: credit card                $-11.21

        2013/01/01 opening balance
            assets: cash                            $50
            equity: opening balances

        2013/01/01 opening balance
            liabilities: credit card                $-75
            equity: opening balances

        """)
    lfile = LedgerFile(journal)
    lfile.sort()
    lfile.write_file()

    assert Path(journal).read_text(encoding="utf-8") == dedent("""\
        ; * * * * * * * * * * * * * * * * * * * *
        ; *           ledger: sorting           *
        ; * * * * * * * * * * * * * * * * * * * *

        account equity
        account equity: opening balances

        2013/01/01 opening balance
            assets: cash                            $50
            equity: opening balances

        2013/01/01 opening balance
            liabilities: credit card                $-75
            equity: opening balances

        2013/03/25 abc store
            expenses: leisure: games
            liabilities: credit card                $-11.21

        2013/03/30 (1500) flubbery
            expenses: misc: shrubberies
            expenses: misc: tools                   $5.12
            assets: cash                            $-18.16

        """)


def test_sorting_by_date_and_thing_number(ledger_file):
    lfile = LedgerFile(ledger_file(""))
    lfile.add_thing_from_lines(["2018/12/28 apple"])
    lfile.things[-1].thing_number = 5
    lfile.add_thing_from_lines(["2018/12/28 banana"])
    lfile.things[-1].thing_number = 4
    lfile.add_thing_from_lines(["2017/12/27 carrot"])
    lfile.things[-1].thing_number = 3
    lfile.add_thing_from_lines(["2017/12/27 dill"])
    lfile.things[-1].thing_number = 1
    lfile.add_thing_from_lines(["2017/12/27 eggplant"])
    lfile.things[-1].thing_number = 2
    lfile.sort()

    expected_payees = ["dill", "eggplant", "carrot", "banana", "apple"]
    for thing, expected in zip(lfile.things, expected_payees, strict=True):
        assert thing.payee == expected


@pytest.mark.parametrize(
    "account, matches",
    [
        ("checking", ["checking down", "checking up"]),  # across transactions
        ("cash", ["cash in", "cash out"]),  # within a transaction
    ],
)
def test_reconciler_multiple_matches(ledger_file, account, matches):
    journal = ledger_file("""\
        2016/10/22 payee
            e: category
            a: checking down                        $-10

        2016/10/22 blah
            e: blah
            a: checking up                          $-25

        2016/10/22 aigh
            e: blarg
            a: cash in                              $-25
            a: cash out                             $-25
        """)
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerFile(journal, account)
    assert str(excinfo.value) == "More than one matching account:\n" + "\n".join(
        f"    a: {match}" for match in matches
    )
