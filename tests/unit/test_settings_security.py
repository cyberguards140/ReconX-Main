import os
import stat
from pathlib import Path

import pytest

import reconx.config.settings as settings_module


def _prepare_isolated_settings(tmp_path, monkeypatch):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    (config_dir / "development.yaml").write_text(
        "app:\n  name: Test ReconX\n  env: development\n  debug: true\n"
        "database:\n  url: sqlite+aiosqlite:///test.db\n"
        "logging:\n  level: DEBUG\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings_module, "BASE_DIR", tmp_path)
    for key in (
        "JWT_SECRET",
        "HORIZON_JWT_SECRET",
        "DATABASE_URL",
        "APP_ENV",
        "LOG_LEVEL",
        "DEBUG",
        "RECONX_CORS_ORIGINS",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("RECONX_ENV", "development")
    return tmp_path / "data" / ".jwt_secret"


def test_yaml_settings_and_persisted_jwt_secret_are_loaded_securely(tmp_path, monkeypatch):
    secret_file = _prepare_isolated_settings(tmp_path, monkeypatch)
    secret_file.parent.mkdir(parents=True)
    secret = "a" * 64
    secret_file.write_text(secret, encoding="utf-8")
    secret_file.chmod(0o000)

    loaded = settings_module.load_settings()

    assert loaded.app_name == "Test ReconX"
    assert loaded.debug is True
    assert loaded.log_level == "DEBUG"
    assert loaded.database_url.endswith("/test.db")
    assert loaded.jwt_secret == secret
    assert loaded.security.jwt_secret == secret
    assert stat.S_IMODE(secret_file.stat().st_mode) == 0o600


@pytest.mark.parametrize("env_name", ["JWT_SECRET", "HORIZON_JWT_SECRET"])
def test_environment_jwt_secret_overrides_persisted_secret(tmp_path, monkeypatch, env_name):
    secret_file = _prepare_isolated_settings(tmp_path, monkeypatch)
    secret_file.parent.mkdir(parents=True)
    secret_file.write_text("b" * 64, encoding="utf-8")
    override = "E2E_OVERRIDE_" + ("x" * 48)
    monkeypatch.setenv(env_name, override)

    loaded = settings_module.load_settings()

    assert loaded.jwt_secret == override


def test_unreadable_jwt_secret_fails_closed(tmp_path, monkeypatch):
    secret_file = _prepare_isolated_settings(tmp_path, monkeypatch)
    secret_file.parent.mkdir(parents=True)
    secret_file.write_text("c" * 64, encoding="utf-8")
    original_read_text = Path.read_text

    def deny_secret_read(path, *args, **kwargs):
        if path == secret_file:
            raise PermissionError("simulated unreadable JWT secret")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", deny_secret_read)

    with pytest.raises(RuntimeError, match="JWT secret file"):
        settings_module.load_settings()


def test_production_app_env_does_not_fall_back_to_development_secret(tmp_path, monkeypatch):
    secret_file = _prepare_isolated_settings(tmp_path, monkeypatch)
    secret_file.parent.mkdir(parents=True)
    secret_file.write_text("d" * 64, encoding="utf-8")
    monkeypatch.setenv("APP_ENV", "production")

    loaded = settings_module.load_settings()

    assert loaded.app_env == "production"
    assert loaded.jwt_secret == ""
