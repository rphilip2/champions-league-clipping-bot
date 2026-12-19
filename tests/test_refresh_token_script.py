import importlib.util
from pathlib import Path

import pytest

from midweek_lights.config import Settings
from midweek_lights.publish.google_auth import credentials


def _load_script():
    path = Path(__file__).parent.parent / "scripts" / "get_refresh_token.py"
    spec = importlib.util.spec_from_file_location("get_refresh_token", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upsert_env_replaces_existing_key(tmp_path):
    env = tmp_path / ".env"
    env.write_text("A=1\nGOOGLE_REFRESH_TOKEN=old\n")
    _load_script().upsert_env(env, "GOOGLE_REFRESH_TOKEN", "new")
    assert env.read_text() == "A=1\nGOOGLE_REFRESH_TOKEN=new\n"


def test_credentials_name_missing_settings_without_values():
    with pytest.raises(RuntimeError) as exc:
        credentials(Settings(google_client_id="id-value"))
    assert "GOOGLE_REFRESH_TOKEN" in str(exc.value)
    assert "id-value" not in str(exc.value)
