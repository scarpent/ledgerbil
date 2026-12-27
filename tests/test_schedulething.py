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

from datetime import date, datetime
from textwrap import dedent

import pytest

from ledgerbil import schedulething as ST
from ledgerbil import util
from ledgerbil.ledgerbilexceptions import LdgSchedulerError
from ledgerbil.schedulething import ScheduleThing


@pytest.fixture(autouse=True)
def reset_schedule_thing():
    """ScheduleThing keeps the file config in class attributes."""
    ScheduleThing.do_file_config = True
    ScheduleThing.enter_days = 0
    ScheduleThing.entry_boundary_date = None


def test_repr():
    lines = [
        "2013/06/29 lightning energy",
        "    ;; schedule ; monthly ; 12th ; ; auto",
        "    e: xyz",
        "    l: abc         $-10",
    ]
    ScheduleThing.do_file_config = False
    schedulething = ScheduleThing(lines)
    assert repr(schedulething) == f"ScheduleThing({lines})"
    assert isinstance(eval(repr(schedulething)), ScheduleThing)


@pytest.fixture(autouse=True)
def today(clock):
    clock.today = date(2026, 1, 15)


@pytest.mark.parametrize(
    "config, enter_days, boundary",
    [
        (";; scheduler ; enter 7 days", 7, date(2026, 1, 22)),
        (";;scheduler;enter 7 days;;", 7, date(2026, 1, 22)),
        (";;scheduler;;", 0, date(2026, 1, 15)),
        (";;   scheduler   ; enter 0 day ; comment", 0, date(2026, 1, 15)),
    ],
)
def test_file_config(config, enter_days, boundary):
    ScheduleThing([config])
    assert ScheduleThing.enter_days == enter_days
    assert ScheduleThing.entry_boundary_date == boundary


def test_invalid_file_config():
    with pytest.raises(LdgSchedulerError) as excinfo:
        ScheduleThing([";; shceduler ; enter 7 days"])
    expected = dedent("""\
        Invalid schedule file config:
        ;; shceduler ; enter 7 days
        Expected:
        ;; scheduler ; enter N days""")
    assert str(excinfo.value) == expected


@pytest.fixture
def enter_7_days():
    """Entries are due through 2026/01/22."""
    ScheduleThing([";; scheduler ; enter 7 days"])


def lightning_energy(first_date, schedule):
    return ScheduleThing(
        [
            f"{first_date} lightning energy",
            f"    ;; schedule ; {schedule}",
            "    blah blah blah",
        ]
    )


@pytest.mark.usefixtures("enter_7_days")
@pytest.mark.parametrize(
    "first_date, schedule, count, next_date",
    [
        ("2026/01/15", "monthly", 1, date(2026, 2, 15)),
        ("2025/12/15", "monthly", 2, date(2026, 2, 15)),
        ("2026/03/15", "monthly", 0, date(2026, 3, 15)),
        ("2026/01/15", "bimonthly", 1, date(2026, 3, 15)),
        ("2026/01/15", "quarterly", 1, date(2026, 4, 15)),
        ("2026/01/15", "biannual", 1, date(2026, 7, 15)),
        ("2026/01/15", "yearly", 1, date(2027, 1, 15)),
        ("2025/01/15", "yearly", 2, date(2027, 1, 15)),
    ],
)
def test_scheduled_entries(first_date, schedule, count, next_date):
    schedule_thing = lightning_energy(first_date, schedule)
    assert len(schedule_thing.get_scheduled_entries()) == count
    assert schedule_thing.thing_date == next_date


@pytest.mark.usefixtures("enter_7_days")
def test_scheduled_entry_content():
    entries = lightning_energy("2026/01/15", "monthly").get_scheduled_entries()
    assert entries[0].get_lines() == [
        "2026/01/15 lightning energy",
        "    blah blah blah",
    ]


@pytest.fixture
def plain_thing():
    """A schedule thing without the file config step."""
    ScheduleThing.do_file_config = False
    return ScheduleThing(
        ["2013/06/29 lightning energy", "    ;; schedule ; monthly ; 12th ; ; auto"]
    )


@pytest.mark.parametrize(
    "the_date, day, expected",
    [
        (date(2013, 8, 31), 31, date(2013, 8, 31)),  # fine
        (date(2013, 8, 31), 99, date(2013, 8, 31)),  # too many days
    ],
)
def test_get_safe_date(plain_thing, the_date, day, expected):
    assert plain_thing.get_safe_date(the_date, day) == expected


@pytest.mark.usefixtures("enter_7_days")
def test_get_entry_thing():
    schedule_thing = lightning_energy("2013/06/13", "monthly")
    schedule_thing.thing_date = date(2013, 7, 1)
    assert schedule_thing.get_entry_thing().get_lines() == [
        "2013/07/01 lightning energy",
        "    blah blah blah",
    ]


