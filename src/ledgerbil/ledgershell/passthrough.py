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

import argparse
from textwrap import dedent

from .runner import get_ledger_command, get_ledger_output

DESCRIPTION = dedent("""\
    Pass through args to ledger, running ledger with config from
    ledgerbil.toml
""")

PARSER_OPTIONS = {
    "description": DESCRIPTION,
    "formatter_class": (
        lambda prog: argparse.RawDescriptionHelpFormatter(
            prog, max_help_position=40, width=71
        )
    ),
}


def add_parser(subparsers, parents=()):
    parser = subparsers.add_parser(
        "pass",
        parents=parents,
        help="passthrough to ledger",
        **PARSER_OPTIONS,
    )
    add_arguments(parser)
    parser.set_defaults(func=run, passthrough=True)


def add_arguments(parser):
    parser.add_argument(
        "--command", action="store_true", help="print ledger command used"
    )


def run(args, ledger_args=()):
    if not ledger_args:
        return 0

    if args.command:
        print(" ".join(get_ledger_command(ledger_args)))

    print(get_ledger_output(ledger_args))
