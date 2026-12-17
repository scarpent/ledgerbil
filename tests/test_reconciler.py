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

"""The interactive reconciler: parsing, listing, mark/unmark and errors."""

from datetime import date
from textwrap import dedent
from unittest import mock

import pytest

from ledgerbil import reconciler
from ledgerbil.ledgerbilexceptions import LdgReconcilerError
from ledgerbil.ledgerfile import LedgerFile
from ledgerbil.reconciler import (
    Reconciler,
    run_reconciler,
)


@pytest.fixture(autouse=True)
def today(clock):
    clock.today = date(2026, 1, 15)


next_week = "2026/01/22"  # in the future, as of today above
testdata = dedent(f"""\
    2016/10/01 flibble
        e: smurg
        a: credit       $-11
        a: credit       $-22

    2016/10/26 one
        e: blurg
      * a: cash         $-10

    2016/10/26 one point five
        e: blurg
      * a: cash         $-5

    2016/10/27 two
        e: meep
        a: cash         $-20

    2016/10/27 two pt five
        e: meep 2
      ! a: cash         $-2.12

    2016/10/27 two point zwib
        i: jsdklfjsdlkjflksdjfklsd
        a: checking     $550

    {next_week} three
        e: fweep
      ! a: cash         $-30

    {next_week} four
        e: snurp
        a: cash         $-40
    """)


def assert_equal_floats(float1, float2, decimals=2):
    assert f"{float1:.{decimals}f}" == f"{float2:.{decimals}f}"


def test_syntax_error(capsys, ledger_file):
    tempfilename = ledger_file(testdata)
    interpreter = Reconciler([LedgerFile(tempfilename, "cash")])

    capsys.readouterr()
    bad_command = "cthulu"
    interpreter.onecmd(bad_command)
    expected = f"{Reconciler.UNKNOWN_SYNTAX}{bad_command}\n"
    assert capsys.readouterr().out == expected


def test_not_syntax_error(capsys, ledger_file):
    """crudely verify basic commands"""
    commands = [
        # 'statement', 's', # do not test here (need input)
        "account",
        "aliases",
        "finish",
        "end",
        "help",
        "list",
        "l",
        "ll",
        "mark",
        "m",
        "quit",
        "q",
        "EOF",
        "exit",
        "reload",
        "r",
        "show",
        "unmark",
        "u",
        "un",
    ]
    tempfilename = ledger_file(testdata)
    interpreter = Reconciler([LedgerFile(tempfilename, "cash")])

    for c in commands:
        capsys.readouterr()
        interpreter.onecmd(c)
        actual = capsys.readouterr().out.startswith(Reconciler.UNKNOWN_SYNTAX)
        assert actual is False


def test_every_command_and_alias_has_help(ledger_file, capsys):
    interpreter = Reconciler([LedgerFile(ledger_file(testdata), "cash")])
    commands = [name[3:] for name in dir(interpreter) if name.startswith("do_")]
    for command in commands + list(interpreter.aliases):
        capsys.readouterr()
        interpreter.onecmd(f"help {command}")
        out = capsys.readouterr().out
        assert out, command
        assert not out.startswith(Reconciler.NO_HELP), command


def test_mark_and_unmark_errors(capsys, ledger_file):

    multiple_matches = dedent("""

        2019/10/23 two again
            e: beep
            a: cash         $-20
        """)

    tempfilename = ledger_file(testdata + multiple_matches)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    # none of these should result in a file write; we'll get out of
    # the context manager as an additional confirmation of this

    for command in [recon.do_mark, recon.do_unmark]:
        capsys.readouterr()
        command("")
        expected = "*** Transaction numbers or amounts required\n"
        assert capsys.readouterr().out == expected
        capsys.readouterr()
        command("ahchew")
        assert capsys.readouterr().out == "Transaction not found: ahchew\n"
        capsys.readouterr()
        command("1234.")
        assert capsys.readouterr().out == "Amount not found: 1234.\n"
        capsys.readouterr()
        command("twillig.")
        assert capsys.readouterr().out == "Amount not found: twillig.\n"

    recon.do_list("")
    capsys.readouterr()

    recon.do_mark("2")
    assert capsys.readouterr().out == "Already marked pending: 2\n"
    capsys.readouterr()
    recon.do_unmark("1")
    assert capsys.readouterr().out == "Not marked; can't unmark: 1\n"
    capsys.readouterr()
    recon.do_unmark("-20.")
    assert capsys.readouterr().out == "Not marked; can't unmark: 1\n"


