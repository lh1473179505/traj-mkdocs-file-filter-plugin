"""Tests for regex filtering semantics in Judger.evaluate_file."""

from __future__ import annotations

from types import SimpleNamespace

from mkdocs.config.defaults import MkDocsConfig

from mkdocs_file_filter_plugin.judger import Judger
from mkdocs_file_filter_plugin.plugin_config import PluginConfig


def _make_judger(
    include_regex: list[str] | None = None,
    exclude_regex: list[str] | None = None,
) -> Judger:
    """Build a Judger with only regex rules populated (everything else default)."""
    plugin_config = PluginConfig()
    if include_regex is not None:
        plugin_config.include_regex = include_regex
    if exclude_regex is not None:
        plugin_config.exclude_regex = exclude_regex
    mkdocs_config = MkDocsConfig()
    return Judger(plugin_config, mkdocs_config)


def _fake_file(src_path: str) -> SimpleNamespace:
    """Minimal stand-in for mkdocs.structure.files.File."""
    return SimpleNamespace(
        src_path=src_path,
        abs_src_path=None,
        is_documentation_page=lambda: True,
    )


class TestIncludeRegex:
    """include_regex should match anywhere inside the path (re.search semantics)."""

    def test_subpath_match(self) -> None:
        """regex 'guide/.*' must hit 'en/guide/intro.md' even though it is not at the start."""
        judger = _make_judger(include_regex=[r"guide/.*"])
        result, reason = judger.evaluate_file(_fake_file("en/guide/intro.md"))
        assert result is True
        assert "regex:" in reason

    def test_prefix_match(self) -> None:
        """regex should still match when the pattern sits at the very beginning."""
        judger = _make_judger(include_regex=[r"guide/.*"])
        result, _ = judger.evaluate_file(_fake_file("guide/intro.md"))
        assert result is True

    def test_no_match_returns_true_by_default(self) -> None:
        """When no include rule matches and no exclude rule matches, file is kept."""
        judger = _make_judger(include_regex=[r"^zzz_only_this$"])
        result, reason = judger.evaluate_file(_fake_file("en/guide/intro.md"))
        assert result is True
        assert reason == "no rule"


class TestExcludeRegex:
    """exclude_regex should match anywhere inside the path (re.search semantics)."""

    def test_subpath_match(self) -> None:
        """regex 'draft/.*' must hit 'docs/draft/page.md' even though it is not at the start."""
        judger = _make_judger(exclude_regex=[r"draft/.*"])
        result, reason = judger.evaluate_file(_fake_file("docs/draft/page.md"))
        assert result is False
        assert "regex:" in reason

    def test_prefix_match(self) -> None:
        """regex should still match when the pattern sits at the very beginning."""
        judger = _make_judger(exclude_regex=[r"draft/.*"])
        result, _ = judger.evaluate_file(_fake_file("draft/page.md"))
        assert result is False

    def test_no_match_keeps_file(self) -> None:
        """When no exclude rule matches, file is kept."""
        judger = _make_judger(exclude_regex=[r"^zzz_never_matches$"])
        result, reason = judger.evaluate_file(_fake_file("docs/draft/page.md"))
        assert result is True
        assert reason == "no rule"


class TestIncludeTakesPrecedenceOverExclude:
    """Existing priority: include rules are evaluated before exclude rules."""

    def test_include_wins(self) -> None:
        """If both include and exclude regex match the same file, include takes precedence."""
        judger = _make_judger(
            include_regex=[r"guide/.*"],
            exclude_regex=[r"guide/.*"],
        )
        result, reason = judger.evaluate_file(_fake_file("en/guide/intro.md"))
        assert result is True
        assert reason.startswith("regex:")
