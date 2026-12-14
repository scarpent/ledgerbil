import os
import shutil
from pathlib import Path
from textwrap import dedent

import pytest

from ledgerbil import settings_getter

SAMPLE_CONFIG = Path(__file__).parent / "sample" / "ledgerbil.toml"

# Settings read at import/collection time, before the fixture below runs,
# would otherwise fall through to a real config (e.g. ~/.config/ledgerbil).
os.environ[settings_getter.CONFIG_ENV_VAR] = str(SAMPLE_CONFIG)


@pytest.fixture(autouse=True)
def sample_settings(monkeypatch, tmp_path):
    """Run every test against the sample config, never a real one.

    Tests may still assign settings_getter.settings; monkeypatch
    restores it afterwards.
    """
    monkeypatch.delenv(settings_getter.CONFIG_ENV_VAR, raising=False)
    test_settings = settings_getter.load_config(SAMPLE_CONFIG)
    test_settings.RECONCILER_CACHE_FILE = str(tmp_path / "reconciler_cache")
    monkeypatch.setattr(settings_getter, "settings", test_settings)
    return test_settings


# Marker name -> the command its tests run.
REQUIRED_COMMANDS = {"ledger": "ledger", "git": "git"}


def pytest_runtest_setup(item):
    for marker, command in REQUIRED_COMMANDS.items():
        if item.get_closest_marker(marker) and not shutil.which(command):
            pytest.skip(f"{command} not found")


@pytest.fixture
def ledger_file(tmp_path):
    """Write (dedented) text to a file under tmp_path; returns its path as a str."""

    def write(text, name="journal.ledger"):
        path = tmp_path / name
        path.write_text(dedent(text), encoding="utf-8")
        return str(path)

    return write


@pytest.fixture
def parse_cli():
    """Parse argv with ledgerbil's real parser, without running the command.

    Returns (args, extras); extras are what passthrough commands send on
    to ledger.
    """
    from ledgerbil.__main__ import get_parser

    def parse(*argv):
        args, extras = get_parser().parse_known_args(argv)
        return args, tuple(extras)

    return parse
