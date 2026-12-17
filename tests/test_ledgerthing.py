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

from datetime import date

import pytest

from ledgerbil.ledgerbilexceptions import LdgReconcilerError
from ledgerbil.ledgerthing import (
    REC_CLEARED,
    REC_PENDING,
    REC_UNCLEARED,
    UNSPECIFIED_PAYEE,
    LedgerPosting,
    LedgerThing,
    get_ledger_posting,
)


def test_repr():
    lines = ["2018/01/08 blah", "    e: xyz", "    l: abc         $-10"]
    thing = LedgerThing(lines)
    assert repr(thing) == f"LedgerThing({lines}, reconcile_account=None)"
    assert isinstance(eval(repr(thing)), LedgerThing)


def test_str():
    lines = ["2018/01/08 blah", "    e: xyz", "    l: abc         $-10"]
    thing = LedgerThing(lines)
    assert str(thing) == "\n".join(lines)


def test_non_transaction_date():
    """non-transactions initially have date = None"""
    thing = LedgerThing(["blah", "blah blah blah"])
    assert thing.thing_date is None


def test_transaction_date():
    thing = LedgerThing(["2013/05/18 blah", "    ; something..."])
    assert date(2013, 5, 18) == thing.thing_date


@pytest.mark.parametrize(
    "test_input, expected",
    [
        ("2001/04/11 () some1     ; yah", (date(2001, 4, 11), "", "some1", False)),
        ("2001/04/11 (ab)    ; c    ; d", (date(2001, 4, 11), "ab", "; c", False)),
        ("2001/04/11 (abc)     ; yah", (date(2001, 4, 11), "abc", "; yah", False)),
        ("2001/04/11 (abc) xyz     ; c", (date(2001, 4, 11), "abc", "xyz", False)),
        ("2001/04/11(abc)", (None, "", None, False)),
        ("2001/04/11some1", (None, "", None, False)),
        ("2016/02/04    (123)   some1", (date(2016, 2, 4), "123", "some1", False)),
        ("2016/02/04   (12)", (date(2016, 2, 4), "12", UNSPECIFIED_PAYEE, False)),
        ("2016/02/04 (123) some1", (date(2016, 2, 4), "123", "some1", False)),
        ("2016/02/04 (123)", (date(2016, 2, 4), "123", UNSPECIFIED_PAYEE, False)),
        ("2016/02/04 (123)some1", (date(2016, 2, 4), "123", "some1", False)),
        ("2016/10/20     some1", (date(2016, 10, 20), "", "some1", False)),
        ("2016/10/20 some1    ; cmt", (date(2016, 10, 20), "", "some1", False)),
        ("2016/10/20 some1", (date(2016, 10, 20), "", "some1", False)),
        ("2016/10/20", (date(2016, 10, 20), "", UNSPECIFIED_PAYEE, False)),
        ("2018/07/07  !  (123) some1", (date(2018, 7, 7), "123", "some1", True)),
        ("2018/07/07  *  (123) some1", (date(2018, 7, 7), "123", "some1", True)),
        ("2018/07/07 ! (123) some1", (date(2018, 7, 7), "123", "some1", True)),
        ("2018/07/07 ! some1", (date(2018, 7, 7), "", "some1", True)),
        ("2018/07/07 !(123) some1", (date(2018, 7, 7), "123", "some1", True)),
        ("2018/07/07 !some1", (date(2018, 7, 7), "", "some1", True)),
        ("2018/07/07 * (123) some1", (date(2018, 7, 7), "123", "some1", True)),
        ("2018/07/07 * some1", (date(2018, 7, 7), "", "some1", True)),
        ("2018/07/07 *(123) some1", (date(2018, 7, 7), "123", "some1", True)),
        ("2018/07/07 *some1", (date(2018, 7, 7), "", "some1", True)),
        ("2018/07/07 a b ; c", (date(2018, 7, 7), "", "a b ; c", False)),
        ("2018/07/07 a b c  ; d e", (date(2018, 7, 7), "", "a b c", False)),
        ("2018/07/07 w / spaces", (date(2018, 7, 7), "", "w / spaces", False)),
    ],
)
def test_transaction_top_line_parsing(test_input, expected):
    thing = LedgerThing([test_input])
    actual = (
        thing.thing_date,
        thing.transaction_code,
        thing.payee,
        thing.rec_top_line_status,
    )
    assert actual == expected


