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

from unittest import mock

import pytest

from ledgerbil.colorable import Colorable, UnsupportedColorError, use_color


def test_len():
    """Colorable len should equal plain value len without ansi codes"""
    colorable = Colorable("red", "glarg")
    assert len(colorable) == 5


def test_ansi_sequence_color_codes():
    """Color codes should equal expected start codes"""
    c = Colorable("white", None)
    for _, value in Colorable.COLORS.items():
        assert c.ansi_sequence(value) == f"\033[0;{value}m"


def test_ansi_sequence_bright_colors():
    """Bright color codes should equal expected start codes"""
    c = Colorable("white", None)
    for _, value in Colorable.COLORS.items():
        expected = f"\033[0;{value + c.BRIGHT_OFFSET}m"
        assert c.ansi_sequence(value, bright=True) == expected


def test_color():
    """Colorable ansi sequences should equal expected sequences"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, "blarg")
        assert str(c) == f"\x1b[0;{value}mblarg\x1b[0m"


def test_color_bright():
    """Colorable bright ansi sequences should equal expected sequences"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, "blarg", bright=True)
        assert str(c) == f"\x1b[0;{value + 60}mblarg\x1b[0m"


def test_color_colwidth_ten_as_string():
    """Colorable column width should pad appropriately"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, "blarg", fmt="10")
        assert str(c) == f"\x1b[0;{value}mblarg     \x1b[0m"


def test_color_colwidth_ten_as_number():
    """Colorable column width should pad appropriately"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, "blarg", fmt=10)
        assert str(c) == f"\x1b[0;{value}mblarg     \x1b[0m"


def test_color_colwidth_ten_right_adjusted():
    """Colorable column width right adjusted should pad appropriately"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, "blarg", fmt=">10")
        assert str(c) == f"\x1b[0;{value}m     blarg\x1b[0m"


def test_color_with_commas():
    """Colorable should add commas for thousands if specified in format"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, 5000, fmt=",")
        assert str(c) == f"\x1b[0;{value}m5,000\x1b[0m"


def test_color_with_floats():
    """Colorable should apply float formatting if specified"""
    for key, value in Colorable.COLORS.items():
        c = Colorable(key, 5000.127, fmt="9.2f")
        assert str(c) == f"\x1b[0;{value}m  5000.13\x1b[0m"


def test_not_enabled(monkeypatch):
    """With color off, the value is still formatted"""
    monkeypatch.setattr(Colorable, "enabled", False)
    assert str(Colorable("red", 5000, fmt=">10,")) == "     5,000"


@pytest.mark.parametrize(
    "env, isatty, expected",
    [
        ({}, True, True),
        ({}, False, False),
        ({"TERM": "dumb"}, True, False),
        ({"NO_COLOR": "1"}, True, False),
        ({"NO_COLOR": ""}, True, True),
        ({"FORCE_COLOR": "1"}, False, True),
        ({"NO_COLOR": "1", "FORCE_COLOR": "1"}, True, False),
    ],
)
def test_use_color(env, isatty, expected):
    with (
        mock.patch.dict("os.environ", env, clear=True),
        mock.patch("sys.stdout.isatty", return_value=isatty),
    ):
        assert use_color() is expected


def test_get_plain_string():
    """get_plain_string should return string without ansi sequences"""
    assert Colorable.get_plain_string("\x1b[0;31mblah\x1b[0m") == "blah"


def test_unsupported_color_error():
    """A color string that doesn't exist in COLORS dict should error"""
    with pytest.raises(UnsupportedColorError) as excinfo:
        Colorable("badcolor", None)
    expected = "I don't know what to do with this color: badcolor"
    assert str(excinfo.value) == expected


def test_equality():
    a = Colorable("green", "testing")
    b = Colorable("green", "testing")
    c = Colorable("red", "testing")
    assert a == b
    assert a != c
    assert a != str(a)


def test_equality_not_enabled(monkeypatch):
    """Different colors should differ even when color is off"""
    monkeypatch.setattr(Colorable, "enabled", False)
    assert Colorable("green", "testing") != Colorable("red", "testing")


@pytest.mark.parametrize(
    "test_input, expected",
    [
        (("purple", "hello"), "Colorable('purple', 'hello', fmt='', bright=False)"),
        (
            ("green", "dude", ">20", True),
            "Colorable('green', 'dude', fmt='>20', bright=True)",
        ),
        (("red", 42), "Colorable('red', 42, fmt='', bright=False)"),
        (("red", "it's"), """Colorable('red', "it's", fmt='', bright=False)"""),
    ],
)
def test_repr(test_input, expected):
    assert repr(Colorable(*test_input)) == expected
