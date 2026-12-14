from datetime import date
from textwrap import dedent
from unittest import mock

import pytest

from .. import scheduler, util
from ..ledgerfile import LedgerFile
from . import filetester as FT
from .test_schedulefile import schedule_testdata


def get_schedule_file(the_date, schedule, enter_days=7):
    return (
        f";; scheduler ; enter {enter_days} days\n"
        "\n"
        f"{the_date} bananas unlimited\n"
        f"    ;; schedule ; {schedule}\n"
        "    e: misc\n"
        "    l: credit card                     $-50\n\n"
    )


@pytest.fixture(autouse=True)
def today(clock):
    clock.today = date(2026, 1, 15)


@pytest.mark.parametrize(
    "schedule, enter_days, before, after",
    [
        ("daily ;; every 5 days", 20, date(2026, 1, 8), date(2026, 2, 7)),
        # also verifies items on the boundary date are added
        ("weekly ;; every 2 weeks", 7, date(2026, 1, 8), date(2026, 2, 5)),
        ("bimonthly", 7, date(2025, 12, 15), date(2026, 2, 15)),
        ("quarterly", 7, date(2025, 12, 15), date(2026, 3, 15)),
        ("biannual", 7, date(2025, 12, 15), date(2026, 6, 15)),
    ],
    ids=lambda value: value.split()[0] if isinstance(value, str) else None,
)
def test_next_date_advances(ledger_file, schedule, enter_days, before, after):
    """Entries due by today + enter_days are added; the next date moves on."""
    schedule_file = ledger_file(
        get_schedule_file(util.get_date_string(before), schedule, enter_days),
        "schedule.ldg",
    )
    ledgerfile = LedgerFile(ledger_file(""))

    assert not scheduler.run_scheduler(ledgerfile, schedule_file)
    assert FT.read_file(schedule_file) == get_schedule_file(
        util.get_date_string(after), schedule, enter_days
    )


def test_run_enter_days_less_than_one():
    schedulefiledata = dedent("""\
        ;; scheduler ; enter 0 days

        2014/03/23 absolute insurance
            ;; schedule ; biannual
            e: car: insurance
            l: credit card                          $-425

        2014/03/23 haircuttery inc
            ;; schedule ; quarterly
            e: misc: haircut
            a: checking up                          $-28

        2014/03/23 lightning energy
            ;; schedule ; bimonthly
            e: bills: electricity
            a: checking up                          $-75

        """)
    with FT.temp_file(schedulefiledata) as temp_schedule_filename:
        with FT.temp_file("") as temp_ledger_file:
            ledgerfile = LedgerFile(temp_ledger_file)
            return_value = scheduler.run_scheduler(ledgerfile, temp_schedule_filename)
            assert not return_value

            actual_data = FT.read_file(temp_schedule_filename)
            expected_data = schedulefiledata

    assert actual_data == expected_data


@mock.patch(__name__ + ".scheduler.handle_error")
def test_scheduler_error(mock_error):
    schedulefiledata = ";; scheduler enter 321 days"
    with FT.temp_file(schedulefiledata) as temp_schedule_filename:
        ledgerfile = None  # is going to error before we use ledgerfile
        scheduler.run_scheduler(ledgerfile, temp_schedule_filename)
        expected = dedent("""\
            Invalid schedule file config:
            ;; scheduler enter 321 days
            Expected:
            ;; scheduler ; enter N days""")
        mock_error.assert_called_once_with(expected)


@mock.patch(__name__ + ".scheduler.print")
def test_next_scheduled_date(mock_print):
    with FT.temp_file(schedule_testdata) as tempfile:
        return_value = scheduler.print_next_scheduled_date(tempfile)
    assert return_value is None
    mock_print.assert_called_once_with("2007/07/07")


@mock.patch(__name__ + ".scheduler.print")
def test_next_scheduled_date_no_next(mock_print):
    with FT.temp_file(";; scheduler ; enter 45 days") as tempfile:
        return_value = scheduler.print_next_scheduled_date(tempfile)
    assert return_value is None
    mock_print.assert_called_once_with("")


@mock.patch(__name__ + ".scheduler.handle_error")
def test_next_scheduled_date_scheduler_exception(mock_error):
    schedulefile_data = ";; scheduler enter 567 days"
    with FT.temp_file(schedulefile_data) as temp_schedule_filename:
        scheduler.print_next_scheduled_date(temp_schedule_filename)
        expected = dedent("""\
                Invalid schedule file config:
                ;; scheduler enter 567 days
                Expected:
                ;; scheduler ; enter N days""")
        mock_error.assert_called_once_with(expected)
