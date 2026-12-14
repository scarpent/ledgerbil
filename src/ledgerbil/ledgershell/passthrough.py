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


def get_args(args):
    parser = argparse.ArgumentParser(prog="ledgerbil pass", **PARSER_OPTIONS)
    add_arguments(parser)
    args, ledger_args = parser.parse_known_args(args)
    return args, tuple(ledger_args)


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


def main(argv=None):
    args, ledger_args = get_args(argv or [])
    return run(args, ledger_args)
