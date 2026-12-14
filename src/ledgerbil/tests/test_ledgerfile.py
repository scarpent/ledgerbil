import datetime
import sys
from textwrap import dedent
from unittest import mock

import pytest

from .. import ledgerfile  # noqa: F401 (is used in patch)
from ..ledgerbilexceptions import LdgReconcilerError
from ..ledgerfile import LedgerFile
from ..ledgerthing import LedgerThing
from . import filetester as FT
from .helpers import Redirector


@mock.patch(__name__ + ".ledgerfile.open")
@mock.patch(__name__ + ".ledgerfile.print")
def test_file_problem(mock_print, mock_open):
    mock_open.side_effect = IOError("fubar")
    with pytest.raises(SystemExit) as excinfo:
        LedgerFile("blarg")
    assert str(excinfo.value) == "-1"
    mock_print.assert_called_once_with("error: fubar", file=sys.stderr)
    mock_open.assert_called_once_with("blarg", "r+")


class FileParsingOnInit(Redirector):
    def test_parsed_file_unchanged_via_print(self):
        """file output after parsing should be identical to input"""
        expected = FT.read_file(FT.round_trip_file)
        lfile = LedgerFile(FT.round_trip_file)
        lfile.print_file()
        self.redirect.seek(0)
        assert self.redirect.read() == expected
        assert lfile.rec_account_matched is None


def test_parsed_file_unchanged_via_write():
    """file output after parsing should be identical to input"""
    expected = FT.read_file(FT.round_trip_file)
    with FT.temp_file(expected) as templedgerfile:
        lfile = LedgerFile(templedgerfile)
        lfile.write_file()
        actual = FT.read_file(templedgerfile)
    assert expected == actual


def test_count_initial_non_transaction():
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
    with FT.temp_file(testdata) as templedgerfile:
        lfile = LedgerFile(templedgerfile)

    assert len(lfile.things) == 2


def test_count_initial_transaction():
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
    with FT.temp_file(testdata) as templedgerfile:
        lfile = LedgerFile(templedgerfile)

    assert len(lfile.things) == 2


def test_assigned_thing_numbers():
    """thing numbers added in sequence starting at one"""
    testdata = dedent("""\
        ; blah
        ; blah blah blah
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-50
    """)
    with FT.temp_file(testdata) as templedgerfile:
        lfile = LedgerFile(templedgerfile)

    thing = LedgerThing(
        [
            "2011/01/01 beezlebub",
            "    assets: soul",
            "    liabilities: credit card  $666",
        ]
    )
    lfile.add_things([thing])
    assert len(lfile.things) == 3


def test_initial_non_transaction_date():
    """1st thing in file is a non-transaction, has default date"""
    with FT.temp_file("blah\nblah blah blah") as templedgerfile:
        lfile = LedgerFile(templedgerfile)

    # non-transaction dates are only populated with sort
    lfile.sort()
    assert lfile.things[0].thing_date == LedgerFile.STARTING_DATE


def test_later_non_transaction_date():
    """later non-transaction things inherit preceding thing date"""
    testdata = dedent("""\
        2013/05/06 payee name
            expenses: misc
            liabilities: credit card  $-1
        2013/05/07 payee name
            expenses: misc
            liabilities: credit card  $-2
        """)
    with FT.temp_file(testdata) as templedgerfile:
        lfile = LedgerFile(templedgerfile)

    lfile.add_thing_from_lines(["; blah blah blah", "; and so on..."])
    # non-transaction dates are only populated with sort
    lfile.sort()
    assert lfile.things[0].thing_date == datetime.date(2013, 5, 6)
    assert lfile.things[1].thing_date == datetime.date(2013, 5, 7)
    assert lfile.things[2].thing_date == datetime.date(2013, 5, 7)


def test_already_sorted_file_unchanged():
    """file output after sorting is identical to sorted input"""
    expected = FT.read_file(FT.round_trip_file)
    with FT.temp_file(expected) as templedgerfile:
        lfile = LedgerFile(templedgerfile)
        lfile.sort()
        lfile.write_file()
        actual = FT.read_file(templedgerfile)

    assert actual == expected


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

    assert FT.read_file(journal) == dedent("""\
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


def test_sorting_by_date_and_thing_number():
    with FT.temp_file("") as templedgerfile:
        lfile = LedgerFile(templedgerfile)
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


def test_reconciler_multiple_matches_across_transactions(ledger_file):
    # individual checking transactions ok, but multiple across file
    journal = ledger_file("""\
        2016/10/22 payee
            e: category
            a: checking down                        $-10

        2016/10/22 blah
            e: blah
            a: checking up                          $-25
        """)
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerFile(journal, "checking")
    expected = (
        "More than one matching account:\n    a: checking down\n    a: checking up"
    )
    assert str(excinfo.value) == expected


def test_reconciler_multiple_matches_within_transaction(ledger_file):
    # multiple matches within a single transaction
    journal = ledger_file("""\
        2016/10/22 aigh
            e: blarg
            a: cash in                              $-25
            a: cash out                             $-25
        """)
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerFile(journal, "cash")
    expected = "More than one matching account:\n    a: cash in\n    a: cash out"
    assert str(excinfo.value) == expected
