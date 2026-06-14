"""Tests for mkdocsignore truthy value handling."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from mkdocs.exceptions import PluginError as MkDocsPluginError

from mkdocs_file_filter_plugin.judger import Judger
from mkdocs_file_filter_plugin.plugin import FileFilter


class _DictConfig(dict):
    """Dict that also supports attribute access, mimicking PluginConfig iteration."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name) from None

    def __setattr__(self, name, value):
        self[name] = value


class TestJudgerMkdocsignoreTruthy:
    """Judger should create mkdocsignore_parser for any truthy mkdocsignore value."""

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    @patch("mkdocs_file_filter_plugin.judger.igittigitt.IgnoreParser")
    def test_judger_creates_parser(self, mock_parser_cls, truthy_value):
        plugin_config = SimpleNamespace(
            mkdocsignore=truthy_value,
            mkdocsignore_file=".mkdocsignore",
            include_glob=[],
            include_regex=[],
            include_tag=[],
            exclude_glob=[],
            exclude_regex=[],
            exclude_tag=[],
            only_doc_pages=False,
            metadata_property="tags",
        )
        mkdocs_config = MagicMock()

        judger = Judger(plugin_config, mkdocs_config)

        assert hasattr(judger, "mkdocsignore_parser")
        mock_parser_cls.assert_called_once()
        mock_parser_cls.return_value.parse_rule_file.assert_called_once()

    @patch("mkdocs_file_filter_plugin.judger.igittigitt.IgnoreParser")
    def test_judger_skips_parser_when_falsy(self, mock_parser_cls):
        plugin_config = SimpleNamespace(
            mkdocsignore=False,
            mkdocsignore_file=".mkdocsignore",
            include_glob=[],
            include_regex=[],
            include_tag=[],
            exclude_glob=[],
            exclude_regex=[],
            exclude_tag=[],
            only_doc_pages=False,
            metadata_property="tags",
        )
        mkdocs_config = MagicMock()

        judger = Judger(plugin_config, mkdocs_config)

        assert not hasattr(judger, "mkdocsignore_parser")
        mock_parser_cls.assert_not_called()


class TestPluginOnConfigMkdocsignoreTruthy:
    """plugin.on_config should validate mkdocsignore_file for any truthy mkdocsignore."""

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    def test_on_config_raises_for_missing_file(self, truthy_value):
        plugin = FileFilter.__new__(FileFilter)
        plugin.is_serve = False
        plugin.config = _DictConfig(
            config=None,
            enabled=True,
            enabled_on_serve=True,
            mkdocsignore=truthy_value,
            mkdocsignore_file="nonexistent_file_that_does_not_exist",
            include_glob=[],
            include_regex=[],
            include_tag=[],
            exclude_glob=[],
            exclude_regex=[],
            exclude_tag=[],
            only_doc_pages=False,
            filter_nav=True,
            metadata_property="tags",
        )

        config = MagicMock()
        config.plugins = {}
        config.watch = []

        with pytest.raises(MkDocsPluginError):
            plugin.on_config(config)

    @pytest.mark.parametrize("truthy_value", [True, 1, "yes"])
    def test_on_config_appends_watch_for_existing_file(self, truthy_value, tmp_path):
        ignore_file = tmp_path / ".mkdocsignore"
        ignore_file.write_text("*.draft.md\n")

        plugin = FileFilter.__new__(FileFilter)
        plugin.is_serve = False
        plugin.config = _DictConfig(
            config=None,
            enabled=True,
            enabled_on_serve=True,
            mkdocsignore=truthy_value,
            mkdocsignore_file=str(ignore_file),
            include_glob=[],
            include_regex=[],
            include_tag=[],
            exclude_glob=[],
            exclude_regex=[],
            exclude_tag=[],
            only_doc_pages=False,
            filter_nav=True,
            metadata_property="tags",
        )

        config = MagicMock()
        config.plugins = {}
        config.watch = []

        result = plugin.on_config(config)

        assert str(ignore_file) in config.watch