def test_finish_balancing_errors(capsys, ledger_file):

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    capsys.readouterr()
    recon.finish_balancing()
    expected = "*** Ending balance must be set in order to finish\n"
    assert capsys.readouterr().out == expected

    capsys.readouterr()
    recon.ending_balance = -1234.56
    recon.finish_balancing()
    expected = '"To zero" must be zero in order to finish\n'
    assert capsys.readouterr().out == expected
    # confirms it didn't revert to None as on success
    assert recon.ending_balance == -1234.56, recon.ending_balance


def test_show_transaction_errors(capsys, ledger_file):

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "checking")])

    capsys.readouterr()
    recon.show_transaction("")
    expected = "*** Transaction number(s) required\n"
    assert capsys.readouterr().out == expected
    capsys.readouterr()
    recon.show_transaction("blah")
    expected = "Transaction not found: blah\n"
    assert capsys.readouterr().out == expected


def test_show_one_transaction(capsys, ledger_file):
    expected = dedent("""\

        2016/10/27 two
            e: meep
            a: cash         $-20""")

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    capsys.readouterr()
    recon.show_transaction("1")
    assert capsys.readouterr().out.rstrip() == expected


def test_show_two_transactions(capsys, ledger_file):
    expected = dedent("""\

        2016/10/27 two
            e: meep
            a: cash         $-20

        2016/10/27 two pt five
            e: meep 2
          ! a: cash         $-2.12""")

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    capsys.readouterr()
    recon.show_transaction("1 2")
    assert capsys.readouterr().out.rstrip() == expected


def test_mixed_shares_and_non_shares_raises_exception(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 qwrty @   $20.05
            i: investment: adjustment

        2017/11/28 zombie investments
            a: 401k: bonds idx
            i: investment: adjustment     $100,000
    """)

    tempfilename = ledger_file(ledgerfile_data)
    with pytest.raises(LdgReconcilerError) as excinfo:
        Reconciler([LedgerFile(tempfilename, "401k: bonds")])

    expected = 'Unhandled shares with non-shares: "a: 401k: bonds idx"'
    assert str(excinfo.value) == expected


def test_mixed_symbols_raises_exception(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 qwrty @   $20.05
            i: investment: adjustment

        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 abcde @   $20.05
            i: investment: adjustment
    """)

    tempfilename = ledger_file(ledgerfile_data)
    with pytest.raises(LdgReconcilerError) as excinfo:
        Reconciler([LedgerFile(tempfilename, "401k: bonds")])

    expected = "Unhandled multiple symbols: \"a: 401k: bonds idx\": ['abcde', 'qwrty']"
    assert str(excinfo.value) == expected


def test_top_line_cleared_status_raises_exception_when_account_matched(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 so
            fu: bar     $20
            credit card

        2017/11/28 * nar
            ra: dar     $30
            checking
    """)

    tempfilename = ledger_file(ledgerfile_data)
    with pytest.raises(LdgReconcilerError) as excinfo:
        Reconciler([LedgerFile(tempfilename, "checking")])

    expected = "Unhandled top line transaction status:\n2017/11/28 * nar"
    assert str(excinfo.value) == expected


def test_top_line_pending_status_raises_exception_when_account_matched(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 so
            fu: bar     $20
            credit card

        2017/11/28 ! nar
            ra: dar     $30
            checking
    """)

    tempfilename = ledger_file(ledgerfile_data)
    with pytest.raises(LdgReconcilerError) as excinfo:
        Reconciler([LedgerFile(tempfilename, "checking")])

    expected = "Unhandled top line transaction status:\n2017/11/28 ! nar"
    assert str(excinfo.value) == expected


