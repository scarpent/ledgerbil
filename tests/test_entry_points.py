"""The ways to start ledgerbil, including the root main.py shim.

The private fork dropped the shim; this repo keeps it for existing users.
"""

import runpy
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
        [sys.executable, str(REPO / "main.py")],
    ],
    ids=["entry point", "python -m", "main.py shim"],
)
def test_ways_to_run(command, monkeypatch):
    monkeypatch.setenv(settings_getter.CONFIG_ENV_VAR, SAMPLE_CONFIG)
    result = subprocess.run(
        [*command, "--help"], capture_output=True, text=True, check=True
    )
    assert result.stdout.startswith("usage: ")


def test_main_py_shim_finds_src_without_install(monkeypatch, capsys):
    monkeypatch.setenv(settings_getter.CONFIG_ENV_VAR, SAMPLE_CONFIG)
    monkeypatch.setattr(sys, "argv", ["main.py", "--help"])
    src = str(REPO / "src")
    monkeypatch.setattr(sys, "path", [p for p in sys.path if p != src])
    for name in [m for m in sys.modules if m.split(".")[0] == "ledgerbil"]:
        monkeypatch.delitem(sys.modules, name)
    with pytest.raises(SystemExit) as excinfo:
        runpy.run_path(str(REPO / "main.py"), run_name="__main__")
    assert excinfo.value.code == 0
    assert capsys.readouterr().out.startswith("usage: ")
