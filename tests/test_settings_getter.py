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

import os
from pathlib import Path
from textwrap import dedent

import pytest

from ledgerbil import settings_getter


class MockSettingsEmpty:
    pass


class MockSettings:
    DATE_FORMAT = "%Y-%m-%d"


def setup_function():
    settings_getter.settings = MockSettings()


expected_account_aliases = {
    r"^a:": "assets:",
    r"^e:": "expenses:",
    r"^i:": "income:",
    r"^l:": "liabilities:",
}

expected_reconciler_cache_file = os.path.join(
    os.path.expanduser("~"), ".ledgerbil_reconciler_cache"
)


@pytest.mark.parametrize(
    "test_input, expected",
    [
        ("ACCOUNT_ALIASES", expected_account_aliases),
        ("DATE_FORMAT", "%Y/%m/%d"),
        ("DATE_FORMAT_MONTH", "%Y/%m"),
        ("DATE_FORMAT_YEAR", "%Y"),
        ("INVESTMENT_DEFAULT_ACCOUNTS", "401k or ira or mutual"),
        ("INVESTMENT_DEFAULT_END_DATE", "tomorrow"),
        ("NETWORTH_ACCOUNTS", "(^assets ^liabilities)"),
        ("RECONCILER_CACHE_FILE", expected_reconciler_cache_file),
    ],
)
def test_empty_or_missing_settings_defaults(test_input, expected):
    settings_getter.settings = MockSettingsEmpty()
    assert settings_getter.get_setting(test_input) == expected


def test_settings_date_format():
    assert settings_getter.get_setting("DATE_FORMAT") == "%Y-%m-%d"


def test_settings_more_defaulting():
    assert "FUBAR" not in settings_getter.defaults
    assert not hasattr(settings_getter.settings, "FUBAR")

    assert settings_getter.get_setting("FUBAR") is None

    actual = settings_getter.get_setting("FUBAR", default="fubariffic")
    assert actual == "fubariffic"