def test_top_line_status_does_not_raise_exception_when_account_not_matched(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 so
            fu: bar     $20
            credit card

        2017/11/28 * nar
            ra: dar     $30
            checking
    """)

    tempfilename = ledger_file(ledgerfile_data)
    # should not raise LdgReconcilerError
    Reconciler([LedgerFile(tempfilename, "credit")])


def test_non_matching_accounts_in_different_files(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 qwrty @   $20.05
            i: investment: adjustment
    """)
    ledgerfile2_data = dedent("""
        2017/12/28 zombie investments
            a: 401k: james bonds idx      45.678 qwrty @   $31.11
            i: investment: adjustment
    """)

    tempfilename = ledger_file(ledgerfile_data)
    tempfilename2 = ledger_file(ledgerfile2_data, "journal2.ledger")
    with pytest.raises(LdgReconcilerError) as excinfo:
        Reconciler(
            [
                LedgerFile(tempfilename, "bonds"),
                LedgerFile(tempfilename2, "bonds"),
            ]
        )
    expected = dedent("""\
        More than one matching account:
            a: 401k: bonds idx
            a: 401k: james bonds idx""")
    assert str(excinfo.value) == expected


def test_get_rec_account_matched_when_match_in_either_file(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: stock idx            12.357 qwrty @   $20.05
            i: investment: adjustment
    """)
    ledgerfile2_data = dedent("""
        2017/12/28 zombie investments
            a: 401k: james bonds idx      45.678 qwrty @   $31.11
            i: investment: adjustment
    """)

    tempfilename = ledger_file(ledgerfile_data)
    tempfilename2 = ledger_file(ledgerfile2_data, "journal2.ledger")
    reconciler = Reconciler(
        [
            LedgerFile(tempfilename, "james bonds"),
            LedgerFile(tempfilename2, "james bonds"),
        ]
    )

    assert reconciler.get_rec_account_matched() == "a: 401k: james bonds idx"

    # reverse order of reconciler files
    tempfilename = ledger_file(ledgerfile_data, "journal3.ledger")
    tempfilename2 = ledger_file(ledgerfile2_data, "journal4.ledger")
    reconciler = Reconciler(
        [
            LedgerFile(tempfilename2, "james bonds"),
            LedgerFile(tempfilename, "james bonds"),
        ]
    )

    assert reconciler.get_rec_account_matched() == "a: 401k: james bonds idx"


def test_get_rec_account_matched_when_match_in_neither_file(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: stock idx            12.357 qwrty @   $20.05
            i: investment: adjustment
    """)
    ledgerfile2_data = dedent("""
        2017/12/28 zombie investments
            a: 401k: james bonds idx      45.678 qwrty @   $31.11
            i: investment: adjustment
    """)

    tempfilename = ledger_file(ledgerfile_data)
    tempfilename2 = ledger_file(ledgerfile2_data, "journal2.ledger")
    with pytest.raises(StopIteration):
        Reconciler(
            [
                LedgerFile(tempfilename, "goldfinger"),
                LedgerFile(tempfilename2, "goldfinger"),
            ]
        )


def test_init_things(ledger_file):
    tempfilename = ledger_file(testdata)
    ledgerfile = LedgerFile(tempfilename, "cash")
    recon = Reconciler([ledgerfile])

    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-32.12, recon.total_pending)
    payees = {thing.payee for thing in recon.open_transactions}
    # all open transactions, including the future:
    assert payees == ({"two", "two pt five", "three", "four"})
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    # future items included only if pending ('three')
    assert payees == ({"two", "two pt five", "three"})
    assert recon.ending_date == date(2026, 1, 15)
    assert recon.ending_balance is None
    assert len(recon.current_listing) == 3
    assert ledgerfile.rec_account_matched == "a: cash"