def test_transaction_top_line_with_different_date_format(sample_settings):
    sample_settings.DATE_FORMAT = "%Y-%m-%d"
    thing = LedgerThing(["2016-10-20 some1"])
    assert thing.thing_date == date(2016, 10, 20)
    assert thing.transaction_code == ""
    assert thing.payee == "some1"
    assert thing.rec_top_line_status is False


@pytest.mark.parametrize(
    "test_input",
    ["; comment", "  ; indented comment", "    ; indented comment", "a: something"],
)
def test_get_ledger_posting_is_none(test_input):
    assert get_ledger_posting(test_input) is None


@pytest.mark.parametrize(
    "test_input, expected",
    [
        # simplest valid posting is an indented account
        ("  a: bc", (None, "a: bc", None, None, None)),
        # transaction status (state)
        ("  * a: bc", ("*", "a: bc", None, None, None)),
        ("  ! a: bc", ("!", "a: bc", None, None, None)),
        # spaces optional after transaction status
        ("  *a: bc", ("*", "a: bc", None, None, None)),
        ("  !a: bc", ("!", "a: bc", None, None, None)),
        # tests amount.strip() == ''
        ("  !a: bc      ; comment", ("!", "a: bc", None, None, None)),
        # only one space before $10 so it's part of account name
        ("  a: bc $10", (None, "a: bc $10", None, None, None)),
        # dollar amounts converted to floats and calculations are evaluated
        ("  a: bc  $10.25", (None, "a: bc", None, None, 10.25)),
        ("  a: bc  $10.25 ; comment", (None, "a: bc", None, None, 10.25)),
        ("  a: bc  $10.25  ; comment", (None, "a: bc", None, None, 10.25)),
        ("  a: bc  $-10.25", (None, "a: bc", None, None, -10.25)),
        ("  a: bc  ($10.25 * 2)", (None, "a: bc", None, None, 20.5)),
        ("  a: bc  ($-2 * 4 / (3 + 1) - 5)", (None, "a: bc", None, None, -7)),
        # shares
        ("  a: bc  -1.123 yx", (None, "a: bc", -1.123, "yx", None)),
        ("  a: bc  -1.123 yx  ; comment", (None, "a: bc", -1.123, "yx", None)),
        ("  a: bc  2.125 yx @ $10", (None, "a: bc", 2.125, "yx", 21.25)),
        ("  a: bc  2.125 yx @ $10  ; blah", (None, "a: bc", 2.125, "yx", 21.25)),
        # optional spacing
        ("  a: bc  2.125yx @ $10", (None, "a: bc", 2.125, "yx", 21.25)),
        ("  a: bc  2.125yx@ $10", (None, "a: bc", 2.125, "yx", 21.25)),
        ("  a: bc  2.125yx@$10", (None, "a: bc", 2.125, "yx", 21.25)),
        # these are invalid; ledger will error out on them - would be better if we
        # errored out as well or returned None for LedgerPosting, but not bothering
        # with it right now
        ("  a: bc  2.125 yx @", (None, "a: bc", 2.125, "yx", None)),
        ("  a: bc  2.125 yx @   ; comment", (None, "a: bc", 2.125, "yx", None)),
        # balance assertions
        ("  a: bc  = $10", (None, "a: bc", None, None, None)),
        ("  a: bc  $20 = $10", (None, "a: bc", None, None, 20)),
        ("  l: bc  $-20 = $-10", (None, "l: bc", None, None, -20)),
        ("  a: bc  = 5 yx", (None, "a: bc", None, None, None)),
        ("  a: bc  2.125 yx = 5 yx", (None, "a: bc", 2.125, "yx", None)),
        ("  a: bc  2.125 yx @ $10 = 5 yx", (None, "a: bc", 2.125, "yx", 21.25)),
    ],
)
def test_get_ledger_posting(test_input, expected):
    # ledger posting = status, account, shares, symbol, amount
    assert get_ledger_posting(test_input) == LedgerPosting(*expected)


def test_get_lines():
    """lines can be entered and retrieved as is"""
    lines = ("abc\n", "xyz\n")
    thing = LedgerThing(list(lines))
    assert tuple(thing.get_lines()) == lines


def test_get_lines_dates():
    # same date
    lines = ("2016/10/24 blah", "  e: blurg")
    thing = LedgerThing(list(lines))
    assert tuple(thing.get_lines()) == lines
    # change date
    thing.thing_date = date(1998, 3, 8)
    assert thing.get_lines() == ["1998/03/08 blah", "  e: blurg"]


