"""Tests for loading runtime configuration from backend/.env."""
import os

from app.config import ENV_FILE, load_environment


def test_default_env_file_is_backend_local():
    assert ENV_FILE.name == ".env"
    assert ENV_FILE.parent.name == "backend"


def test_load_environment_reads_file_without_overriding_exported_values(
    monkeypatch,
    tmp_path,
):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "UNISUB_TEST_FROM_FILE=from-file\n"
        "UNISUB_TEST_EXPORTED=from-file\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("UNISUB_TEST_FROM_FILE", raising=False)
    monkeypatch.setenv("UNISUB_TEST_EXPORTED", "exported")

    assert load_environment(env_file)
    assert os.environ["UNISUB_TEST_FROM_FILE"] == "from-file"
    assert os.environ["UNISUB_TEST_EXPORTED"] == "exported"
