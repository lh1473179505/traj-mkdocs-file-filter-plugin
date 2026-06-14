"""Tests for truthy evaluation of the mkdocsignore config option."""

from __future__ import annotations

import pathlib
import types
from unittest.mock import MagicMock

import pytest

from mkdocs_file_filter_plugin.judger import Judger
from mkdocs_file_filter_plugin.plugin import FileFilter

MKDOCSIGNORE_FILE = str(pathlib.Path("tests/fixtures/.mkdocsignore").resolve())


def _make_plugin_config(**overrides: object) -> types.SimpleNamespace:
    """Build a minimal stand-in for PluginConfig with sensible defaults."""
    defaults = {
        "only_doc_pages": False,
        "include_glob": [],
        "include_regex": [],
        "include_tag": [],
        "exclude_glob": [],
        "exclude_regex": [],
        "exclude_tag": [],
        "metadata_property": "tags",
        "mkdocsignore": False,
        "mkdocsignore_file": MKDOCSIGNORE_FILE,
    }
    defaults.update(overrides)
    return types.SimpleNamespace(**defaults)


def _make_mkdocs_config() -> MagicMock:
    return MagicMock()


class TestJudgerTruthyMkdocsignore:
    """Judger.__init__ must create mkdocsignore_parser for any truthy value."""

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    def test_init_creates_parser_for_truthy(self, truthy_value: object) -> None:
        plugin_config = _make_plugin_config(mkdocsignore=truthy_value)
        judger = Judger(plugin_config, _make_mkdocs_config())
        assert hasattr(judger, "mkdocsignore_parser"), (
            f"mkdocsignore_parser not created for mkdocsignore={truthy_value!r}"
        )

    def test_init_skips_parser_for_false(self) -> None:
        plugin_config = _make_plugin_config(mkdocsignore=False)
        judger = Judger(plugin_config, _make_mkdocs_config())
        assert not hasattr(judger, "mkdocsignore_parser")

    def test_init_skips_parser_for_zero(self) -> None:
        plugin_config = _make_plugin_config(mkdocsignore=0)
        judger = Judger(plugin_config, _make_mkdocs_config())
        assert not hasattr(judger, "mkdocsignore_parser")


class TestJudgerEvaluateFileTruthyMkdocsignore:
    """evaluate_file must honour mkdocsignore rules for any truthy value."""

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    def test_evaluate_file_uses_mkdocsignore_for_truthy(
        self, truthy_value: object, tmp_path: pathlib.Path
    ) -> None:
        # Write a .mkdocsignore whose rules match the file we'll test with.
        ignore_file = tmp_path / ".mkdocsignore"
        ignore_file.write_text("draft-*.md\n")

        target = tmp_path / "draft-secret.md"
        target.write_text("# draft")

        plugin_config = _make_plugin_config(
            mkdocsignore=truthy_value,
            mkdocsignore_file=str(ignore_file),
        )
        judger = Judger(plugin_config, _make_mkdocs_config())

        file_stub = types.SimpleNamespace(
            src_path="draft-secret.md",
            abs_src_path=str(target),
            is_documentation_page=lambda: True,
        )
        included, reason = judger.evaluate_file(file_stub)
        assert included is False, (
            f"File should be excluded by mkdocsignore when mkdocsignore={truthy_value!r}"
        )
        assert reason == "mkdocsignore"


class TestPluginOnConfigTruthyMkdocsignore:
    """FileFilter.on_config must validate mkdocsignore_file for any truthy value."""

    def _make_plugin(self, mkdocsignore_value: object) -> FileFilter:
        plugin = FileFilter.__new__(FileFilter)
        plugin.is_serve = False

        # Build a dict-like config that supports iteration and attribute access.
        config_data: dict[str, object] = {
            "enabled": True,
            "enabled_on_serve": True,
            "only_doc_pages": False,
            "exclude_glob": [],
            "exclude_regex": [],
            "exclude_tag": [],
            "include_glob": [],
            "include_regex": [],
            "include_tag": [],
            "filter_nav": True,
            "metadata_property": "tags",
            "mkdocsignore": mkdocsignore_value,
            "mkdocsignore_file": MKDOCSIGNORE_FILE,
            "config": None,
        }

        class _DictConfig(dict):
            """Minimal dict subclass supporting attribute access for plugin config."""

            def __getattr__(self, name: str) -> object:
                try:
                    return self[name]
                except KeyError:
                    raise AttributeError(name) from None

            def __setattr__(self, name: str, value: object) -> None:
                self[name] = value

        plugin.config = _DictConfig(config_data)  # type: ignore[assignment]
        return plugin

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    def test_on_config_validates_existing_file(self, truthy_value: object) -> None:
        plugin = self._make_plugin(truthy_value)
        mkdocs_config = MagicMock()
        mkdocs_config.plugins = {"file-filter": plugin}
        mkdocs_config.watch = []

        result = plugin.on_config(mkdocs_config)

        assert result is mkdocs_config
        assert MKDOCSIGNORE_FILE in mkdocs_config.watch

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    def test_on_config_raises_for_missing_file(self, truthy_value: object, tmp_path: pathlib.Path) -> None:
        from mkdocs.exceptions import PluginError

        plugin = self._make_plugin(truthy_value)
        plugin.config.mkdocsignore_file = str(tmp_path / "nonexistent")  # type: ignore[attr-defined]

        mkdocs_config = MagicMock()
        mkdocs_config.plugins = {"file-filter": plugin}
        mkdocs_config.watch = []

        with pytest.raises(PluginError):
            plugin.on_config(mkdocs_config)