@pytest.fixture
def no_config_env(monkeypatch, tmp_path):
    """Isolate find_config from the real environment and cwd."""
    monkeypatch.delenv(settings_getter.CONFIG_ENV_VAR, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(
        settings_getter, "LEGACY_SETTINGS_FILE", tmp_path / "pkg" / "settings.py"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_find_config_none(no_config_env):
    assert settings_getter.find_config() is None


def test_find_config_env_var(no_config_env, monkeypatch):
    monkeypatch.setenv(settings_getter.CONFIG_ENV_VAR, "~/some/where.toml")
    assert settings_getter.find_config() == Path("~/some/where.toml").expanduser()


def test_find_config_in_parent_dir(no_config_env):
    config = no_config_env / "ledgerbil.toml"
    config.write_text("")
    subdir = no_config_env / "a" / "b"
    subdir.mkdir(parents=True)
    assert settings_getter.find_config(subdir) == config.resolve()


def test_find_config_xdg(no_config_env):
    config = no_config_env / "xdg" / "ledgerbil" / "config.toml"
    config.parent.mkdir(parents=True)
    config.write_text("")
    assert settings_getter.find_config() == config


def test_find_config_skips_what_it_cannot_stat(no_config_env):
    test_find_config_xdg(no_config_env)
    config_dir = no_config_env / "xdg" / "ledgerbil"
    config_dir.chmod(0o600)
    try:
        assert settings_getter.find_config() is None
    finally:
        config_dir.chmod(0o700)


def test_find_config_cwd_beats_xdg(no_config_env):
    test_find_config_xdg(no_config_env)
    config = no_config_env / "ledgerbil.toml"
    config.write_text("")
    assert settings_getter.find_config() == config.resolve()


def write_config(directory, text):
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / "ledgerbil.toml"
    config.write_text(dedent(text))
    return config


def test_load_config_paths_relative_to_config_dir(tmp_path):
    config = write_config(
        tmp_path / "data",
        """\
        ledger_files = ["a.ldg"]
        prices_file = "prices.db"
        portfolio_file = "sub/portfolio.json"
        ledger_args = ["--strict"]
        Investment_Default_Accounts = "ira"
        """,
    )
    data_dir = str((tmp_path / "data").resolve())
    loaded = settings_getter.load_config(config)

    assert loaded.LEDGER_DIR == data_dir
    assert loaded.LEDGER_FILES == ["a.ldg"]
    assert loaded.PRICES_FILE == os.path.join(data_dir, "prices.db")
    assert loaded.PORTFOLIO_FILE == os.path.join(data_dir, "sub", "portfolio.json")
    assert not hasattr(loaded, "RECONCILER_CACHE_FILE")
    assert not hasattr(loaded, "LEDGER_ARGS")
    assert loaded.LEDGER_COMMAND == (
        "ledger",
        "--strict",
        "--price-db",
        os.path.join(data_dir, "prices.db"),
    )
    assert loaded.INVESTMENT_DEFAULT_ACCOUNTS == "ira"
    assert loaded.CONFIG_FILE == str(config.resolve())


def test_load_config_ledger_dir_relative_and_absolute(tmp_path):
    config = write_config(tmp_path / "conf", 'ledger_dir = "../data"\n')
    loaded = settings_getter.load_config(config)
    assert loaded.LEDGER_DIR == str((tmp_path / "data").resolve())
    assert loaded.LEDGER_COMMAND == ("ledger",)

    config = write_config(
        tmp_path / "conf",
        f'ledger_dir = "{tmp_path / "abs"}"\nreconciler_cache_file = "/x/cache"\n',
    )
    loaded = settings_getter.load_config(config)
    assert loaded.LEDGER_DIR == str(tmp_path / "abs")
    assert loaded.RECONCILER_CACHE_FILE == "/x/cache"


def test_load_config_follows_symlink(tmp_path):
    real = write_config(tmp_path / "data", 'prices_file = "p.db"\n')
    link_dir = tmp_path / "xdg"
    link_dir.mkdir()
    (link_dir / "config.toml").symlink_to(real)
    loaded = settings_getter.load_config(link_dir / "config.toml")
    assert loaded.LEDGER_DIR == str((tmp_path / "data").resolve())


def test_sample_config_loads():
    sample = Path(__file__).parents[1] / "sample" / "ledgerbil.toml"
    loaded = settings_getter.load_config(sample)
    for ledger_file in loaded.LEDGER_FILES:
        assert os.path.isfile(os.path.join(loaded.LEDGER_DIR, ledger_file))
    assert os.path.isfile(loaded.PRICES_FILE)
    assert os.path.isfile(loaded.PORTFOLIO_FILE)


def test_get_settings_loads_lazily_once(no_config_env, monkeypatch):
    write_config(no_config_env, 'date_format = "%Y-%m-%d"\n')
    monkeypatch.setattr(settings_getter, "settings", settings_getter._NOT_LOADED)
    assert settings_getter.get_setting("DATE_FORMAT") == "%Y-%m-%d"
    (no_config_env / "ledgerbil.toml").unlink()
    assert settings_getter.get_setting("DATE_FORMAT") == "%Y-%m-%d"


def test_get_settings_no_config_uses_defaults(no_config_env, monkeypatch):
    monkeypatch.setattr(settings_getter, "settings", settings_getter._NOT_LOADED)
    assert settings_getter.get_settings() is None
    assert settings_getter.get_setting("DATE_FORMAT") == "%Y/%m/%d"


def test_require_setting_missing_from_config(tmp_path):
    config = write_config(tmp_path, 'date_format = "%Y-%m-%d"\n')
    settings_getter.settings = settings_getter.load_config(config)
    assert settings_getter.require_setting("DATE_FORMAT") == "%Y-%m-%d"
    with pytest.raises(SystemExit) as excinfo:
        settings_getter.require_setting("LEDGER_FILES")
    assert str(excinfo.value) == (
        f"ledgerbil: LEDGER_FILES is not set in {config.resolve()} "
        f"(see sample/ledgerbil.toml)"
    )


def test_require_setting_without_config(no_config_env, monkeypatch):
    monkeypatch.setattr(settings_getter, "settings", settings_getter._NOT_LOADED)
    with pytest.raises(SystemExit) as excinfo:
        settings_getter.require_setting("LEDGER_FILES")
    message = str(excinfo.value)
    assert message.startswith(
        "ledgerbil: LEDGER_FILES is not configured: no ledgerbil.toml found."
    )
    assert f"ledgerbil.toml in {no_config_env} or a parent directory" in message
    assert str(no_config_env / "xdg" / "ledgerbil" / "config.toml") in message
    assert str(settings_getter.MIGRATING_DOC) in message


@pytest.mark.parametrize("broken_symlink", [False, True], ids=["file", "symlink"])
def test_get_settings_refuses_legacy_settings_py(
    no_config_env, monkeypatch, broken_symlink
):
    legacy = no_config_env / "pkg" / "settings.py"
    legacy.parent.mkdir()
    if broken_symlink:
        legacy.symlink_to(no_config_env / "removed" / "settings.py")
    else:
        legacy.write_text("class Settings:\n    pass\n")
    monkeypatch.setattr(settings_getter, "settings", settings_getter._NOT_LOADED)
    with pytest.raises(SystemExit, match="no longer reads settings.py") as excinfo:
        settings_getter.get_setting("DATE_FORMAT")
    assert str(legacy) in str(excinfo.value)
    assert str(settings_getter.MIGRATING_DOC) in str(excinfo.value)


def test_migrating_doc_exists():
    assert settings_getter.MIGRATING_DOC.is_file()


def test_get_settings_toml_beats_legacy_settings_py(no_config_env, monkeypatch):
    legacy = no_config_env / "pkg" / "settings.py"
    legacy.parent.mkdir()
    legacy.write_text("class Settings:\n    pass\n")
    write_config(no_config_env, 'date_format = "%Y-%m-%d"\n')
    monkeypatch.setattr(settings_getter, "settings", settings_getter._NOT_LOADED)
    assert settings_getter.get_setting("DATE_FORMAT") == "%Y-%m-%d"


def test_sample_config_has_file_defaults():
    sample = Path(__file__).parents[1] / "sample" / "ledgerbil.toml"
    loaded = settings_getter.load_config(sample)
    assert os.path.isfile(loaded.JOURNAL_FILE)
    assert os.path.isfile(loaded.SCHEDULE_FILE)


def test_legacy_settings_file_is_at_the_repo_root():
    repo = Path(__file__).resolve().parents[1]
    assert settings_getter.LEGACY_SETTINGS_FILE == repo / "ledgerbil" / "settings.py"
    assert settings_getter.MIGRATING_DOC == repo / "MIGRATING.md"


def test_use_config(tmp_path):
    config = tmp_path / "ledgerbil.toml"
    config.write_text('date_format = "%Y-%m-%d"\n')
    settings_getter.use_config(config)
    assert settings_getter.get_setting("DATE_FORMAT") == "%Y-%m-%d"


def test_use_config_not_found(tmp_path):
    missing = tmp_path / "nope.toml"
    with pytest.raises(SystemExit, match=f"config file not found: {missing}"):
        settings_getter.use_config(missing)


def test_load_config_unreadable(tmp_path):
    config = tmp_path / "ledgerbil.toml"
    config.write_text("")
    config.chmod(0o000)
    with pytest.raises(SystemExit, match="can't read config file: .*Permission denied"):
        settings_getter.load_config(config)


def test_get_settings_env_var_not_found(no_config_env, monkeypatch):
    missing = no_config_env / "nope.toml"
    monkeypatch.setenv(settings_getter.CONFIG_ENV_VAR, str(missing))
    settings_getter.settings = settings_getter._NOT_LOADED
    with pytest.raises(SystemExit, match=f"config file not found: {missing}"):
        settings_getter.get_settings()
