"""Tests for exclude-before-include filter priority in evaluate_file."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from mkdocs_file_filter_plugin.judger import Judger


def _make_judger(
    include_glob=None,
    include_regex=None,
    include_tag=None,
    exclude_glob=None,
    exclude_regex=None,
    exclude_tag=None,
    metadata_property="tags",
):
    """Create a Judger with mocked configs."""
    plugin_config = MagicMock()
    plugin_config.only_doc_pages = False
    plugin_config.include_glob = include_glob or []
    plugin_config.include_regex = include_regex or []
    plugin_config.include_tag = include_tag or []
    plugin_config.exclude_glob = exclude_glob or []
    plugin_config.exclude_regex = exclude_regex or []
    plugin_config.exclude_tag = exclude_tag or []
    plugin_config.metadata_property = metadata_property
    plugin_config.mkdocsignore = False

    mkdocs_config = MagicMock()

    with patch.object(Judger, "__init__", lambda self, *a, **kw: None):
        judger = Judger.__new__(Judger)
        judger.plugin_config = plugin_config
        judger.mkdocs_config = mkdocs_config

    return judger


def _make_file(src_path, is_doc_page=True):
    """Create a mock MkDocsFile."""
    f = MagicMock()
    f.src_path = src_path
    f.abs_src_path = src_path
    f.is_documentation_page.return_value = is_doc_page
    return f


class TestExcludeTagOverridesIncludeGlob:
    """A .md file matching include_glob but also carrying an exclude_tag must be excluded."""

    def test_draft_md_excluded_by_tag(self):
        judger = _make_judger(
            include_glob=["*.md"],
            exclude_tag=["draft"],
        )
        file = _make_file("notes.md")

        with patch.object(
            Judger, "_Judger__get_metadata", return_value=["draft"]
        ):
            result, reason = judger.evaluate_file(file)

        assert result is False
        assert "tag" in reason.lower() or "draft" in reason


class TestIncludeGlobStillWorks:
    """A normal .md file with no exclude match should still be included by include_glob."""

    def test_normal_md_included(self):
        judger = _make_judger(
            include_glob=["*.md"],
            exclude_tag=["draft"],
        )
        file = _make_file("readme.md")

        with patch.object(
            Judger, "_Judger__get_metadata", return_value=[]
        ):
            result, reason = judger.evaluate_file(file)

        assert result is True
        assert "glob" in reason.lower()


class TestExcludeGlobOverridesIncludeGlob:
    """exclude_glob should beat include_glob when both match."""

    def test_exclude_glob_wins(self):
        judger = _make_judger(
            include_glob=["*.md"],
            exclude_glob=["secret_*.md"],
        )
        file = _make_file("secret_plan.md")

        result, reason = judger.evaluate_file(file)

        assert result is False
        assert "glob" in reason.lower()


class TestExcludeRegexOverridesIncludeRegex:
    """exclude_regex should beat include_regex when both match."""

    def test_exclude_regex_wins(self):
        judger = _make_judger(
            include_regex=[r".*\.md$"],
            exclude_regex=[r"^draft_.*"],
        )
        file = _make_file("draft_notes.md")

        result, reason = judger.evaluate_file(file)

        assert result is False
        assert "regex" in reason.lower()


class TestNoRuleDefaultPass:
    """A file matching no include/exclude rule should pass with 'no rule'."""

    def test_default_pass(self):
        judger = _make_judger()
        file = _make_file("random.txt", is_doc_page=False)

        result, reason = judger.evaluate_file(file)

        assert result is True
        assert reason == "no rule"
