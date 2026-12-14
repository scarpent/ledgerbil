import os
from pathlib import Path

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
