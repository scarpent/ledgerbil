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
from functools import partial
from textwrap import dedent

from .ledgerbilexceptions import LdgReconcilerError
from .ledgerfile import LedgerFile
from .reconciler import reconciled_status, run_reconciler
from .scheduler import print_next_scheduled_date, run_scheduler
from .settings_getter import CONFIG_FILENAME, get_setting
from .util import handle_error


def run_ledgerbil(args):

    if args.next_scheduled_date:
        if not args.schedule:
            return handle_error("error: -s/--schedule is required")
        return print_next_scheduled_date(args.schedule)

    if args.reconciled_status:
        return reconciled_status()

    if not args.file:
        return handle_error("error: -f/--file is required")

    try:
        ledgerfiles = [LedgerFile(f, args.reconcile) for f in args.file]
    except LdgReconcilerError as e:
        return handle_error(str(e))

    if args.reconcile:
        if not matching_account_found(ledgerfiles, args.reconcile):
            return
        return run_reconciler(ledgerfiles)

    if args.schedule:
        error = run_scheduler(ledgerfiles[0], args.schedule)
        if error:
            return error

    if args.sort:
        for ledgerfile in ledgerfiles:
            ledgerfile.sort()
            ledgerfile.write_file()


def use_default_file(parser, args):
    """Fill in -f from journal_file in ledgerbil.toml if not given."""
    if args.file:
        return
    journal_file = get_setting("JOURNAL_FILE")
    if not journal_file:
        parser.error(
            "the following arguments are required: -f/--file "
            f"(or set journal_file in {CONFIG_FILENAME})"
        )
    args.file = [journal_file]


def run_reconcile_command(parser, args):
    if args.reconciled_status:
        if args.reconcile:
            parser.error("ACCOUNT can't be used with --status")
    elif not args.reconcile:
        parser.error("ACCOUNT is required unless --status is given")
    if not args.reconciled_status:
        use_default_file(parser, args)
    return run_ledgerbil(args)


def run_sort_command(parser, args):
    use_default_file(parser, args)
    return run_ledgerbil(args)


def run_schedule_command(parser, args):
    if not args.schedule:
        args.schedule = get_setting("SCHEDULE_FILE")
        if not args.schedule:
            parser.error(
                "the following arguments are required: SCHEDULE_FILE "
                f"(or set schedule_file in {CONFIG_FILENAME})"
            )
    if not args.next_scheduled_date:
        use_default_file(parser, args)
    return run_ledgerbil(args)


def matching_account_found(ledgerfiles, reconcile_account):
    if any(lf.rec_account_matched for lf in ledgerfiles):
        return True
    else:
        print(f'No matching account found for "{reconcile_account}"')
        return False


DESCRIPTION = dedent("""\
    ledgerbil works with ledger cli files. It supports a vague subset of
    ledger as used and tested by its author.

    It is biased, if not welded, to dollars as the default commodity, and
    assumes commas as the thousands separator. These things are unlikely
    to change this point.

    Some features work on ledger files independently of the ledger cli
    program itself, while others use ledger to report on ledger data in
    ways not currently supported by ledger. (Or at least, in ways not
    understood by the author.)

    Settings come from a ledgerbil.toml kept with your ledger files; see
    sample/ledgerbil.toml. Run a command with -h to see its help.
""")


def help_formatter(prog):
    return argparse.RawDescriptionHelpFormatter(prog, max_help_position=40)


def add_parsers(subparsers, parents=()):
    """Add the core subcommands, which run through run_ledgerbil."""

    def add(name, help_text, aliases=(), **defaults):
        parser = subparsers.add_parser(
            name,
            aliases=aliases,
            parents=parents,
            help=help_text,
            description=help_text,
            formatter_class=help_formatter,
        )
        parser.set_defaults(func=run_ledgerbil, **defaults)
        return parser

    def add_file_argument(parser, help_text="ledger file(s) to be processed"):
        parser.add_argument(
            "-f",
            "--file",
            type=str,
            action="append",
            default=[],
            help=f"{help_text}; defaults to journal_file from {CONFIG_FILENAME}",
        )

    parser = add(
        "reconcile",
        "interactively reconcile an account; -s to check reconciled status",
    )
    parser.add_argument("reconcile", metavar="ACCOUNT", nargs="?", help="account regex")
    add_file_argument(parser, "ledger file(s) to be processed (not used by -s)")
    parser.add_argument(
        "-s",
        "--status",
        dest="reconciled_status",
        action="store_true",
        help=(
            "show accounts where reconciler previous balance differs from "
            "cleared balance in ledger"
        ),
    )
    parser.set_defaults(func=partial(run_reconcile_command, parser))

    parser = add("sort", "sort ledger file(s) by transaction date", sort=True)
    add_file_argument(parser)
    parser.set_defaults(func=partial(run_sort_command, parser))

    parser = add("schedule", "add due scheduled transactions to a ledger file")
    parser.add_argument(
        "schedule",
        metavar="SCHEDULE_FILE",
        nargs="?",
        help=f"scheduled transactions file; defaults to schedule_file from "
        f"{CONFIG_FILENAME}",
    )
    add_file_argument(parser, "ledger file to add entries to (not used by -n)")
    parser.add_argument(
        "-S",
        "--sort",
        action="store_true",
        help="sort the ledger file after adding entries",
    )
    parser.add_argument(
        "-n",
        "--next-date",
        dest="next_scheduled_date",
        action="store_true",
        help="show the date of the next scheduled transaction and exit",
    )
    parser.set_defaults(func=partial(run_schedule_command, parser))


def add_arguments(parser):
    parser.add_argument(
        "-f",
        "--file",
        type=str,
        action="append",
        default=[],
        help="ledger file(s) to be processed",
    )
    parser.add_argument(
        "-S", "--sort", action="store_true", help="sort the file(s) by transaction date"
    )
    parser.add_argument(
        "-r",
        "--reconcile",
        type=str,
        metavar="ACCT",
        help=(
            "interactively reconcile ledger file(s) with this account regex; "
            "scheduler/sort have no effect if also specified"
        ),
    )
    parser.add_argument(
        "-R",
        "--reconciled-status",
        action="store_true",
        help=(
            "show accounts where reconciler previous balance "
            "differs from cleared balance in ledger"
        ),
    )
    parser.add_argument(
        "-s",
        "--schedule",
        type=str,
        metavar="FILE",
        help=(
            "scheduled transactions file, with new entries to be added to -f ledger "
            "file; if given multiple ledger files, will use the first; if --sort also "
            "specified, sorts the ledger file after entries have been added"
        ),
    )
    parser.add_argument(
        "-n",
        "--next-scheduled-date",
        action="store_true",
        help="show the date of the next scheduled transaction",
    )
