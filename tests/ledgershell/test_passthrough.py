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
