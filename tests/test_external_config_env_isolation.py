"""Tests for !ENV YAML constructor isolation in ExternalConfig.load."""

import pathlib

import pytest
import yaml

from mkdocs_file_filter_plugin.external_config import ExternalConfig


class TestEnvConstructorIsolation:
    """Verify !ENV is scoped to ExternalConfig.load and does not leak globally."""

    def test_load_parses_env_tag(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """ExternalConfig.load resolves !ENV tags correctly."""
        monkeypatch.setenv("CI", "true")
        config_file_path = pathlib.Path("tests/fixtures/test_external_config_env.yml")
        result = ExternalConfig().load(config_file_path)
        assert result == {"enabled": True}

    def test_safe_load_rejects_env_tag_after_load(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """After ExternalConfig.load, plain yaml.safe_load must not recognise !ENV."""
        monkeypatch.setenv("CI", "true")
        config_file_path = pathlib.Path("tests/fixtures/test_external_config_env.yml")
        ExternalConfig().load(config_file_path)

        with pytest.raises(yaml.constructor.ConstructorError):
            yaml.safe_load("value: !ENV [CI, fallback]")
