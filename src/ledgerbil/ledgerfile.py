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

import sys
from datetime import date
from operator import attrgetter

from .ledgerthing import LedgerThing
from .util import assert_only_one_matching_account


class LedgerFile:
    STARTING_DATE = date(1899, 1, 1)
    thing_counter = -1

    def __init__(self, filename, reconcile_account=None):
        self.filename = filename
        self.rec_account = reconcile_account  # Could be partial or regex
        self.reset()

    def reset(self):
        self.things = []
        self.rec_account_matched = None  # Full account name
        self.read_file()

    def read_file(self):
        if not self.is_writable():
            sys.exit(-1)

        current_lines = []
        with open(self.filename, "r", encoding="utf-8") as the_file:
            for line in the_file:
                line = line.rstrip()

                if LedgerThing.is_new_thing(line):
                    self.add_thing_from_lines(current_lines)
                    current_lines = []

                current_lines.append(line)

        self.add_thing_from_lines(current_lines)

    def is_writable(self):
        # Catch read-only files as well as bad filenames
        try:
            with open(self.filename, "r+"):
                return True
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return False

    def add_thing_from_lines(self, lines):
        lines = remove_trailing_blank_lines(lines)
        if lines:
            thing = LedgerThing(lines, self.rec_account)
            self.add_things([thing])

    def add_things(self, things):
        for thing in things:
            self.thing_counter += 1
            thing.thing_number = self.thing_counter
            self.things.append(thing)

            if self.rec_account and thing.rec_account_matched:
                if not self.rec_account_matched:
                    self.rec_account_matched = thing.rec_account_matched
                else:
                    assert_only_one_matching_account(
                        {self.rec_account_matched, thing.rec_account_matched}
                    )

    def sort(self):
        current_date = self.STARTING_DATE

        for thing in self.things:
            if thing.thing_date is None:
                thing.thing_date = current_date
            else:
                current_date = thing.thing_date

        self.things.sort(key=attrgetter("thing_date", "thing_number"))

    def print_file(self):
        for thing in self.things:
            for line in thing.get_lines():
                print(line)
            print()

    def write_file(self):
        with open(self.filename, "w", encoding="utf-8") as the_file:
            the_file.writelines(
                "\n".join(thing.get_lines()) + "\n\n" for thing in self.things
            )


def remove_trailing_blank_lines(lines):
    for line in reversed(lines):
        if line == "":
            lines.pop()
        else:
            break

    return lines
