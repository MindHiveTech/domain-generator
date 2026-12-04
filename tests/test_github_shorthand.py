"""Tests for GitHub shorthand support in add-project."""

import pytest

from domain_generator.commands.add_project import _resolve_source


class TestResolveSource:
    """Tests for _resolve_source()."""

    def test_https_url(self):
        result = _resolve_source("https://github.com/org/repo")
        assert result["type"] == "url"
        assert result["url"] == "https://github.com/org/repo"

    def test_http_url(self):
        result = _resolve_source("http://github.com/org/repo")
        assert result["type"] == "url"
        assert result["url"] == "http://github.com/org/repo"

    def test_git_ssh_url(self):
        result = _resolve_source("git@github.com:org/repo.git")
        assert result["type"] == "url"
        assert result["url"] == "git@github.com:org/repo.git"

    def test_github_shorthand(self):
        result = _resolve_source("MindHiveTech/domain-generator")
        assert result["type"] == "url"
        assert result["url"] == "https://github.com/MindHiveTech/domain-generator.git"

    def test_github_shorthand_simple(self):
        result = _resolve_source("org/repo")
        assert result["type"] == "url"
        assert result["url"] == "https://github.com/org/repo.git"

    def test_github_shorthand_with_dots(self):
        result = _resolve_source("org/repo.js")
        assert result["type"] == "url"
        assert result["url"] == "https://github.com/org/repo.js.git"

    def test_github_shorthand_with_hyphens(self):
        result = _resolve_source("my-org/my-repo")
        assert result["type"] == "url"
        assert result["url"] == "https://github.com/my-org/my-repo.git"

    def test_github_shorthand_with_underscores(self):
        result = _resolve_source("my_org/my_repo")
        assert result["type"] == "url"
        assert result["url"] == "https://github.com/my_org/my_repo.git"

    def test_local_path_relative(self):
        result = _resolve_source("./my-project")
        assert result["type"] == "local"
        assert result["path"] == "./my-project"

    def test_local_path_absolute(self):
        result = _resolve_source("/home/user/projects/my-repo")
        assert result["type"] == "local"
        assert result["path"] == "/home/user/projects/my-repo"

    def test_local_path_home(self):
        result = _resolve_source("~/projects/my-repo")
        assert result["type"] == "local"
        assert result["path"] == "~/projects/my-repo"

    def test_single_word_is_local(self):
        """Single word (no slash) is treated as local path, not shorthand."""
        result = _resolve_source("my-project")
        assert result["type"] == "local"
        assert result["path"] == "my-project"

    def test_triple_segment_is_local(self):
        """Three segments is a path, not shorthand."""
        result = _resolve_source("a/b/c")
        assert result["type"] == "local"
        assert result["path"] == "a/b/c"
