"""Tests that evaluate_file uses normalized paths without mutating the File object."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from mkdocs_file_filter_plugin.judger import Judger


class FakeFile:
    """Minimal MkDocs File test double with Windows-style paths."""

    def __init__(self, src_path: str, abs_src_path: str | None, is_doc_page: bool = True) -> None:
        self.src_path = src_path
        self.abs_src_path = abs_src_path
        self._is_doc_page = is_doc_page

    def is_documentation_page(self) -> bool:
        return self._is_doc_page


def _make_judger(**overrides) -> Judger:
    """Build a Judger with sensible defaults; pass keyword overrides for PluginConfig attrs."""
    defaults = {
        "only_doc_pages": False,
        "include_glob": [],
        "include_regex": [],
        "include_tag": [],
        "exclude_glob": [],
        "exclude_regex": [],
        "exclude_tag": [],
        "mkdocsignore": False,
        "metadata_property": "tags",
    }
    defaults.update(overrides)
    plugin_config = MagicMock(**defaults)
    mkdocs_config = MagicMock()
    return Judger(plugin_config, mkdocs_config)


class TestPathFixNoMutation:
    """evaluate_file must not overwrite file.src_path or file.abs_src_path."""

    def test_include_glob_matches_with_backslash_src_path(self) -> None:
        judger = _make_judger(include_glob=["docs/*.md"])
        file = FakeFile(src_path="docs\\page.md", abs_src_path="C:\\project\\docs\\page.md")

        included, reason = judger.evaluate_file(file)

        assert included is True
        assert "glob" in reason
        # Original object must be untouched
        assert file.src_path == "docs\\page.md"
        assert file.abs_src_path == "C:\\project\\docs\\page.md"

    def test_exclude_glob_matches_with_backslash_src_path(self) -> None:
        judger = _make_judger(exclude_glob=["docs/secret.*"])
        file = FakeFile(src_path="docs\\secret.md", abs_src_path="C:\\project\\docs\\secret.md")

        included, reason = judger.evaluate_file(file)

        assert included is False
        assert "glob" in reason
        assert file.src_path == "docs\\secret.md"
        assert file.abs_src_path == "C:\\project\\docs\\secret.md"

    def test_include_regex_matches_with_backslash_src_path(self) -> None:
        judger = _make_judger(include_regex=[r"docs/.*\.md"])
        file = FakeFile(src_path="docs\\guide.md", abs_src_path="C:\\project\\docs\\guide.md")

        included, reason = judger.evaluate_file(file)

        assert included is True
        assert "regex" in reason
        assert file.src_path == "docs\\guide.md"

    def test_exclude_regex_matches_with_backslash_src_path(self) -> None:
        judger = _make_judger(exclude_regex=[r"docs/draft_.*"])
        file = FakeFile(src_path="docs\\draft_notes.md", abs_src_path=None)

        included, reason = judger.evaluate_file(file)

        assert included is False
        assert "regex" in reason
        assert file.src_path == "docs\\draft_notes.md"
        assert file.abs_src_path is None

    def test_no_rule_hit_preserves_paths(self) -> None:
        judger = _make_judger()
        file = FakeFile(src_path="docs\\page.md", abs_src_path="C:\\project\\docs\\page.md")

        included, reason = judger.evaluate_file(file)

        assert included is True
        assert reason == "no rule"
        assert file.src_path == "docs\\page.md"
        assert file.abs_src_path == "C:\\project\\docs\\page.md"

    def test_abs_src_path_none_is_preserved(self) -> None:
        judger = _make_judger(include_glob=["*.md"])
        file = FakeFile(src_path="readme.md", abs_src_path=None)

        included, _ = judger.evaluate_file(file)

        assert included is True
        assert file.abs_src_path is None

    @pytest.mark.parametrize(
        ("src_path", "glob", "should_match"),
        [
            ("docs\\sub\\page.md", "docs/sub/*.md", True),
            ("docs\\sub\\page.md", "other/*.md", False),
            ("index.md", "index.md", True),
        ],
    )
    def test_glob_semantics_with_various_paths(
        self, src_path: str, glob: str, should_match: bool
    ) -> None:
        judger = _make_judger(include_glob=[glob])
        file = FakeFile(src_path=src_path, abs_src_path=None)

        included, reason = judger.evaluate_file(file)

        if should_match:
            assert included is True
            assert "glob" in reason
        else:
            assert reason == "no rule"
        # Always: no mutation
        assert file.src_path == src_path
