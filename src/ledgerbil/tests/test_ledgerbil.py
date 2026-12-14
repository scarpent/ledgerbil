from datetime import date
from pathlib import Path
from textwrap import dedent
from unittest import mock

import pytest
from dateutil.relativedelta import relativedelta

from .. import __main__ as main
from .. import ledgerbil, util
from ..ledgerbilexceptions import ERROR_RETURN_VALUE
from .test_schedulefile import schedule_testdata

BAD_SCHEDULE_CONFIG_ERROR = dedent("""\
    Invalid schedule file config:
    ;; scheduler enter 321 days
    Expected:
    ;; scheduler ; enter N days
    """)

SHARES_WITH_NON_SHARES = """\
    2017/11/28 zombie investments
        a: 401k: bonds idx            12.357 qwrty @   $20.05
        i: investment: adjustment

    2017/11/28 zombie investments
        a: 401k: bonds idx
        i: investment: adjustment     $100,000
    """


UNSORTED = """\
    ; a leading comment stays at the top

    2013/03/30 later
        e: misc                                 $5
        a: cash

    2013/01/01 earlier
        e: misc                                 $5
        a: cash

    """

SORTED = """\
    ; a leading comment stays at the top

    2013/01/01 earlier
        e: misc                                 $5
        a: cash

    2013/03/30 later
        e: misc                                 $5
        a: cash

    """


def read(path):
    return Path(path).read_text(encoding="utf-8")


# sort


@pytest.mark.parametrize("before", [UNSORTED, SORTED], ids=["unsorted", "sorted"])
def test_sort(ledger_file, before):
    journal = ledger_file(before)
    main.main(["sort", "--file", journal])
    assert read(journal) == dedent(SORTED)


def test_sort_needs_matching_date_format(ledger_file, sample_settings):
    sample_settings.DATE_FORMAT = "%Y-%m-%d"
    journal = ledger_file(UNSORTED)
    main.main(["sort", "--file", journal])
    assert read(journal) == dedent(UNSORTED)


def test_sort_multiple_files(ledger_file):
    files = [ledger_file(UNSORTED, name) for name in ("a", "b")]
    main.main(["sort", "--file", files[0], "--file", files[1]])
    assert [read(f) for f in files] == [dedent(SORTED)] * 2


# schedule


def get_schedule_file(the_date, schedule, enter_days=7):
    return (
        f";; scheduler ; enter {enter_days} days\n"
        "\n"
        f"{the_date} bananas unlimited\n"
        f"    ;; schedule ; {schedule}\n"
        "    e: misc\n"
        "    l: credit card                     $-50\n\n"
    )


def get_ledger_file(the_date):
    return (
        f"{the_date} bananas unlimited\n"
        "    e: misc\n"
        "    l: credit card                     $-50\n\n"
    )


SCHEDULE = "monthly ;; every 2 months"


def last_month_15th():
    lastmonth = date.today() - relativedelta(months=1)
    return date(lastmonth.year, lastmonth.month, 15)


def test_scheduler(ledger_file):
    testdate = last_month_15th()
    schedule = ledger_file(
        get_schedule_file(util.get_date_string(testdate), SCHEDULE), "schedule.ldg"
    )
    journal = ledger_file("")

    main.main(["schedule", schedule, "--file", journal])

    assert read(schedule) == get_schedule_file(
        util.get_date_string(testdate + relativedelta(months=2)), SCHEDULE
    )
    assert read(journal) == get_ledger_file(util.get_date_string(testdate))


def test_scheduler_uses_first_of_multiple_files(ledger_file):
    testdate = last_month_15th()
    schedule = ledger_file(
        get_schedule_file(util.get_date_string(testdate), SCHEDULE), "schedule.ldg"
    )
    first = ledger_file("", "first.ledger")
    second = ledger_file("", "second.ledger")

    main.main(["schedule", schedule, "--file", first, "--file", second])

    assert read(first) == get_ledger_file(util.get_date_string(testdate))
    assert read(second) == ""


