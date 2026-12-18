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

import ast
import operator as op
import re
import shlex
import sys
from calendar import monthrange
from datetime import date, datetime
from functools import reduce

from .colorable import Colorable
from .ledgerbilexceptions import ERROR_RETURN_VALUE, LdgReconcilerError
from .settings_getter import get_setting

# supported operators
operators = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.BitXor: op.xor,
    ast.USub: op.neg,
    ast.Invert: op.invert,
}


# eval_expr / _eval from: http://stackoverflow.com/a/9558001/2374860
def eval_expr(expr):
    return _eval(ast.parse(expr, mode="eval").body)


def _eval(node):
    if (  # <number> e.g. 1 or -1
        isinstance(node, ast.Constant)
        and isinstance(node.value, int | float)
        and not isinstance(node.value, bool)
    ):
        return node.value
    elif isinstance(node, ast.BinOp):  # <left> <operator> <right>
        return operators[type(node.op)](_eval(node.left), _eval(node.right))
    elif isinstance(node, ast.UnaryOp):  # <operator> <operand> e.g., ~1
        return operators[type(node.op)](_eval(node.operand))
    else:
        raise TypeError(node)


def today():
    """Today's date. The one place ledgerbil reads the clock, so tests can pin it."""
    return date.today()  # pragma: no cover (the clock fixture pins it in tests)


def get_date_string(the_date, the_format=None):
    if not the_format:
        the_format = get_setting("DATE_FORMAT")
    return the_date.strftime(the_format)


def get_date(date_string, the_format=None):
    if not the_format:
        the_format = get_setting("DATE_FORMAT")
    return datetime.strptime(date_string, the_format).date()


def add_months(the_date, months):
    """Move the date by whole months, keeping its day where the month allows.

    A day past the end of the new month becomes its last day: Jan 31 + 1 month
    is Feb 28 (or 29).
    """
    year, month_index = divmod(the_date.month - 1 + months, 12)
    year += the_date.year
    month = month_index + 1
    day = min(the_date.day, monthrange(year, month)[1])
    return the_date.replace(year=year, month=month, day=day)


def is_valid_date(date_string):
    try:
        get_date(date_string)
        return True
    except ValueError:
        return False


def is_integer(value):
    try:
        return re.sub(r"^[-+]", "", value).isdigit()
    except TypeError:
        return False


def is_float(value):
    try:
        float(value)
        return True
    except ValueError:
        return False


def get_float(value):
    return float(re.sub(r"[ $,]", "", value))


def get_start_and_end_range(numbers):
    int_nums = [int(num) for num in numbers]
    return min(int_nums), max(int_nums) + 1


def product(numbers):
    return reduce(op.mul, numbers, 1)


def parse_args(args):
    # args should be a string, but we'll make sure it isn't None
    # (which would cause the string to be read from stdin)
    try:
        return shlex.split(args or "")
    except ValueError as e:
        print(f"*** {e}")
        return None


def get_amount_str(amount, decimals=2):
    # avoid inconsistent zero signage from floating point machinations
    # (especially important for establishing if we're at zero for a
    # balanced statement)
    zero_amount = f"{0:.{decimals}f}"
    return re.sub(r"^-0(\.0+)?$", zero_amount, f"{amount:,.{decimals}f}")


def get_plain_amount(amount, colwidth=1, decimals=2, prefix="$ "):
    amount_formatted = f"{prefix}{get_amount_str(amount, decimals)}"
    return f"{amount_formatted:>{colwidth}}"


def get_colored_amount(
    amount, colwidth=1, decimals=2, prefix="$ ", positive="green", zero="green"
):

    amount_formatted = f"{prefix}{get_amount_str(amount, decimals)}"
    # avoid inconsistent 0 coloring from round/float intrigue
    if amount_formatted == f"{prefix}{0:.{decimals}f}":
        amount = 0

    if amount == 0:
        color = zero
    elif amount < 0:
        color = "red"
    else:
        color = positive

    return str(Colorable(color, amount_formatted, f">{colwidth}"))


def assert_only_one_matching_account(accounts):
    if len(set(accounts)) > 1:
        message = "More than one matching account:\n"
        for account in sorted(accounts):
            message += f"    {account}\n"
        raise LdgReconcilerError(message[:-1])


def handle_error(message):
    print(message, file=sys.stderr)
    return ERROR_RETURN_VALUE
