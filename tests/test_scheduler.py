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
from pathlib import Path
from textwrap import dedent

import pytest

from ledgerbil import scheduler, util
from ledgerbil.ledgerbilexceptions import ERROR_RETURN_VALUE
from ledgerbil.ledgerfile import LedgerFile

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
    assert Path(schedule_file).read_text(encoding="utf-8") == get_schedule_file(
        util.get_date_string(after), schedule, enter_days
    )


def test_run_enter_days_less_than_one(ledger_file):
    """With enter 0 days, nothing is entered and the schedule is untouched."""
    schedule_data = dedent("""\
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
    schedule_file = ledger_file(schedule_data, "schedule.ldg")
    journal = ledger_file("")

    assert not scheduler.run_scheduler(LedgerFile(journal), schedule_file)
    assert Path(schedule_file).read_text(encoding="utf-8") == schedule_data
    assert Path(journal).read_text(encoding="utf-8") == ""


@pytest.mark.parametrize(
    "run",
    [
        lambda schedule_file: scheduler.run_scheduler(None, schedule_file),
        scheduler.print_next_scheduled_date,
    ],
    ids=["run_scheduler", "print_next_scheduled_date"],
)
def test_bad_schedule_config(ledger_file, capsys, run):
    schedule_file = ledger_file(";; scheduler enter 321 days", "schedule.ldg")
    assert run(schedule_file) == ERROR_RETURN_VALUE
    assert capsys.readouterr().err == dedent("""\
        Invalid schedule file config:
        ;; scheduler enter 321 days
        Expected:
        ;; scheduler ; enter N days
        """)


@pytest.mark.parametrize(
    "schedule_data, expected",
    [(schedule_testdata, "2007/07/07\n"), (";; scheduler ; enter 45 days", "\n")],
    ids=["next", "none"],
)
def test_print_next_scheduled_date(ledger_file, capsys, schedule_data, expected):
    schedule_file = ledger_file(schedule_data, "schedule.ldg")
    assert scheduler.print_next_scheduled_date(schedule_file) is None
    assert capsys.readouterr().out == expected