def test_scheduler_then_sort(ledger_file):
    nothing_due = get_schedule_file(
        util.get_date_string(date.today() + relativedelta(months=6)), SCHEDULE
    )
    schedule = ledger_file(nothing_due, "schedule.ldg")
    journal = ledger_file(UNSORTED)

    main.main(["schedule", schedule, "--file", journal, "--sort"])

    assert read(journal) == dedent(SORTED)


def test_scheduler_error_skips_sort(ledger_file, capsys):
    schedule = ledger_file(";; scheduler enter 321 days", "schedule.ldg")
    journal = ledger_file(UNSORTED)

    result = main.main(["schedule", schedule, "--file", journal, "--sort"])

    assert result == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == BAD_SCHEDULE_CONFIG_ERROR
    assert read(journal) == dedent(UNSORTED)


def test_next_scheduled_date(ledger_file, capsys):
    schedule = ledger_file(schedule_testdata, "schedule.ldg")
    with mock.patch.object(ledgerbil, "LedgerFile") as mock_ledgerfile:
        main.main(["schedule", schedule, "-n"])
    assert capsys.readouterr().out == "2007/07/07\n"
    mock_ledgerfile.assert_not_called()


def test_next_scheduled_date_error(ledger_file, capsys):
    schedule = ledger_file(";; scheduler enter 321 days", "schedule.ldg")
    assert main.main(["schedule", schedule, "-n"]) == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == BAD_SCHEDULE_CONFIG_ERROR


# reconcile


MULTIPLE_MATCHES = """\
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
    """


@pytest.mark.parametrize(
    "account, matches",
    [
        ("checking", ["checking down", "checking up"]),  # in different transactions
        ("cash", ["cash in", "cash out"]),  # in the same transaction
    ],
)
def test_reconcile_multiple_matches(ledger_file, capsys, account, matches):
    main.main(["reconcile", account, "--file", ledger_file(MULTIPLE_MATCHES)])
    assert capsys.readouterr().err == (
        "More than one matching account:\n"
        + "".join(f"    a: {match}\n" for match in matches)
    )


def test_reconcile_multiple_statuses(ledger_file, capsys):
    journal = ledger_file("""\
        2016/10/08 zillion
            i: fwurmious        $-1000
            a: mattress         $500
          ! a: mattress
        """)
    main.main(["reconcile", "mattress", "--file", journal])
    assert capsys.readouterr().err == (
        "Unhandled multiple statuses: 2016/10/08 zillion\n"
    )


@pytest.mark.parametrize("copies", [1, 2])
def test_reconcile_no_matching_account(ledger_file, capsys, copies):
    journal = ledger_file("""\
        2016/10/22 payee
            e: category
            a: checking                         $-10
        """)
    files = ["--file", journal] * copies
    result = main.main(["reconcile", "schenectady schmectady", *files])
    assert result is None
    assert capsys.readouterr().out == (
        'No matching account found for "schenectady schmectady"\n'
    )


def test_reconcile(ledger_file):
    journal = ledger_file("""\
        2017/11/28 zombie investments
            a: 401k: bonds idx            12.357 qwrty @   $20.05
            i: investment: adjustment
        """)
    with mock.patch.object(ledgerbil, "run_reconciler") as run_reconciler:
        main.main(["reconcile", "bonds", "--file", journal])
    run_reconciler.assert_called_once()


def test_reconcile_error(ledger_file, capsys):
    journal = ledger_file(SHARES_WITH_NON_SHARES)
    assert main.main(["reconcile", "bonds", "--file", journal]) == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == (
        'Unhandled shares with non-shares: "a: 401k: bonds idx"\n'
    )


def test_reconcile_status():
    with mock.patch.object(ledgerbil, "reconciled_status") as reconciled_status:
        main.main(["reconcile", "--status"])
    reconciled_status.assert_called_once_with()