def test_get_lines_reconciled_status_no_change():
    # uncleared
    lines = ("2016/10/24 glob", "  e: blurg", "    a: smurg   $-25")
    thing = LedgerThing(list(lines), reconcile_account="smurg")
    assert tuple(thing.get_lines()) == lines
    # pending
    lines = ("2016/10/24 glob", "  ! e: blurg", "  a: smurg   $-25")
    thing = LedgerThing(list(lines), reconcile_account="blurg")
    assert tuple(thing.get_lines()) == lines
    # cleared
    lines = ("2016/10/24 glob", "  * e: blurg", "  a: smurg   $-25")
    thing = LedgerThing(list(lines), reconcile_account="blurg")
    assert tuple(thing.get_lines()) == lines


def test_get_lines_indent_change():
    # status doesn't change, but indent does due to standard
    # uncleared
    lines = (
        "2016/10/24 glob",
        "  ; might as well test comment handling, too",
        "  e: blurg",
        "  a: smurg   $-25",
    )
    thing = LedgerThing(list(lines), reconcile_account="smurg")
    expected = (
        "2016/10/24 glob",
        "  ; might as well test comment handling, too",
        "  e: blurg",
        "    a: smurg   $-25",
    )
    assert tuple(thing.get_lines()) == expected
    # pending
    lines = ("2016/10/24 glob", " !e: blurg", "  a: smurg   $-25")
    thing = LedgerThing(list(lines), "blurg")
    expected = ("2016/10/24 glob", "  ! e: blurg", "  a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected
    # cleared
    lines = ("2016/10/24 glob", " *e: blurg", "  a: smurg   $-25")
    thing = LedgerThing(list(lines), "blurg")
    expected = ("2016/10/24 glob", "  * e: blurg", "  a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected


def test_get_lines_status_changes():
    # uncleared -> pending
    lines = ("2016/10/24 abc", "  e: xyz", "     a: smurg   $-25")
    thing = LedgerThing(list(lines), reconcile_account="smurg")
    thing.rec_status = REC_PENDING
    expected = ("2016/10/24 abc", "  e: xyz", "  ! a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected
    # pending -> cleared
    thing.rec_status = REC_CLEARED
    expected = ("2016/10/24 abc", "  e: xyz", "  * a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected
    # cleared -> uncleared
    thing.rec_status = REC_UNCLEARED
    expected = ("2016/10/24 abc", "  e: xyz", "    a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected


def test_get_lines_status_change_multiple_lines(capsys):
    lines = (
        "2016/10/24 glob",
        "  ; might as well test comment handling, too",
        "                 e: blurg   $50",
        " a: smurg",
        "    a: smurg   $-25",
    )
    thing = LedgerThing(list(lines), reconcile_account="smurg")
    thing.rec_status = REC_PENDING
    expected = (
        "2016/10/24 glob",
        "  ; might as well test comment handling, too",
        "                 e: blurg   $50",
        "  ! a: smurg",
        "  ! a: smurg   $-25",
    )
    assert tuple(thing.get_lines()) == expected
    assert capsys.readouterr().out.rstrip() == ""


def test_get_lines_reconcile_account_is_regex():
    # uncleared -> pending
    lines = ("2016/10/24 abc", "  e: xyz", "     a: smurg   $-25")
    thing = LedgerThing(list(lines), reconcile_account="sm.[a-z]g")
    thing.rec_status = REC_PENDING
    expected = ("2016/10/24 abc", "  e: xyz", "  ! a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected
    thing.rec_status = REC_CLEARED
    expected = ("2016/10/24 abc", "  e: xyz", "  * a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected
    thing.rec_status = REC_UNCLEARED
    expected = ("2016/10/24 abc", "  e: xyz", "    a: smurg   $-25")
    assert tuple(thing.get_lines()) == expected


@pytest.mark.parametrize("line, expected", [("2013/04/15 ab store", True), ("", False)])
def test_is_new_thing(line, expected):
    assert LedgerThing.is_new_thing(line) is expected


@pytest.mark.parametrize(
    "line",
    [
        "2013/04/14 abc store",
        "2013/04/14\t\tabc store",
        "2013/04/14 ",
        "2013/04/14",
        "2016/10/20 (123) store",
        "2016/10/20 (abc)store",
        "2016/10/20 (123)",
        "2016/10/20 (123)   ; xyz",
        "2016/10/20 (123)  ; xyz  ; a",
    ],
)
def test_is_transaction_start(line):
    assert LedgerThing.is_transaction_start(line)


@pytest.mark.parametrize(
    "line",
    [
        "    2013/04/14 abc store",  # leading whitespace
        "",
        "\n",
        "            \t    ",
        "2013/02/30 abc store",  # invalid date
        "2013/5/12 abc store",  # invalid date formats
        "2013/06/1 abc store",
        "2016/10/20(123)",
        "2016/10/20someone",
    ],
)
def test_is_not_transaction_start(line):
    assert not LedgerThing.is_transaction_start(line)


def verify_reconcile_vars(
    lines,
    account="not given GyibM3nob1kwJ",
    expected_match=None,
    expected_amount=0.0,
    expected_status=None,
):

    if account == "not given GyibM3nob1kwJ":
        t = LedgerThing(lines)
        account = None
    else:
        t = LedgerThing(lines, account)

    if account is None:
        assert t.rec_account is None
    else:
        assert t.rec_account == account

    assert t.rec_account_matched == expected_match
    assert t.rec_amount == expected_amount
    assert t.rec_status == expected_status


def test_reconcile_not_a_transaction():
    # not reconciling
    verify_reconcile_vars(["; some comment"])
    verify_reconcile_vars(["; some comment"], None)
    # reconciling
    verify_reconcile_vars(["; some comment"], "checking")


def test_one_line_transaction():
    # appears to be valid in ledger but not really a transaction
    verify_reconcile_vars(["2016/10/23 blah"])
    # this one doesn't do that much but does exercise "no lines"
    # check at top of parse_transaction_lines, which shouldn't
    # happen with valid data
    verify_reconcile_vars(["2016/10/23 blah"], "checking")


def test_simple_transactions():
    verify_reconcile_vars(
        ["2016/10/23 blah", "    e: blurg      $25", "    a: checking   $-25"],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
    )
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    i: zerg       $-50",
            "    a: checking   $50  ; this one has a comment",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=50,
    )
    # not a matching account
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    i: zerg       $-50",
            "    a: checking   $50  ; this one has a comment",
        ],
        account="credit card",
    )


def test_simple_transactions_with_math():
    verify_reconcile_vars(
        ["2016/10/23 blah", "    e: blurg      $25", "    a: checking"],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
    )
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    i: zerg       $-50",
            "    a: checking          ; this one has a comment",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=50,
    )
    # Matched account with elided amount first
    verify_reconcile_vars(
        ["2016/10/23 blah", "    a: checking", "    e: blurg      $25"],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
    )
    # Matched account with elided amount in middle of others
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    e: blurg      $25",
            "    a: checking",
            "    e: blurg      $25",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=-50,
    )


def test_two_spaces_ends_account():
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    i: blah",
            "    a: check checking  $25",
            "    a: check checking  $25",
        ],
        account="check",
        expected_match="a: check checking",
        expected_amount=50,
    )


