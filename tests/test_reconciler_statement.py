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

"""Reconciler statements: date and balance, finish, cache and reload."""

import os
from datetime import date
from textwrap import dedent
from unittest import mock

import pytest

from ledgerbil import reconciler, settings_getter
from ledgerbil.ledgerfile import LedgerFile
from ledgerbil.reconciler import (
    Reconciler,
)


@pytest.fixture
def reconciler_input(monkeypatch):
    """Answer the reconciler's prompts: reconciler_input("2016/10/30", "-30").

    Each prompt and answer is echoed, as at a terminal. Fails on a prompt
    with no answer left, or answers left over at the end.
    """
    responses = []

    def fake_input(prompt):
        assert responses, f"no response for prompt: {prompt}"
        response = responses.pop(0)
        print(prompt + response)
        return response

    monkeypatch.setattr(reconciler, "input", fake_input, raising=False)

    def respond(*answers):
        responses.extend(answers)

    yield respond
    assert not responses, f"unused responses: {responses}"


@pytest.fixture
def statement_today(clock):
    clock.today = date(2016, 10, 27)


STATEMENT = """\
    2016/10/26 one
        e: blurg
        a: cash         $-10

    2016/10/29 two
        e: blurgerber
        a: cash         $-20
    """

STATEMENT_FINISHED = """
    2016/10/26 one
        e: blurg
      * a: cash         $-10

    2016/10/29 two
        e: blurgerber
      * a: cash         $-20
    """

STATEMENT_SHARES = """\
    2016/10/26 banana
        a: 401k: big co 500 idx     0.123456 abcdx @   $81.89
        i: investment: yargle

    2016/10/27 sweet potato
        a: 401k: big co 500 idx        2.111 abcdx @   $82.13
        i: investment: yargle
    """

STATEMENT_SHARES_FINISHED = """\
    2016/10/26 banana
      * a: 401k: big co 500 idx     0.123456 abcdx @   $81.89
        i: investment: yargle

    2016/10/27 sweet potato
      * a: 401k: big co 500 idx        2.111 abcdx @   $82.13
        i: investment: yargle
    """

statement_tests = pytest.mark.usefixtures("statement_today")


@statement_tests
def test_setting_statement_date_and_balance(
    ledger_file, reconciler_input, capsys, golden
):
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])

    # errors and no change
    reconciler_input("blurg", "", "abc", "")
    recon.do_statement("")
    # new settings
    reconciler_input("2016/10/30", "1,234")
    recon.do_statement("")
    # use $ symbol, no change
    reconciler_input("2016/10/30", "$1,234")
    recon.do_statement("")

    golden(capsys.readouterr().out)


@statement_tests
def test_setting_statement_shares(ledger_file, reconciler_input, capsys, golden):
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT_SHARES), "big co")])

    reconciler_input("2016/10/30", "0.1234567")
    recon.do_statement("")
    # so we can verify rounding on the balance prompt
    reconciler_input("2016/10/30", "2.234456")
    recon.do_statement("")

    golden(capsys.readouterr().out)


@statement_tests
def test_cancel_statement(ledger_file, reconciler_input):
    journal = ledger_file(STATEMENT)
    recon = Reconciler([LedgerFile(journal, "cash")])
    reconciler_input("2016/10/27", "50")
    recon.do_statement("")
    reconciler_input("cAnCeL")
    recon.do_statement("")
    assert recon.ending_balance is None

    # restart
    recon = Reconciler([LedgerFile(journal, "cash")])
    assert recon.ending_balance is None
    reconciler_input("2016/10/28", "40")
    recon.do_statement("")
    reconciler_input("2016/10/28", "cancel")
    recon.do_statement("")
    assert recon.ending_balance is None


@statement_tests
def test_cancel_statement_no_previous_ending(ledger_file, reconciler_input):
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    reconciler_input("cAnCeL")
    recon.do_statement("")
    assert recon.ending_balance is None


@statement_tests
def test_finish(ledger_file, reconciler_input, capsys, golden):
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    reconciler_input("2016/10/30", "-30")
    recon.do_statement("")
    recon.do_mark("1 2")
    recon.do_finish("")

    golden(capsys.readouterr().out)


