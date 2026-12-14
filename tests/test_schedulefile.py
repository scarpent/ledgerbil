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