def test_one_space_does_not_end_account():
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(
            [
                "2016/10/23 blah",
                "    a: checking up $20",
                "    a: checking up  $20",
            ],
            "checking",
        )
    expected = (
        "More than one matching account:\n    a: checking up\n    a: checking up $20"
    )
    assert str(excinfo.value) == expected


def test_comma_in_amount():
    verify_reconcile_vars(
        ["2016/10/23 blah", "    e: blurg      $1000", "    a: checking   $-1,000"],
        account="check",
        expected_match="a: checking",
        expected_amount=-1000,
    )


def test_comments_and_empty_lines_and_non_matching():
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    ; comment line",
            "    e: blurg      $25",
            "    a: checking   $-25",
            "",
            "; these are",
            "#   all comments",
            "%     when at",
            "|       the beginning",
            "*         of a line",
            "",
            "account assets: checking up",
        ],
        account="a: checking",
        expected_match="a: checking",
        expected_amount=-25,
    )


def test_status():
    verify_reconcile_vars(
        ["2016/10/23 blah", "    e: blurg      $25", "  ! a: checking   $-25"],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
        expected_status=REC_PENDING,
    )
    verify_reconcile_vars(
        ["2016/10/23 blah", "    e: blurg      $25", "  * a: checking   $-25"],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
        expected_status=REC_CLEARED,
    )
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    e: blurg      $25",
            "  ! a: checking   $-25        ; with comment",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
        expected_status=REC_PENDING,
    )


def test_status_with_math():

    verify_reconcile_vars(
        ["2016/10/23 blah", "    e: blurg      $25", "  ! a: checking"],
        account="check",
        expected_match="a: checking",
        expected_amount=-25,
        expected_status=REC_PENDING,
    )
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    i: zerg       $-50",
            "  * a: checking          ; this one has a comment",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=50,
        expected_status=REC_CLEARED,
    )