@statement_tests
def test_finish_not_all_cleared(ledger_file, reconciler_input, capsys, golden):
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    reconciler_input("2016/10/30", "-20")
    recon.do_statement("")
    recon.do_mark("2")
    recon.do_finish("")

    golden(capsys.readouterr().out)


@statement_tests
def test_finish_and_start_again(ledger_file, reconciler_input, capsys, golden):
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    reconciler_input("2016/10/30", "-30")
    recon.do_statement("")
    recon.do_mark("1 2")
    recon.do_finish("")

    print("<<< test: reconcile again >>>")
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    reconciler_input("2016/10/30", "-30")
    recon.do_statement("")
    recon.do_quit("")

    # To verify that previous_ entries remain
    print("<<< test: restart >>>")
    Reconciler([LedgerFile(ledger_file(STATEMENT_FINISHED), "cash")])

    golden(capsys.readouterr().out)


@statement_tests
@pytest.mark.parametrize("do_quit", [True, False], ids=["quit", "no quit"])
def test_caching(ledger_file, reconciler_input, capsys, golden, do_quit):
    """Same results whether or not we quit."""
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    reconciler_input("2030/03/30", "-30")
    recon.do_statement("")
    if do_quit:
        recon.do_quit("")
    print("<<< test: restart >>>")

    recon = Reconciler([LedgerFile(ledger_file(STATEMENT), "cash")])
    recon.do_mark("1 2")
    recon.do_finish("")
    if do_quit:
        recon.do_quit("")
    print("<<< test: restart >>>")

    Reconciler([LedgerFile(ledger_file(STATEMENT_FINISHED), "cash")])

    golden(capsys.readouterr().out, name="test_caching")


@statement_tests
def test_cache_with_shares(ledger_file, reconciler_input, capsys, golden):
    """The reconciler relies on open transactions to determine if we're
    reconciling dollars or shares. This test confirms that shares =
    true/false is stored in cache and that statement info is shown
    correctly when there are no open transactions. (Both when first
    finishing and when next reconciling this account.)"""
    recon = Reconciler([LedgerFile(ledger_file(STATEMENT_SHARES), "big")])
    reconciler_input("2030/03/30", "2.234456")
    recon.do_statement("")
    recon.do_mark("1 2")
    recon.do_finish("")

    print("<<< test: restart >>>")
    Reconciler([LedgerFile(ledger_file(STATEMENT_SHARES_FINISHED), "big")])

    golden(capsys.readouterr().out)


@pytest.mark.parametrize(
    "response, default, expected",
    [
        ("", None, None),  # None is preserved for no response
        ("", "", ""),
        ("", "preserve old value", "preserve old value"),
        ("new value", "old value", "new value"),
    ],
)
def test_get_response(reconciler_input, response, default, expected):
    reconciler_input(response)
    assert Reconciler.get_response("prompt", default) == expected


testcache = dedent("""\
    2016/10/26 one
        e: blurg
        a: cash         $-10
    """)


def test_get_key_and_cache_no_cache(ledger_file):
    assert not os.path.exists(settings_getter.get_setting("RECONCILER_CACHE_FILE"))

    tempfilename = ledger_file(testcache)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    assert not os.path.exists(settings_getter.get_setting("RECONCILER_CACHE_FILE"))

    key, cache = recon.get_key_and_cache()
    assert key == "a: cash"
    assert cache == {}


def test_get_key_and_cache_error(ledger_file, capsys):
    tempfilename = ledger_file(testcache)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    with mock.patch.object(reconciler.os.path, "exists") as mock_exists:
        mock_exists.return_value = True
        with mock.patch("builtins.open") as mock_open:
            mock_open.side_effect = IOError("BLAH!")
            key, cache = recon.get_key_and_cache()
    assert capsys.readouterr().err == "Error getting reconciler cache: BLAH!\n"
    assert key == "a: cash"
    assert cache == {}


@mock.patch.object(reconciler.Reconciler, "get_key_and_cache")
def test_save_cache_error(mock_get_key_and_cache, ledger_file, capsys):
    mock_get_key_and_cache.return_value = ("cash", {})
    tempfilename = ledger_file(testcache)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    with mock.patch("builtins.open") as mock_open:
        mock_open.side_effect = IOError("BOO!")
        recon.save_statement_info_to_cache()
    assert capsys.readouterr().err == "Error writing reconciler cache: BOO!\n"


