from midweek_lights.config import load_settings


def test_dry_run_is_default(monkeypatch):
    monkeypatch.delenv("DRY_RUN", raising=False)
    assert load_settings(env_file=None).dry_run is True


def test_dry_run_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("DRY_RUN", "false")
    assert load_settings(env_file=None).dry_run is False


def test_repr_masks_secrets(monkeypatch):
    monkeypatch.setenv("FOOTBALL_DATA_API_KEY", "super-secret-value")
    text = repr(load_settings(env_file=None))
    assert "super-secret-value" not in text
    assert "football_data_api_key='***'" in text


def test_cli_help_runs():
    from midweek_lights.cli import main

    assert main([]) == 0
