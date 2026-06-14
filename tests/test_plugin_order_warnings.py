"""Tests for plugin ordering warnings in FileFilter.on_config."""

import logging
from collections import OrderedDict
from unittest.mock import MagicMock

import pytest

from mkdocs_file_filter_plugin.plugin import FileFilter

_LOGGER_NAME = "mkdocs.plugins.mkdocs_file_filter_plugin.logger"


class _PluginWithOnNav:
    """Stub plugin that defines an on_nav handler."""

    def on_nav(self, nav, config, files):  # noqa: ANN001, ARG002
        """Stub on_nav."""
        return nav


class _PluginWithOnFiles:
    """Stub plugin that defines an on_files handler."""

    def on_files(self, files, config):  # noqa: ANN001, ARG002
        """Stub on_files."""
        return files


class _PlainPlugin:
    """Stub plugin with no relevant handlers."""


def _make_file_filter() -> FileFilter:
    """Create a FileFilter instance with minimal config for on_config to run."""
    ff = FileFilter()
    mock_cfg = MagicMock()
    mock_cfg.config = None  # skip external config loading
    mock_cfg.enabled = False  # return early after plugin-order check
    ff.config = mock_cfg  # type: ignore[assignment]
    ff.is_serve = False
    return ff


def _make_mkdocs_config(plugins: OrderedDict) -> MagicMock:  # noqa: N803
    """Create a mock MkDocsConfig with the given plugins mapping."""
    config = MagicMock()
    config.plugins = plugins
    config.watch = []
    return config


class TestPluginOrderWarnings:
    """Verify that only plugins AFTER file-filter trigger warnings."""

    def test_warning_only_for_plugin_after_file_filter_on_nav(self, caplog: pytest.LogCaptureFixture) -> None:
        """A plugin with on_nav placed after file-filter should trigger a warning;
        a plugin placed before should not."""
        ff = _make_file_filter()

        plugins = OrderedDict(
            [
                ("before-nav-plugin", _PluginWithOnNav()),
                ("file-filter", ff),
                ("after-nav-plugin", _PluginWithOnNav()),
            ],
        )
        mkdocs_config = _make_mkdocs_config(plugins)

        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            ff.on_config(mkdocs_config)

        warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
        all_text = " ".join(warning_messages)

        assert "after-nav-plugin" in all_text, (
            "Expected warning for 'after-nav-plugin' (placed after file-filter)"
        )
        assert "before-nav-plugin" not in all_text, (
            "No warning expected for 'before-nav-plugin' (placed before file-filter)"
        )

    def test_warning_only_for_plugin_after_file_filter_on_files(self, caplog: pytest.LogCaptureFixture) -> None:
        """A plugin with on_files placed after file-filter should trigger a warning;
        a plugin placed before should not."""
        ff = _make_file_filter()

        plugins = OrderedDict(
            [
                ("before-files-plugin", _PluginWithOnFiles()),
                ("file-filter", ff),
                ("after-files-plugin", _PluginWithOnFiles()),
            ],
        )
        mkdocs_config = _make_mkdocs_config(plugins)

        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            ff.on_config(mkdocs_config)

        warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
        all_text = " ".join(warning_messages)

        assert "after-files-plugin" in all_text, (
            "Expected warning for 'after-files-plugin' (placed after file-filter)"
        )
        assert "before-files-plugin" not in all_text, (
            "No warning expected for 'before-files-plugin' (placed before file-filter)"
        )

    def test_no_warning_when_plugin_has_no_handlers(self, caplog: pytest.LogCaptureFixture) -> None:
        """A plain plugin after file-filter should not trigger any warning."""
        ff = _make_file_filter()

        plugins = OrderedDict(
            [
                ("file-filter", ff),
                ("plain-plugin", _PlainPlugin()),
            ],
        )
        mkdocs_config = _make_mkdocs_config(plugins)

        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            ff.on_config(mkdocs_config)

        warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warning_messages) == 0, "No warning expected for a plain plugin without on_nav/on_files"

    def test_no_warning_when_file_filter_not_present(self, caplog: pytest.LogCaptureFixture) -> None:
        """If file-filter is not in the plugin list, no warning should be emitted."""
        ff = _make_file_filter()

        plugins = OrderedDict(
            [
                ("some-plugin", _PluginWithOnNav()),
            ],
        )
        mkdocs_config = _make_mkdocs_config(plugins)

        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            ff.on_config(mkdocs_config)

        warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warning_messages) == 0, "No warning expected when file-filter is not in the plugins list"

    def test_warning_level_is_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        """The log level of the order warning must be WARNING, not INFO."""
        ff = _make_file_filter()

        plugins = OrderedDict(
            [
                ("file-filter", ff),
                ("after-nav-plugin", _PluginWithOnNav()),
            ],
        )
        mkdocs_config = _make_mkdocs_config(plugins)

        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            ff.on_config(mkdocs_config)

        warning_records = [r for r in caplog.records if "after-nav-plugin" in r.message]
        assert len(warning_records) > 0, "Expected at least one log record mentioning 'after-nav-plugin'"
        for record in warning_records:
            assert record.levelno == logging.WARNING, (
                f"Expected WARNING level, got {record.levelname}"
            )

    def test_multiple_plugins_after_file_filter(self, caplog: pytest.LogCaptureFixture) -> None:
        """Multiple plugins with on_nav/on_files after file-filter should each trigger warnings."""
        ff = _make_file_filter()

        plugins = OrderedDict(
            [
                ("before-plugin", _PluginWithOnNav()),
                ("file-filter", ff),
                ("after-nav-plugin", _PluginWithOnNav()),
                ("after-files-plugin", _PluginWithOnFiles()),
            ],
        )
        mkdocs_config = _make_mkdocs_config(plugins)

        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            ff.on_config(mkdocs_config)

        warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
        all_text = " ".join(warning_messages)

        assert "after-nav-plugin" in all_text
        assert "after-files-plugin" in all_text
        assert "before-plugin" not in all_text
