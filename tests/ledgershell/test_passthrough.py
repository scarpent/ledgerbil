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

from ledgerbil import __main__ as main
from ledgerbil.ledgershell import passthrough


@mock.patch.object(passthrough, "get_ledger_output")
def test_main(mock_ledger_output, capsys):
    bill_the_cat_sayeth = "ACKPHFT THBBFT!!"
    mock_ledger_output.return_value = bill_the_cat_sayeth
    expected = ("argle", "bargle")
    main.main(["pass", *expected])
    mock_ledger_output.assert_called_once_with(expected)
    assert capsys.readouterr().out == bill_the_cat_sayeth + "\n"


@mock.patch.object(passthrough, "get_ledger_command")
@mock.patch.object(passthrough, "get_ledger_output")
def test_main_with_command(mock_ledger_output, mock_ledger_cmd, capsys):
    bill_the_cat_sayeth = "ACKPHFT THBBFT!!"
    mock_ledger_output.return_value = bill_the_cat_sayeth
    mock_ledger_cmd.return_value = ["a", "b"]
    main.main(["pass", "argle", "bargle", "--command"])
    mock_ledger_cmd.assert_called_once_with(("argle", "bargle"))
    mock_ledger_output.assert_called_once_with(("argle", "bargle"))
    assert capsys.readouterr().out == f"a b\n{bill_the_cat_sayeth}\n"


@mock.patch.object(passthrough, "get_ledger_command")
@mock.patch.object(passthrough, "get_ledger_output")
def test_main_no_args(mock_ledger_output, mock_ledger_cmd, capsys):
    main.main(["pass", "--command"])
    mock_ledger_cmd.assert_not_called()
    mock_ledger_output.assert_not_called()
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("argv, expected", [(["--command"], True), ([], False)])
def test_command_option(parse_cli, argv, expected):
    args, _ = parse_cli("pass", *argv)
    assert args.command is expected
