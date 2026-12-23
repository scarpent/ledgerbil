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
import sys

from ledgerbil import ledgerbil, settings_getter
from ledgerbil.colorable import Colorable, use_color
from ledgerbil.ledgershell import grid, investments, passthrough

CONFIG_HELP = (
    "ledgerbil.toml to use, ahead of $LEDGERBIL_CONFIG and looking in the "
    "current directory and its parents"
)


def get_config_path(argv):
    """Find --config before building the parser.

    Some parser defaults come from settings (e.g. investments accounts), so
    the config has to be loaded first.
    """
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--config")
    args, _ = parser.parse_known_args(argv)
    return args.config


def get_parser():
    parser = argparse.ArgumentParser(
        prog="ledgerbil",
        description=ledgerbil.DESCRIPTION,
        formatter_class=ledgerbil.help_formatter,
    )
    parser.add_argument("--config", metavar="PATH", help=CONFIG_HELP)

    # Also accept --config after the command; SUPPRESS keeps the subparser
    # from overwriting a value given before the command.
    config_parent = argparse.ArgumentParser(add_help=False)
    config_parent.add_argument(
        "--config", metavar="PATH", default=argparse.SUPPRESS, help=CONFIG_HELP
    )
    parents = [config_parent]

    subparsers = parser.add_subparsers(
        dest="subcommand", title="commands", metavar="COMMAND"
    )
    ledgerbil.add_parsers(subparsers, parents)
    grid.add_parser(subparsers, parents)
    investments.add_parser(subparsers, parents)
    passthrough.add_parser(subparsers, parents)

    legacy = parser.add_argument_group("deprecated legacy switches")
    ledgerbil.add_arguments(legacy)

    return parser


def get_parser_with_config(argv):
    config_path = get_config_path(argv)
    if config_path:
        settings_getter.use_config(config_path)
    return get_parser()


def check_no_options_before_command(parser, argv, args):
    """Only --config may come before a command."""
    i = 0
    while i < len(argv) and argv[i].startswith("-"):
        if argv[i] == "--config":
            i += 2
        elif argv[i].startswith("--config="):
            i += 1
        else:
            parser.error(
                f"{argv[i]} can't be combined with the {args.subcommand} command"
            )


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    Colorable.enabled = use_color()

    parser = get_parser_with_config(argv)

    if not argv:
        parser.print_help()
        return 0

    args, extras = parser.parse_known_args(argv)

    if args.subcommand is None:
        if extras:
            parser.error(f"unrecognized arguments: {' '.join(extras)}")
        return ledgerbil.run_ledgerbil(args)

    check_no_options_before_command(parser, argv, args)

    if getattr(args, "passthrough", False):
        return args.func(args, tuple(extras))

    if extras:
        parser.error(f"unrecognized arguments: {' '.join(extras)}")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())  # pragma: no cover
