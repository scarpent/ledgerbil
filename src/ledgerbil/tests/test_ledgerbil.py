from datetime import date
from pathlib import Path
from textwrap import dedent
from unittest import mock

import pytest
from dateutil.relativedelta import relativedelta

from .. import __main__ as main
from .. import ledgerbil, util
from ..ledgerbilexceptions import ERROR_RETURN_VALUE
from . import filetester as FT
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


def read(path):
    return Path(path).read_text(encoding="utf-8")


# sort


@pytest.mark.parametrize("unsorted", [FT.alpha_sortedfile, FT.alpha_unsortedfile])
def test_sort(ledger_file, unsorted):
    journal = ledger_file(read(unsorted))
    main.main(["sort", "--file", journal])
    assert read(journal) == read(FT.alpha_sortedfile)


def test_sort_needs_matching_date_format(ledger_file, sample_settings):
    sample_settings.DATE_FORMAT = "%Y-%m-%d"
    journal = ledger_file(read(FT.alpha_unsortedfile))
    main.main(["sort", "--file", journal])
    assert read(journal) == read(FT.alpha_unsortedfile)


def test_sort_multiple_files(ledger_file):
    files = [ledger_file(read(FT.alpha_unsortedfile), name) for name in ("a", "b")]
    main.main(["sort", "--file", files[0], "--file", files[1]])
    assert [read(f) for f in files] == [read(FT.alpha_sortedfile)] * 2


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
    journal = ledger_file(read(FT.alpha_unsortedfile))

    main.main(["schedule", schedule, "--file", journal, "--sort"])

    assert read(journal) == read(FT.alpha_sortedfile)


def test_scheduler_error_skips_sort(ledger_file, capsys):
    schedule = ledger_file(";; scheduler enter 321 days", "schedule.ldg")
    journal = ledger_file(read(FT.alpha_unsortedfile))

    result = main.main(["schedule", schedule, "--file", journal, "--sort"])

    assert result == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == BAD_SCHEDULE_CONFIG_ERROR
    assert read(journal) == read(FT.alpha_unsortedfile)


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


@pytest.mark.parametrize(
    "account, matches",
    [
        ("checking", ["checking down", "checking up"]),  # in different transactions
        ("cash", ["cash in", "cash out"]),  # in the same transaction
    ],
)
def test_reconcile_multiple_matches(capsys, account, matches):
    main.main(["reconcile", account, "--file", FT.test_rec_multiple_match])
    assert capsys.readouterr().err == (
        "More than one matching account:\n"
        + "".join(f"    a: {match}\n" for match in matches)
    )


def test_reconcile_multiple_statuses(capsys):
    main.main(["reconcile", "mattress", "--file", FT.test_rec_multiple_match])
    assert capsys.readouterr().err == (
        "Unhandled multiple statuses: 2016/10/08 zillion\n"
    )


@pytest.mark.parametrize("copies", [1, 2])
def test_reconcile_no_matching_account(capsys, copies):
    files = ["--file", FT.test_reconcile] * copies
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