def test_list_all(ledger_file):
    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    recon.do_list("")
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    # future items included only if pending ('three')
    assert payees == ({"two", "two pt five", "three"})
    recon.do_list("aLL")
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    assert payees == ({"two", "two pt five", "three", "four"})


def test_list(ledger_file):
    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    recon.do_list("")
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    # future items included only if pending ('three')
    assert payees == ({"two", "two pt five", "three"})
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-32.12, recon.total_pending)


def test_list_shares(ledger_file):
    ledgerfile_data = dedent("""
        2017/11/05 zombie investments
          ! a: 401k: big co 500 idx       1.555555 abcdx @   $81.02
            i: investment: adjustment

        2017/11/06 zombie investments
          ! a: 401k: big co 500 idx       1.666666 abcdx @   $82.50
            i: investment: adjustment

        2017/11/07 zombie investments
          * a: 401k: big co 500 idx       1.777777 abcdx @   $87.78
            i: investment: adjustment

        2017/11/09 zombie investments
          * a: 401k: big co 500 idx       2.123456 abcdx @   $88.98
            i: investment: adjustment

        2017/11/11 zombie investments
            a: 401k: big co 500 idx       2.181818 abcdx @   $89.29
            i: investment: adjustment

        2017/11/13 zombie investments
            a: 401k: big co 500 idx       3.123321 abcdx @   $90.11
            i: investment: adjustment
    """)

    tempfilename = ledger_file(ledgerfile_data)
    recon = Reconciler([LedgerFile(tempfilename, "401k: big co")])

    recon.do_list("")
    assert_equal_floats(3.901233, recon.total_cleared, decimals=6)
    assert_equal_floats(3.222221, recon.total_pending, decimals=6)


def test_list_and_modify(ledger_file):

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-32.12, recon.total_pending)
    recon.do_list("")
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    assert payees == ({"two", "two pt five", "three"})
    recon.do_unmark("3")

    # 3 was a pending future transaction, so:
    # pending total is adjusted and one less current listing
    # (also, the mark should have triggered a new listing...)
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    assert payees == ({"two", "two pt five"})
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-2.12, recon.total_pending)

    # open transactions shouldn't change
    payees = {thing.payee for thing in recon.open_transactions}
    assert payees == ({"two", "two pt five", "three", "four"})


def test_mark_and_unmark(ledger_file):

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-32.12, recon.total_pending)
    recon.do_mark("1")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-52.12, recon.total_pending)
    recon.do_unmark("1 2")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-30, recon.total_pending)
    recon.do_mark("1 2")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-52.12, recon.total_pending)
    recon.do_unmark("2")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-50, recon.total_pending)
    recon.do_mark("1 2 blurg")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-52.12, recon.total_pending)
    recon.do_unmark("blarg 2")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-50, recon.total_pending)
    recon.do_unmark("1 sdjfkljsdfkljsdl 2")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-30, recon.total_pending)
    recon.default("1")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-50, recon.total_pending)
    recon.do_unmark("-20.")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-30, recon.total_pending)
    recon.do_mark("-20. 2")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-52.12, recon.total_pending)

    # entry with account on multiple lines
    tempfilename = ledger_file(testdata, "journal2.ledger")
    recon = Reconciler([LedgerFile(tempfilename, "credit")])

    assert_equal_floats(0, recon.total_cleared)
    assert_equal_floats(0, recon.total_pending)
    recon.do_mark("1")
    assert_equal_floats(0, recon.total_cleared)
    assert_equal_floats(-33, recon.total_pending)
    recon.do_unmark("1")
    assert_equal_floats(0, recon.total_cleared)
    assert_equal_floats(0, recon.total_pending)


