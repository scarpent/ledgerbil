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

import os
import re
import sys


def use_color():
    """Follow https://no-color.org, and don't color piped output"""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return os.environ.get("TERM") != "dumb" and sys.stdout.isatty()


class Colorable:
    """A value to print in one of the terminal's 16 palette colors.

    The terminal's settings decide how each color looks. In particular,
    "gray" is black (30), and shows up on a black background only if the
    palette makes it lighter. That's on purpose; see Color in the README.
    """

    enabled = True  # main() sets this once, before any output is redirected

    START_CODE = "\033"
    END_CODE = f"{START_CODE}[0m"

    BRIGHT_OFFSET = 60

    COLORS = {
        "black": 30,
        "gray": 30,
        "grey": 30,
        "red": 31,
        "green": 32,
        "yellow": 33,
        "blue": 34,
        "magenta": 35,
        "purple": 35,
        "cyan": 36,
        "white": 37,
    }

    # https://stackoverflow.com/questions/14693701/how-can-i-remove-the-ansi-escape-sequences-from-a-string-in-python  # noqa E501
    # 7-bit C1 ANSI sequences
    ansi_escape = re.compile(
        r"""
        \x1B            # ESC
        (?:             # 7-bit C1 Fe (except CSI)
            [@-Z\\-_]
        |               # or [ for CSI, followed by a control sequence
            \[
            [0-?]*      # Parameter bytes
            [ -/]*      # Intermediate bytes
            [@-~]       # Final byte
        )""",
        re.VERBOSE,
    )

    def __init__(self, color, value, fmt="", bright=False):

        if color not in self.COLORS:
            raise UnsupportedColorError(
                f"I don't know what to do with this color: {color}"
            )

        self.my_color = color
        self.value = value
        self.bright = bright
        self.format_string = fmt

    def __repr__(self):
        return (
            f"Colorable({self.my_color!r}, {self.value!r}, "
            f"fmt={self.format_string!r}, bright={self.bright!r})"
        )

    def __str__(self):
        text = f"{self.value:{self.format_string}}"
        if not Colorable.enabled:
            return text
        start = self.ansi_sequence(self.COLORS[self.my_color], bright=self.bright)
        return f"{start}{text}{self.END_CODE}"

    def __len__(self):
        return len(self.value)

    def __eq__(self, other):
        if not isinstance(other, Colorable):
            return NotImplemented
        return vars(self) == vars(other)

    def ansi_sequence(self, code, bright=False):
        offset = self.BRIGHT_OFFSET if bright else 0
        color = code + offset
        return f"{self.START_CODE}[0;{color}m"

    @staticmethod
    def get_plain_string(ansi_string):
        return Colorable.ansi_escape.sub("", ansi_string)


class UnsupportedColorError(Exception):
    pass
