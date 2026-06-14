"""Tests for plugin order warning logic in FileFilter.on_config."""

import logging
from collections import OrderedDict
from unittest.mock import MagicMock

from mkdocs_file_filter_plugin.plugin import FileFilter


class _FakePluginWithOnNav:
    def on_nav(self):
        pass


class _FakePluginPlain:
    pass


class TestPluginOrderWarnings:
    """Warnings should only fire for plugins listed *after* file-filter."""

    def _make_plugin_and_config(self, plugins_order):
        """Return a (FileFilter, MkDocsConfig-mock) pair.

        ``plugins_order`` is a list of (name, plugin_instance) tuples that
        will become ``config.plugins``.
        """
        plugin = FileFilter()
        plugin.is_serve = False

        plugin.config = MagicMock()
        plugin.config.config = None
        plugin.config.enabled = True
        plugin.config.enabled_on_serve = True
        plugin.config.mkdocsignore = False
        plugin.config.__iter__ = MagicMock(return_value=iter([]))

        config = MagicMock()
        config.plugins = OrderedDict(plugins_order)
        config.watch = []

        return plugin, config

    def test_warns_only_for_plugin_after_file_filter(self, caplog):
        before_plugin = _FakePluginWithOnNav()
        file_filter = FileFilter()
        after_plugin = _FakePluginWithOnNav()

        plugin, config = self._make_plugin_and_config([
            ("before-nav-plugin", before_plugin),
            ("file-filter", file_filter),
            ("after-nav-plugin", after_plugin),
        ])
        # Replace file-filter entry with the actual plugin under test
        config.plugins["file-filter"] = plugin

        with caplog.at_level(logging.WARNING):
            plugin.on_config(config)

        warning_messages = [
            r.message for r in caplog.records if r.levelno == logging.WARNING
        ]

        assert any("after-nav-plugin" in m for m in warning_messages), (
            "Expected a warning for 'after-nav-plugin'"
        )
        assert not any("before-nav-plugin" in m for m in warning_messages), (
            "Should NOT warn about 'before-nav-plugin'"
        )
