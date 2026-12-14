"""The ways to start ledgerbil."""

import subprocess
import sys
from pathlib import Path

import pytest

from ledgerbil import settings_getter

REPO = Path(__file__).resolve().parents[1]
SAMPLE_CONFIG = str(REPO / "sample" / "ledgerbil.toml")


@pytest.mark.parametrize(
    "command",
    [
        [str(Path(sys.executable).parent / "ledgerbil")],
        [sys.executable, "-m", "ledgerbil"],
    ],
    ids=["entry point", "python -m"],
)
def test_ways_to_run(command, monkeypatch):
    monkeypatch.setenv(settings_getter.CONFIG_ENV_VAR, SAMPLE_CONFIG)
    result = subprocess.run(
        [*command, "--help"], capture_output=True, text=True, check=True
    )
    assert result.stdout.startswith("usage: ")
