"""Tests for regex filtering with re.search semantics in Judger."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from mkdocs_file_filter_plugin.judger import Judger


def _make_judger(**overrides) -> Judger:
    """Create a Judger with sensible defaults, overriding plugin_config fields."""
    plugin_config = MagicMock()
    plugin_config.only_doc_pages = False
    plugin_config.include_glob = []
    plugin_config.include_regex = []
    plugin_config.include_tag = []
    plugin_config.exclude_glob = []
    plugin_config.exclude_regex = []
    plugin_config.exclude_tag = []
    plugin_config.mkdocsignore = False
    for key, value in overrides.items():
        setattr(plugin_config, key, value)

    mkdocs_config = MagicMock()
    return Judger(plugin_config, mkdocs_config)


def _make_file(src_path: str) -> MagicMock:
    """Create a mock MkDocsFile with a given src_path."""
    file = MagicMock()
    file.src_path = src_path
    file.abs_src_path = src_path
    file.is_documentation_page.return_value = True
    return file


class TestIncludeRegex:
    """Tests for include_regex using re.search (substring match)."""

    def test_include_regex_matches_subpath(self) -> None:
        """include_regex='guide/.*' should match 'en/guide/intro.md'."""
        judger = _make_judger(include_regex=["guide/.*"])
        file = _make_file("en/guide/intro.md")
        result, reason = judger.evaluate_file(file)
        assert result is True
        assert "regex" in reason

    def test_include_regex_matches_from_start(self) -> None:
        """include_regex still matches when the pattern is at the start of src_path."""
        judger = _make_judger(include_regex=["guide/.*"])
        file = _make_file("guide/intro.md")
        result, reason = judger.evaluate_file(file)
        assert result is True
        assert "regex" in reason

    def test_include_regex_no_match(self) -> None:
        """include_regex='guide/.*' should NOT match 'en/faq/intro.md'."""
        judger = _make_judger(include_regex=["guide/.*"])
        file = _make_file("en/faq/intro.md")
        result, _ = judger.evaluate_file(file)
        # No include matched and no exclude rules → default True
        assert result is True

    def test_include_regex_takes_priority_over_exclude(self) -> None:
        """An include_regex match should return True even if exclude would also match."""
        judger = _make_judger(
            include_regex=["guide/.*"],
            exclude_regex=[".*\\.md"],
        )
        file = _make_file("en/guide/intro.md")
        result, reason = judger.evaluate_file(file)
        assert result is True
        assert "regex" in reason


class TestExcludeRegex:
    """Tests for exclude_regex using re.search (substring match)."""

    def test_exclude_regex_matches_subpath(self) -> None:
        """exclude_regex='draft/.*' should match 'docs/draft/page.md' and return False."""
        judger = _make_judger(exclude_regex=["draft/.*"])
        file = _make_file("docs/draft/page.md")
        result, reason = judger.evaluate_file(file)
        assert result is False
        assert "regex" in reason

    def test_exclude_regex_matches_from_start(self) -> None:
        """exclude_regex still matches when the pattern is at the start."""
        judger = _make_judger(exclude_regex=["draft/.*"])
        file = _make_file("draft/page.md")
        result, reason = judger.evaluate_file(file)
        assert result is False
        assert "regex" in reason

    def test_exclude_regex_no_match(self) -> None:
        """exclude_regex='draft/.*' should NOT match 'docs/published/page.md'."""
        judger = _make_judger(exclude_regex=["draft/.*"])
        file = _make_file("docs/published/page.md")
        result, reason = judger.evaluate_file(file)
        assert result is True
        assert reason == "no rule"

    @pytest.mark.parametrize(
        ("regex", "src_path", "expected"),
        [
            ("secret", "a/secret/file.md", False),
            ("^docs/", "docs/index.md", False),
            ("index\\.md$", "en/guide/index.md", False),
        ],
    )
    def test_exclude_regex_various_patterns(self, regex: str, src_path: str, expected: bool) -> None:
        """Verify various regex patterns work with re.search semantics."""
        judger = _make_judger(exclude_regex=[regex])
        file = _make_file(src_path)
        result, _ = judger.evaluate_file(file)
        assert result is expected
