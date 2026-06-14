"""Verify that !ENV YAML constructor does not leak to the global SafeLoader."""

import pathlib

import pytest
import yaml
from yaml.constructor import ConstructorError

from mkdocs_file_filter_plugin.external_config import ExternalConfig


class TestExternalConfigEnvIsolation:
    """Ensure !ENV support is scoped to ExternalConfig.load only."""

    def test_load_parses_env_tag(self) -> None:
        """ExternalConfig.load must successfully parse a config file containing !ENV."""
        config_file_path = pathlib.Path("tests/fixtures/test_external_config_env.yml")
        outcome = ExternalConfig().load(config_file_path)
        assert "enabled" in outcome

    def test_env_tag_does_not_leak_to_global_safe_loader(self) -> None:
        """After ExternalConfig.load, plain yaml.safe_load must NOT recognise !ENV."""
        config_file_path = pathlib.Path("tests/fixtures/test_external_config_env.yml")
        ExternalConfig().load(config_file_path)

        env_yaml = "value: !ENV [SOME_VAR, default]"
        with pytest.raises(ConstructorError):
            yaml.safe_load(env_yaml)
