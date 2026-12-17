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

from textwrap import dedent

import pytest

from ledgerbil.schedulefile import ScheduleFile

schedule_testdata = dedent("""\
    ;; scheduler ; enter 45 days

    2016/10/31 absolute insurance
        ;; schedule ; monthly ; 15 ; 6 ; auto
        e: car: insurance
        l: credit card                          $-425

    2007/07/07 lightning energy
        ;; schedule ; monthly ; 12th 21st; ; auto
        e: bills: electricity
        a: checking up                          $-75

    2018/03/23 lorem ipsum
        ;; schedule ; monthly ; 15 ; 6 ; auto
        e: dolor
        a: cash                                 $-45
    """)


@pytest.mark.parametrize(
    "schedule_data, expected",
    [(schedule_testdata, "2007/07/07"), (";; scheduler ; enter 45 days", "")],
    ids=["next", "none"],
)
def test_next_scheduled_date(ledger_file, schedule_data, expected):
    schedulefile = ScheduleFile(ledger_file(schedule_data, "schedule.ldg"))
    assert schedulefile.next_scheduled_date() == expected


def test_add_thing_with_no_lines(ledger_file):
    schedulefile = ScheduleFile(
        ledger_file(";; scheduler ; enter 45 days", "schedule.ldg")
    )
    assert len(schedulefile.things) == 1
    schedulefile.add_thing_from_lines([])
    assert len(schedulefile.things) == 1