def test_multiple_statuses_raises_exception(capsys):
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(
            [
                "2016/10/23 blah",
                "    i: zerg            $-40",
                "  * a: checking up     $20      ; has comment",
                "  ! a: checking up     $20",
            ],
            "checking",
        )
    expected = "Unhandled multiple statuses: 2016/10/23 blah"
    assert str(excinfo.value) == expected
    assert capsys.readouterr().out.rstrip() == ""
    capsys.readouterr()
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(
            [
                "2016/10/23 blah",
                "    i: zerg            $-40",
                "    a: checking up     $20      ; has comment",
                "  ! a: checking up     $20",
            ],
            "checking",
        )
    expected = "Unhandled multiple statuses: 2016/10/23 blah"
    assert str(excinfo.value) == expected


def test_multiple_matches_raises_exception(capsys):
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(
            [
                "2016/10/23 blah",
                "    i: zerg            $-50",
                "    a: checking up     $20      ; has comment",
                "    a: checking down   $20",
                "    a: checking out    $10",
            ],
            "checking",
        )
    expected = (
        "More than one matching account:\n    a: checking down\n    a: checking up"
    )
    assert str(excinfo.value) == expected
    capsys.readouterr()
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(
            [
                "2016/10/23 blah",
                "    i: zerg            $-50",
                "    a: checking up     $20      ; has comment",
                "    a: checking down   $20",
            ],
            "checking",
        )
    assert str(excinfo.value) == expected


def test_multiple_matches_and_statuses_raises_exception():
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(
            [
                "2016/10/23 blah",
                "    i: zerg            $-50",
                "  * a: checking up     $20      ; has comment",
                "  ! a: checking down   $20",
                "    a: checking out    $10",
            ],
            "checking",
        )
    expected = (
        "More than one matching account:\n    a: checking down\n    a: checking up"
    )
    assert str(excinfo.value) == expected


def test_regex_for_account_match():
    thing = LedgerThing(
        [
            "2016/10/23 blah",
            "    i: zerg            $-50",
            "    a: checking up     $20      ; has comment",
            "    a: checking        $20",
            "    a: checking out    $10",
        ],
        "checking$",
    )
    assert thing.rec_account_matched == "a: checking"
    assert thing.rec_amount == 20


def test_multiple_lines_for_same_account(capsys):
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    e: blurg      $35",
            "    a: checking",
            "    a: checking   $-25",
        ],
        account="a: checking",
        expected_match="a: checking",
        expected_amount=-35,
    )
    assert capsys.readouterr().out.rstrip() == ""
    # matching statuses should be okay
    capsys.readouterr()
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    e: blurg      $35",
            "  ! a: checking",
            "  ! a: checking   $-25",
        ],
        account="a: checking",
        expected_match="a: checking",
        expected_amount=-35,
        expected_status=REC_PENDING,
    )
    assert capsys.readouterr().out.rstrip() == ""


