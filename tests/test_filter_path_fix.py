"""Tests for __path_fix side-effect isolation in evaluate_file."""

from __future__ import annotations

from unittest.mock import MagicMock

from mkdocs.config.defaults import MkDocsConfig

from mkdocs_file_filter_plugin.judger import Judger
from mkdocs_file_filter_plugin.plugin_config import PluginConfig


def _make_plugin_config(**overrides: object) -> PluginConfig:
    cfg = PluginConfig()
    cfg.load_dict(overrides)
    return cfg


def _make_mkdocs_config() -> MkDocsConfig:
    cfg = MkDocsConfig()
    cfg.load_dict({"site_name": "test"})
    return cfg


def _fake_file(src_path: str, abs_src_path: str | None = None) -> MagicMock:
    """Return a lightweight stand-in for mkdocs.structure.files.File."""
    f = MagicMock()
    f.src_path = src_path
    f.abs_src_path = abs_src_path
    f.is_documentation_page.return_value = src_path.endswith(".md")
    return f


class TestPathFixNoSideEffects:
    """evaluate_file must not mutate the original File object."""

    def test_src_path_not_mutated_after_include_glob_match(self) -> None:
        original_src = "docs\\page.md"
        original_abs = "C:\\project\\docs\\page.md"
        fake = _fake_file(original_src, original_abs)

        plugin_cfg = _make_plugin_config(include_glob=["docs/page.md"])
        judger = Judger(plugin_cfg, _make_mkdocs_config())

        included, reason = judger.evaluate_file(fake)

        assert included is True
        assert reason == "glob: docs/page.md"
        # Original object must be untouched
        assert fake.src_path == original_src
        assert fake.abs_src_path == original_abs

    def test_src_path_not_mutated_after_exclude_glob_match(self) -> None:
        original_src = "docs\\secret\\notes.md"
        original_abs = "C:\\project\\docs\\secret\\notes.md"
        fake = _fake_file(original_src, original_abs)

        plugin_cfg = _make_plugin_config(exclude_glob=["docs/secret/*.md"])
        judger = Judger(plugin_cfg, _make_mkdocs_config())

        included, reason = judger.evaluate_file(fake)

        assert included is False
        assert reason == "glob: docs/secret/*.md"
        assert fake.src_path == original_src
        assert fake.abs_src_path == original_abs

    def test_src_path_not_mutated_when_no_rule_matches(self) -> None:
        original_src = "assets\\image.png"
        original_abs = "C:\\project\\assets\\image.png"
        fake = _fake_file(original_src, original_abs)
        fake.is_documentation_page.return_value = False

        plugin_cfg = _make_plugin_config()
        judger = Judger(plugin_cfg, _make_mkdocs_config())

        included, reason = judger.evaluate_file(fake)

        assert included is True
        assert reason == "no rule"
        assert fake.src_path == original_src
        assert fake.abs_src_path == original_abs

    def test_include_regex_uses_normalised_path(self) -> None:
        original_src = "docs\\api\\v2.md"
        fake = _fake_file(original_src, "C:\\project\\docs\\api\\v2.md")

        plugin_cfg = _make_plugin_config(include_regex=[r"docs/api/.*\.md"])
        judger = Judger(plugin_cfg, _make_mkdocs_config())

        included, reason = judger.evaluate_file(fake)

        assert included is True
        assert reason == "regex: docs/api/.*\\.md"
        assert fake.src_path == original_src

    def test_exclude_regex_uses_normalised_path(self) -> None:
        original_src = "docs\\draft\\wip.md"
        fake = _fake_file(original_src, "C:\\project\\docs\\draft\\wip.md")

        plugin_cfg = _make_plugin_config(exclude_regex=[r"docs/draft/.*"])
        judger = Judger(plugin_cfg, _make_mkdocs_config())

        included, reason = judger.evaluate_file(fake)

        assert included is False
        assert reason == "regex: docs/draft/.*"
        assert fake.src_path == original_src

    def test_only_doc_pages_skips_non_doc_without_mutation(self) -> None:
        original_src = "assets\\style.css"
        fake = _fake_file(original_src, "C:\\project\\assets\\style.css")
        fake.is_documentation_page.return_value = False

        plugin_cfg = _make_plugin_config(only_doc_pages=True)
        judger = Judger(plugin_cfg, _make_mkdocs_config())

        included, reason = judger.evaluate_file(fake)

        assert included is True
        assert reason == "skipped - not doc page"
        assert fake.src_path == original_src
