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

from .ledgerbilexceptions import LdgSchedulerError
from .schedulefile import ScheduleFile
from .schedulething import ScheduleThing
from .util import handle_error


def run_scheduler(ledgerfile, schedule_filename):
    try:
        schedulefile = ScheduleFile(schedule_filename)
    except LdgSchedulerError as e:
        return handle_error(str(e))

    print(f"Schedule file (enter days = {ScheduleThing.enter_days}):")

    if ScheduleThing.enter_days == 0:
        return

    schedulefile.sort()

    things_added = 0
    for schedulething in schedulefile.things:
        if schedulething.first_thing:
            continue

        things = schedulething.get_scheduled_entries()
        ledgerfile.add_things(things)
        things_added += len(things)

        for thing in things:
            print(f"\t{thing.thing_date} {thing.payee}")

    entries = "entry" if things_added == 1 else "entries"
    print(f"Added {things_added} {entries}")

    schedulefile.sort()
    schedulefile.write_file()
    ledgerfile.write_file()


def print_next_scheduled_date(schedule_filename):
    try:
        schedule_file = ScheduleFile(schedule_filename)
    except LdgSchedulerError as e:
        return handle_error(str(e))

    print(schedule_file.next_scheduled_date())
