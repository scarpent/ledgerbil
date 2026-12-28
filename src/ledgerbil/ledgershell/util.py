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

import re
from collections import namedtuple

from ..util import get_float

AMOUNT = r"-?[\d,.]+"
DOLLARS_REGEX = re.compile(rf"^\s*(?:(\$\s*{AMOUNT}|0(?=  )))(.*)$")
SHARES_REGEX = re.compile(rf"\s*({AMOUNT}) ([a-zA-Z]+)(.*)$")
FIRST_DOLLAR_AMOUNT_REGEX = re.compile(rf"^.*?\$\s*({AMOUNT}).*$")

# example match: '17-Feb-09 - 17-May-30   <Total>   $ 90.00   $ 90.00'
PAYEE_SUBTOTAL_REGEX = re.compile(r"^.*?\$\s*(\S+)\s*\$.*$")

# Have balance --flat show each account's own amount. Up to ledger 3.4.1, an
# account with postings of its own also includes its subaccounts' amounts
# (ledger issue #1987). Only the final total line has no parent.
OWN_AMOUNTS = ("--total", "parent ? amount : total")

AccountBalance = namedtuple("AccountBalance", "account amount symbol")


def get_account_balance(line, shares=False, strip_account=True):
    if shares:
        match = SHARES_REGEX.match(line)
        if match:
            amount, symbol, account = match.groups()
    else:
        match = DOLLARS_REGEX.match(line)
        if match:
            amount, account = match.groups()
            symbol = "$"

    if not match:
        return None

    return AccountBalance(
        account.strip() if strip_account else account, get_float(amount), symbol
    )


def get_account_balance_generic(line):
    balance = get_account_balance(line, shares=False)
    if not balance:
        return get_account_balance(line, shares=True)
    return balance


def get_payee_subtotal(line):
    DOLLARS = 0
    match = PAYEE_SUBTOTAL_REGEX.match(line)
    if match:
        return get_float(match.groups()[DOLLARS])
    return None


def get_first_dollar_amount_float(line):
    DOLLARS = 0
    match = FIRST_DOLLAR_AMOUNT_REGEX.match(line)
    if match:
        return get_float(match.groups()[DOLLARS])
    return None