@pytest.mark.usefixtures("enter_7_days")
@pytest.mark.parametrize(
    "first_date, config, days, interval",
    [
        # days are sorted
        ("2013/06/05", "monthly ; eom30 2 15 ; 3 ; auto", ["02", "15", "eom30"], 3),
        ("2013/06/05", "monthly ; 15 eom30 ;   ; auto", ["15", "eom30"], 1),
        ("2013/06/05", "monthly ; 15 eom30", ["15", "eom30"], 1),
        ("2013/06/27", "monthly ;  ;  2 ", ["27"], 2),  # days default to the date
        ("2013/06/13", "monthly", ["13"], 1),
        ("2013/06/13", "bimonthly", ["13"], 2),
        ("2013/06/13", "quarterly ; 6th ; 3", ["06"], 9),
        ("2013/06/13", "biannual ; 9th", ["09"], 6),
        ("2013/06/22", "yearly ; ; 5", ["22"], 60),
    ],
)
def test_thing_config(first_date, config, days, interval):
    schedule_thing = ScheduleThing(
        [f"{first_date} lightning energy", f"    ;; schedule ; {config}"]
    )
    assert schedule_thing.interval_uom == ST.INTERVAL_MONTH
    assert schedule_thing.days == days
    assert schedule_thing.interval == interval


@pytest.mark.usefixtures("enter_7_days")
@pytest.mark.parametrize(
    "config, error",
    [
        (";; schedule", "Not enough parameters"),
        (";; scheduble ; monthly", '"schedule" label not found in expected place.'),
        (
            ";; schedule ; lunarly",
            (
                'Interval UOM "lunarly" not recognized. Supported UOMs: '
                "daily, weekly, monthly, bimonthly, quarterly, biannual, yearly."
            ),
        ),
    ],
)
def test_invalid_thing_config(config, error):
    with pytest.raises(LdgSchedulerError) as excinfo:
        ScheduleThing(["2013/06/05 lightning energy", f"    {config}"])
    assert str(excinfo.value) == (
        f"Invalid schedule thing config:\n    {config}\n{error}"
    )


@pytest.mark.usefixtures("enter_7_days")
@pytest.mark.parametrize(
    "first_date, config, next_date",
    [
        ("2013/06/05", "monthly ; eom ; ; auto", date(2013, 6, 30)),
        ("2013/06/30", "monthly ; eom ; ; auto", date(2013, 7, 31)),  # on the day
        ("2013/07/30", "monthly ; eom30 ; ; auto", date(2013, 8, 30)),
        ("2013/06/05", "monthly ; 12th ; ; auto", date(2013, 6, 12)),
        ("2013/06/17", "monthly ; 12th ; ; auto", date(2013, 7, 12)),
        ("2013/06/12", "monthly ; 12th ; ; auto", date(2013, 7, 12)),
        ("2013/06/28", "monthly ; 1st", date(2013, 7, 1)),
        ("2013/06/05", "monthly ; 7th, 12th ; ; auto", date(2013, 6, 7)),
        ("2013/06/08", "monthly ; 7th, 12th", date(2013, 6, 12)),
        ("2013/06/27", "monthly ; 7th, 27th ; ; auto", date(2013, 7, 7)),
        ("2013/06/15", "monthly ; 15th ; 3 ; auto", date(2013, 9, 15)),
        ("2011/02/28", "monthly ; eom ; 12 ; auto", date(2012, 2, 29)),  # leap
        ("2012/02/29", "monthly ; eom ; 12 ; auto", date(2013, 2, 28)),  # leap
        ("2013/01/31", "monthly ; 29th ; 1 ; auto", date(2013, 2, 28)),
        ("2013/01/30", "monthly ; 30th ; 1 ; auto", date(2013, 2, 28)),
        ("2013/07/15", "monthly ; 70th ; 1 ; auto", date(2013, 7, 31)),
    ],
)
def test_get_next_date(first_date, config, next_date):
    schedule_thing = ScheduleThing(
        [f"{first_date} lightning energy", f"    ;; schedule ; {config}"]
    )
    assert schedule_thing.get_next_date(schedule_thing.thing_date) == next_date


def test_get_week_day(plain_thing):
    assert plain_thing.get_week_day() == util.ERROR_RETURN_VALUE


@pytest.mark.parametrize(
    "day, the_date, expected",
    [
        ("5", datetime(2013, 6, 16), 5),  # a normal day is itself
        ("30", datetime(2016, 2, 16), 29),
        (ST.EOM, datetime(2013, 6, 16), 30),
        (ST.EOM, datetime(2013, 7, 1), 31),
        (ST.EOM, datetime(2013, 2, 5), 28),
        (ST.EOM, datetime(2012, 2, 5), 29),  # leap year
        (ST.EOM30, datetime(2013, 6, 16), 30),
        (ST.EOM30, datetime(2013, 7, 1), 30),
        (ST.EOM30, datetime(2013, 2, 5), 28),
        (ST.EOM30, datetime(2012, 2, 5), 29),  # leap year
    ],
)
def test_get_month_day(plain_thing, day, the_date, expected):
    assert plain_thing.get_month_day(day, the_date) == expected
