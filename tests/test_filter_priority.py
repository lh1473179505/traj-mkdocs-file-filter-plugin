"""Test that exclude rules take priority over include rules in evaluate_file."""

from __future__ import annotations

import pathlib
from unittest.mock import patch

import pytest
from mkdocs.config.defaults import MkDocsConfig

from mkdocs_file_filter_plugin.judger import Judger
from mkdocs_file_filter_plugin.plugin_config import PluginConfig
from mkdocs.structure.files import File as MkDocsFile


def _make_mkdocs_config(docs_dir: pathlib.Path) -> MkDocsConfig:
    """Create a minimal MkDocsConfig pointing at *docs_dir*."""
    cfg = MkDocsConfig()
    cfg.load_dict({"docs_dir": str(docs_dir)})
    cfg.validate()
    return cfg


def _make_judger(
    mkdocs_config: MkDocsConfig,
    **overrides: object,
) -> Judger:
    cfg = PluginConfig()
    cfg.load_dict(overrides)
    cfg.validate()
    return Judger(cfg, mkdocs_config)


def _mkdocs_file(name: str, docs_dir: pathlib.Path) -> MkDocsFile:
    return MkDocsFile(name, str(docs_dir), "site", use_directory_urls=False)


@pytest.fixture()
def docs_dir(tmp_path: pathlib.Path) -> pathlib.Path:
    d = tmp_path / "docs"
    d.mkdir()
    # write a dummy file so MkDocsFile can resolve abs_src_path
    (d / "dummy.md").write_text("# dummy", encoding="utf-8")
    return d


class TestFilterPriority:
    """Exclude rules must be evaluated before include rules."""

    def test_exclude_tag_overrides_include_glob(self, docs_dir: pathlib.Path) -> None:
        """A .md file with a 'draft' tag must be excluded even when include_glob matches."""
        mkdocs_cfg = _make_mkdocs_config(docs_dir)
        judger = _make_judger(
            mkdocs_cfg,
            include_glob=["*.md"],
            exclude_tag=["draft"],
        )

        f = _mkdocs_file("draft_post.md", docs_dir)
        with patch.object(Judger, f"_Judger__get_metadata", return_value=["draft"]):
            keep, reason = judger.evaluate_file(f)

        assert keep is False
        assert "draft" in reason

    def test_include_glob_still_works_without_exclude(self, docs_dir: pathlib.Path) -> None:
        """A plain .md file (no tags) matched by include_glob must be kept."""
        mkdocs_cfg = _make_mkdocs_config(docs_dir)
        judger = _make_judger(
            mkdocs_cfg,
            include_glob=["*.md"],
            exclude_tag=["draft"],
        )

        f = _mkdocs_file("normal_post.md", docs_dir)
        with patch.object(Judger, f"_Judger__get_metadata", return_value=[]):
            keep, reason = judger.evaluate_file(f)

        assert keep is True
        assert "glob" in reason

    def test_exclude_glob_overrides_include_glob(self, docs_dir: pathlib.Path) -> None:
        """exclude_glob must take priority when both include_glob and exclude_glob match."""
        mkdocs_cfg = _make_mkdocs_config(docs_dir)
        judger = _make_judger(
            mkdocs_cfg,
            include_glob=["*.md"],
            exclude_glob=["secret*"],
        )

        f = _mkdocs_file("secret.md", docs_dir)
        keep, reason = judger.evaluate_file(f)

        assert keep is False
        assert "glob" in reason

    def test_exclude_regex_overrides_include_regex(self, docs_dir: pathlib.Path) -> None:
        """exclude_regex must take priority when both include_regex and exclude_regex match."""
        mkdocs_cfg = _make_mkdocs_config(docs_dir)
        judger = _make_judger(
            mkdocs_cfg,
            include_regex=[r".*\.md"],
            exclude_regex=[r"private.*"],
        )

        f = _mkdocs_file("private_notes.md", docs_dir)
        keep, reason = judger.evaluate_file(f)

        assert keep is False
        assert "regex" in reason

    def test_no_matching_rule_returns_default(self, docs_dir: pathlib.Path) -> None:
        """When no include/exclude rule matches, file passes with 'no rule'."""
        mkdocs_cfg = _make_mkdocs_config(docs_dir)
        judger = _make_judger(
            mkdocs_cfg,
            include_glob=["*.md"],
            exclude_tag=["draft"],
        )

        f = _mkdocs_file("plain.txt", docs_dir)
        keep, reason = judger.evaluate_file(f)

        assert keep is True
        assert reason == "no rule"