@mock.patch.object(reconciler.Reconciler, "get_date_and_balance")
@mock.patch.object(reconciler.Reconciler, "get_key_and_cache")
def test_previous_balance_is_zero(mock_get_key, mock_get_date, ledger_file, capsys):
    teststmt = dedent("""\
        2016/10/26 one
            e: blurg
            a: cash         $-10
        """)
    mock_get_key.return_value = ("a: cash", {"a: cash": {}})
    mock_get_date.return_value = (date(2026, 1, 15), 0)
    tempfilename = ledger_file(teststmt)
    Reconciler([LedgerFile(tempfilename, "cash")])

    output = reconciler.Colorable.get_plain_string(capsys.readouterr().out)
    assert "previous balance: $ 0.00" in output


CACHE_TESTDATA = dedent("""\
    2016/10/26 one
        e: blurg
        a: cash         $-10

    2016/10/26 two
        e: blurg
        a: credit       $-10
    """)


def test_cache(ledger_file):
    tempfilename = ledger_file(CACHE_TESTDATA)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    # saving cache with ending balance "None" causes cache "ending_"
    # entries to be removed; first let's make sure it works w/o
    # existing entry
    assert not os.path.exists(settings_getter.get_setting("RECONCILER_CACHE_FILE"))
    assert recon.ending_balance is None
    recon.save_statement_info_to_cache()
    _, cache = recon.get_key_and_cache()
    assert cache == {}

    # add entry
    recon.ending_balance = 100
    recon.ending_date = date(2020, 10, 20)
    recon.save_statement_info_to_cache()
    _, cache = recon.get_key_and_cache()
    expected = {"a: cash": {"ending_balance": 100, "ending_date": "2020/10/20"}}
    assert cache == expected

    # remove entry
    recon.ending_balance = None
    recon.save_statement_info_to_cache()
    _, cache = recon.get_key_and_cache()
    assert cache == {"a: cash": {}}

    # multiple entries
    recon.ending_balance = 111
    recon.ending_date = date(2111, 11, 11)
    recon.save_statement_info_to_cache()

    tempfilename = ledger_file(CACHE_TESTDATA, "journal2.ledger")
    recon = Reconciler([LedgerFile(tempfilename, "credit")])

    recon.ending_balance = 222
    recon.ending_date = date(2222, 2, 22)
    recon.save_statement_info_to_cache()
    _, cache = recon.get_key_and_cache()
    expected = {
        "a: credit": {"ending_balance": 222, "ending_date": "2222/02/22"},
        "a: cash": {"ending_balance": 111, "ending_date": "2111/11/11"},
    }
    assert cache == expected

    # remove credit
    recon.ending_balance = None
    recon.save_statement_info_to_cache()
    _, cache = recon.get_key_and_cache()
    expected = {
        "a: cash": {"ending_balance": 111, "ending_date": "2111/11/11"},
        "a: credit": {},
    }
    assert cache == expected

    # indirectly verify get_statement_info_from_cache
    tempfilename = ledger_file(CACHE_TESTDATA, "journal3.ledger")
    recon = Reconciler([LedgerFile(tempfilename, "cash")])

    # get_statement_info_from_cache will have been called in init
    assert recon.ending_balance == 111
    assert recon.ending_date == date(2111, 11, 11)


RELOAD_TESTDATA = dedent("""\
    2016/10/26 one
        e: blurg
        a: cash         $-10

    2016/10/29 two
        e: glarg
      * a: cash         $-20
    """)


RELOAD_TESTDATA_MODIFIED = dedent("""\
    2016/10/26 one
        e: blurg
        a: cash         $-10

    2016/10/29 two
        e: blarg
      * a: cash         $-55
    """)


def test_reload(ledger_file):
    tempfilename = ledger_file(RELOAD_TESTDATA)
    recon = Reconciler([LedgerFile(tempfilename, "cash")])
    assert recon.total_cleared == -20

    with open(tempfilename, "w", encoding="utf-8") as the_file:
        the_file.write(RELOAD_TESTDATA_MODIFIED)

    assert recon.total_cleared == -20
    recon.do_reload("")
    assert recon.total_cleared == -55