def test_mark_and_unmark_all(ledger_file):

    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-32.12, recon.total_pending)
    recon.do_unmark("all")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(0, recon.total_pending)
    recon.do_mark("all")
    assert_equal_floats(-15, recon.total_cleared)
    assert_equal_floats(-22.12, recon.total_pending)


def test_mark_and_unmark_multiple_amount_matches(ledger_file):

    multiple_matches = dedent("""

        2019/10/23 two again
            e: beep
            a: cash         $-20
        """)

    tempfilename = ledger_file(testdata + multiple_matches)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    assert_equal_floats(-32.12, recon.total_pending)
    recon.do_mark("-20.")
    assert_equal_floats(-52.12, recon.total_pending)
    recon.do_mark("-20.")
    assert_equal_floats(-72.12, recon.total_pending)
    recon.do_unmark("-20.")
    assert_equal_floats(-52.12, recon.total_pending)
    recon.do_unmark("-20. 2")
    assert_equal_floats(-30, recon.total_pending)
    recon.do_mark("-20. 2 -20.")
    assert_equal_floats(-72.12, recon.total_pending)
    recon.do_unmark("-20. -20.")
    assert_equal_floats(-32.12, recon.total_pending)


def test_finish_balancing_with_errors(ledger_file):
    """Verify things don't change when there are errors"""
    tempfilename = ledger_file(testdata)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    recon.finish_balancing()

    payees = {thing.payee for thing in recon.open_transactions}
    assert payees == ({"two", "two pt five", "three", "four"})
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    # future items included only if pending ('three')
    assert payees == ({"two", "two pt five", "three"})

    recon.ending_balance = -1234.56
    recon.finish_balancing()
    assert recon.ending_balance == -1234.56
    payees = {thing.payee for thing in recon.open_transactions}
    assert payees == ({"two", "two pt five", "three", "four"})
    payees = {thing.payee for k, thing in recon.current_listing.items()}
    # future items included only if pending ('three')
    assert payees == ({"two", "two pt five", "three"})


@mock.patch.object(reconciler.Reconciler, "cmdloop")
def test_reconciler_cmdloop_called(mock_cmdloop, ledger_file):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 qwrty @   $20.05
            i: investment: adjustment
    """)
    tempfilename = ledger_file(ledgerfile_data)
    ledgerfile = LedgerFile(tempfilename, reconcile_account="bonds")
    return_value = run_reconciler([ledgerfile])
    assert return_value is None
    mock_cmdloop.assert_called_once()


def test_reconciler_exception(ledger_file, capsys):
    ledgerfile_data = dedent("""
        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 qwrty @   $20.05
            i: investment: adjustment

        2017/11/28 zombie investments
            a: 401k: bonds idx
            i: investment: adjustment     $100,000
    """)
    tempfilename = ledger_file(ledgerfile_data)
    ledgerfile = LedgerFile(tempfilename, reconcile_account="bonds")
    run_reconciler([ledgerfile])
    expected = 'Unhandled shares with non-shares: "a: 401k: bonds idx"\n'
    assert capsys.readouterr().err == expected


@pytest.mark.parametrize(
    "credit_posting",
    [
        "l: credit       $-30.30",  # amount given on reconciled posting
        "l: credit",  # amount elided; computed from the other postings
    ],
)
def test_mark_by_amount_matches_computed_amount(tmp_path, credit_posting):
    """Computed float sums (10.10 + 20.20 = 30.299999999999997) must
    still match the statement amount typed in"""
    ledgerfile = tmp_path / "test.ldg"
    ledgerfile.write_text(
        dedent(f"""\
            2016/10/01 flibble
                e: hob          $10.10
                e: nob          $20.20
                {credit_posting}
            """)
    )
    recon = Reconciler([LedgerFile(str(ledgerfile), "credit")])

    assert recon.get_current_listing_index_from_amount("-30.30") == "1"

    recon.do_mark("-30.30")

    assert recon.current_listing["1"].is_pending()
    assert_equal_floats(-30.30, recon.total_pending)
