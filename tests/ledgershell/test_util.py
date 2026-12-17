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

import pytest

from ledgerbil.ledgershell import util


@pytest.mark.parametrize(
    "test_input, expected",
    [
        ("         5.000 yyzxx  fu: bar", util.AccountBalance("fu: bar", 5.0, "yyzxx")),
        ("             $ 17.37  car: gas", util.AccountBalance("car: gas", 17.37, "$")),
        ("abc", None),
    ],
)
def test_get_account_balance_generic(test_input, expected):
    assert util.get_account_balance_generic(test_input) == expected


@pytest.mark.parametrize(
    "test_input, expected",
    [
        # shares=False is default, so this won't match
        (("         5.000 yyzxx  fu: bar",), None),
        # if we specify shares=True, won't match on $
        (("             $ 17.37  car: gas", True), None),
        # not stripping the account
        (
            ("        -5.000 yyzxx    fu: bar", True, False),
            util.AccountBalance("    fu: bar", -5.0, "yyzxx"),
        ),
        (
            ("$ -17.37  car: gas", False, False),
            util.AccountBalance("  car: gas", -17.37, "$"),
        ),
    ],
)
def test_get_account_balance_x(test_input, expected):
    assert util.get_account_balance(*test_input) == expected


@pytest.mark.parametrize(
    "test_input, expected",
    [
        ("17-Feb-09 - 17-May-30   <Total>   $ 90.00   $ 90.00", 90.0),
        ("fubar", None),
        ("", None),
    ],
)
def test_get_payee_subtotal(test_input, expected):
    assert util.get_payee_subtotal(test_input) == expected


@pytest.mark.parametrize(
    "test_input, expected",
    [
        ("$1.23", 1.23),
        ("$-1.23", -1.23),
        ("$ 1.23", 1.23),
        ("$ -1.23", -1.23),
        ("              $1.23", 1.23),
        ("abc           $-1.23", -1.23),
        ("              $1.23 fubar", 1.23),
        ("              $1.23 $4.56 fubar", 1.23),
        ("              $1.23 fubar $4.56", 1.23),
        ("123", None),
    ],
)
def test_get_first_dollar_amount_float(test_input, expected):
    assert util.get_first_dollar_amount_float(test_input) == expected
