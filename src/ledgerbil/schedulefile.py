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

from .ledgerfile import LedgerFile, remove_trailing_blank_lines
from .schedulething import ScheduleThing


class ScheduleFile(LedgerFile):
    def __init__(self, filename):
        ScheduleThing.do_file_config = True
        ScheduleThing.enter_days = 0
        ScheduleThing.entry_boundary_date = None
        super().__init__(filename, reconcile_account=None)

    def add_thing_from_lines(self, lines):
        lines = remove_trailing_blank_lines(lines)
        if lines:
            thing = ScheduleThing(lines)
            self.add_things([thing])

    def next_scheduled_date(self):
        self.sort()
        for thing in self.things:
            if thing.is_transaction:
                return thing.get_date_string()

        return ""