def test_more_transactions_and_math():
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    e: blurg      ($25 * 1.07275)",
            "    e: glerb      $15.67",
            "    a: checking                       ; todo",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=-42.48875,
    )
    verify_reconcile_vars(
        [
            "2016/10/23 blah",
            "    e: blurg      ( $25*1.07275 )   ; comment",
            "    e: glerb      ($15 * (1 + 8))",
            "    a: checking                       ; todo",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=-161.81875,
    )
    verify_reconcile_vars(
        [
            "2016/10/23 blahgage",
            "    e: interest      $50",
            "    l: mortgage r4   ($79.99 + $50)",
            "    a: checking",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=-179.99,
    )


def test_share_multiplication_with_math():
    verify_reconcile_vars(
        [
            "2018/06/07 money",
            "    a: investment: blerg      -10.5 xyz @ $1.25",
            "    a: investment: cash",
        ],
        account="cash",
        expected_match="a: investment: cash",
        expected_amount=13.125,
    )
    verify_reconcile_vars(
        [
            "2018/06/07 money",
            "    a: investment: blerg      1,000 xyz @ $1.25",
            "    a: investment: cash",
        ],
        account="cash",
        expected_match="a: investment: cash",
        expected_amount=-1250,
    )


def test_entry_comments():
    verify_reconcile_vars(
        [
            "2016/11/24 blah",
            "    i: blurg",
            "    a: checking  $10  ; comment",
            "    a: checking  $10 ; comment",
            "    a: checking  $10; comment",
            "    a: checking  ($5 * 2)  ; comment",
            "    a: checking  ($5 * 2) ; comment",
            "    a: checking  ($5 * 2); comment",
        ],
        account="check",
        expected_match="a: checking",
        expected_amount=60,
    )


def test_statuses():
    thing = LedgerThing(
        [
            "2016/10/23 blah",
            "    e: blurg      $10",
            "    e: glerb      $10",
            "    a: checking",
        ],
        "checking",
    )
    assert not thing.is_pending()
    assert not thing.is_cleared()
    thing.set_pending()
    assert thing.is_pending()
    assert not thing.is_cleared()
    thing.set_cleared()
    assert not thing.is_pending()
    assert thing.is_cleared()
    thing.set_uncleared()
    assert not thing.is_pending()
    assert not thing.is_cleared()


def test_mixed_shares_and_non_shares_raises_exception():
    """should fail if shares encountered last"""
    lines = ["2018/01/08 blah", "    a: xyz", "    a: xyz  1.234 abc @ $10"]
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(lines, reconcile_account="xyz")
    formatted_lines = "\n".join(lines)
    expected = f"Unhandled shares with non-shares:\n{formatted_lines}"
    assert str(excinfo.value) == expected


def test_mixed_shares_and_non_shares_raises_exception_too():
    """should fail if non-shares encountered last"""
    lines = ["2018/01/08 blah", "    a: xyz  1.234 abc @ $10", "    a: xyz"]
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(lines, reconcile_account="xyz")
    formatted_lines = "\n".join(lines)
    expected = f"Unhandled shares with non-shares:\n{formatted_lines}"
    assert str(excinfo.value) == expected


def test_shares():
    lines = ["2018/01/08 blah", "    a: xyz  1.234 abc @ $10", "    a: abc"]
    thing = LedgerThing(lines, reconcile_account="xyz")
    assert thing.rec_is_shares is True
    assert thing.rec_amount == 1.234


def test_more_shares():
    lines = [
        "2018/01/08 blah",
        "    a: xyz  1.234 abc @ $10",
        "    a: xyz  -0.234 abc",
        "    a: abc",
    ]
    thing = LedgerThing(lines, reconcile_account="xyz")
    assert thing.rec_is_shares is True
    assert thing.rec_amount == 1


def test_even_more_shares():
    lines = [
        "2018/01/08 blah",
        "    a: xyz  1.000 abc@ $10",
        "    a: xyz  2.000 abc @$10",
        "    a: xyz  4.000 abc@$10",
        "    a: abc",
    ]
    thing = LedgerThing(lines, reconcile_account="xyz")
    assert thing.rec_is_shares is True
    assert thing.rec_amount == 7


def test_mixed_symbols_raises_exception():
    lines = [
        "2018/01/08 blah",
        "    a: xyz  1.234 abc @ $10",
        "    a: xyz  4.321 abc @ $10",
        "    a: xyz  5.678 qqq @ $15",
    ]
    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(lines, reconcile_account="xyz")
    expected = "Unhandled multiple symbols: {symbols}\n{lines}".format(
        symbols=["abc", "qqq"], lines="\n".join(lines)
    )
    assert str(excinfo.value) == expected


def test_top_line_cleared_status_raises_exception_when_account_matched():
    lines = ["2017/11/28 * so", "    fu: bar     $20", "    credit card"]

    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(lines, reconcile_account="credit card")

    expected = "Unhandled top line transaction status:\n2017/11/28 * so"
    assert str(excinfo.value) == expected


def test_top_line_pending_status_raises_exception_when_account_matched():
    lines = ["2017/11/28 ! so", "    fu: bar     $20", "    credit card"]

    with pytest.raises(LdgReconcilerError) as excinfo:
        LedgerThing(lines, reconcile_account="credit card")

    expected = "Unhandled top line transaction status:\n2017/11/28 ! so"
    assert str(excinfo.value) == expected


def test_lines_is_different_than_get_lines_when_status_changes():
    lines = ["2018/01/08 blah", "    e: xyz", "    l: abc         $-10"]
    lines_with_status = ["2018/01/08 blah", "    e: xyz", "  ! l: abc         $-10"]
    thing = LedgerThing(lines, reconcile_account="abc")
    thing.rec_status = REC_PENDING
    assert thing.lines == lines
    assert thing.get_lines() == lines_with_status
    assert thing.lines != thing.get_lines()
