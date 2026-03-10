"""Tests for utils/console.py and utils/paths.py."""

from pathlib import Path

from domain_generator.utils.console import (
    error,
    info,
    print_code,
    print_panel,
    print_table,
    success,
    warning,
)
from domain_generator.utils.paths import (
    DOMAIN_DIRS,
    DOMAIN_REQUIRED_FILES,
    ensure_dir,
    find_domain_root,
    get_domain_structure,
    is_domain,
    is_obsidian_vault,
)

# --- Console Tests ---


def test_success_message(capsys) -> None:
    """Test success prints green marker."""
    success("done")
    captured = capsys.readouterr()
    assert "done" in captured.out


def test_error_message(capsys) -> None:
    """Test error prints red marker."""
    error("failed")
    captured = capsys.readouterr()
    assert "failed" in captured.out


def test_warning_message(capsys) -> None:
    """Test warning prints yellow marker."""
    warning("caution")
    captured = capsys.readouterr()
    assert "caution" in captured.out


def test_info_message(capsys) -> None:
    """Test info prints blue marker."""
    info("note")
    captured = capsys.readouterr()
    assert "note" in captured.out


def test_print_table(capsys) -> None:
    """Test print_table outputs a table."""
    print_table(
        title="Test Table",
        columns=["Col1", "Col2"],
        rows=[["a", "b"], ["c", "d"]],
    )
    captured = capsys.readouterr()
    assert "Test Table" in captured.out
    assert "Col1" in captured.out
    assert "Col2" in captured.out


def test_print_table_no_header(capsys) -> None:
    """Test print_table without header."""
    print_table(
        title="No Header",
        columns=["A", "B"],
        rows=[["x", "y"]],
        show_header=False,
    )
    captured = capsys.readouterr()
    assert "No Header" in captured.out


def test_print_panel(capsys) -> None:
    """Test print_panel outputs a panel."""
    print_panel("Panel content", title="My Panel", border_style="green")
    captured = capsys.readouterr()
    assert "Panel content" in captured.out
    assert "My Panel" in captured.out


def test_print_panel_defaults(capsys) -> None:
    """Test print_panel with default parameters."""
    print_panel("content")
    captured = capsys.readouterr()
    assert "content" in captured.out


def test_print_code(capsys) -> None:
    """Test print_code outputs syntax-highlighted code."""
    print_code("x = 1", language="python")
    captured = capsys.readouterr()
    assert "x" in captured.out


def test_print_code_no_line_numbers(capsys) -> None:
    """Test print_code without line numbers."""
    print_code("print('hello')", language="python", line_numbers=False)
    captured = capsys.readouterr()
    assert "print" in captured.out


# --- Path Utilities Tests ---


def test_find_domain_root_at_root(tmp_path: Path) -> None:
    """Test find_domain_root at the domain root."""
    (tmp_path / "domain.yaml").write_text("name: test\n")
    result = find_domain_root(tmp_path)
    assert result == tmp_path.resolve()


def test_find_domain_root_from_subdir(tmp_path: Path) -> None:
    """Test find_domain_root from a subdirectory."""
    (tmp_path / "domain.yaml").write_text("name: test\n")
    subdir = tmp_path / "docs" / "guides"
    subdir.mkdir(parents=True)
    result = find_domain_root(subdir)
    assert result == tmp_path.resolve()


def test_find_domain_root_not_found(tmp_path: Path) -> None:
    """Test find_domain_root returns None when not in domain."""
    subdir = tmp_path / "not_a_domain"
    subdir.mkdir()
    result = find_domain_root(subdir)
    assert result is None


def test_find_domain_root_string_path(tmp_path: Path) -> None:
    """Test find_domain_root accepts string path."""
    (tmp_path / "domain.yaml").write_text("name: test\n")
    result = find_domain_root(str(tmp_path))
    assert result == tmp_path.resolve()


def test_ensure_dir_creates(tmp_path: Path) -> None:
    """Test ensure_dir creates directory."""
    new_dir = tmp_path / "new" / "nested" / "dir"
    result = ensure_dir(new_dir)
    assert result.exists()
    assert result.is_dir()
    assert result == new_dir


def test_ensure_dir_existing(tmp_path: Path) -> None:
    """Test ensure_dir with existing directory."""
    existing = tmp_path / "existing"
    existing.mkdir()
    result = ensure_dir(existing)
    assert result.exists()
    assert result == existing


def test_ensure_dir_string_path(tmp_path: Path) -> None:
    """Test ensure_dir accepts string path."""
    new_dir = tmp_path / "str_dir"
    result = ensure_dir(str(new_dir))
    assert result.exists()
    assert isinstance(result, Path)


def test_is_domain_true(tmp_path: Path) -> None:
    """Test is_domain returns True for domain."""
    (tmp_path / "domain.yaml").write_text("name: test\n")
    assert is_domain(tmp_path) is True


def test_is_domain_false(tmp_path: Path) -> None:
    """Test is_domain returns False for non-domain."""
    assert is_domain(tmp_path) is False


def test_is_domain_string_path(tmp_path: Path) -> None:
    """Test is_domain accepts string path."""
    (tmp_path / "domain.yaml").write_text("name: test\n")
    assert is_domain(str(tmp_path)) is True


def test_is_obsidian_vault_true(tmp_path: Path) -> None:
    """Test is_obsidian_vault returns True for vault."""
    (tmp_path / ".obsidian").mkdir()
    assert is_obsidian_vault(tmp_path) is True


def test_is_obsidian_vault_false(tmp_path: Path) -> None:
    """Test is_obsidian_vault returns False for non-vault."""
    assert is_obsidian_vault(tmp_path) is False


def test_is_obsidian_vault_string_path(tmp_path: Path) -> None:
    """Test is_obsidian_vault accepts string path."""
    (tmp_path / ".obsidian").mkdir()
    assert is_obsidian_vault(str(tmp_path)) is True


def test_get_domain_structure_full(tmp_path: Path) -> None:
    """Test get_domain_structure with all components."""
    for d in DOMAIN_DIRS:
        (tmp_path / d).mkdir(exist_ok=True)
    for f in DOMAIN_REQUIRED_FILES:
        (tmp_path / f).write_text("test\n")

    structure = get_domain_structure(tmp_path)
    for d in DOMAIN_DIRS:
        assert structure[d] is True
    for f in DOMAIN_REQUIRED_FILES:
        assert structure[f] is True


def test_get_domain_structure_empty(tmp_path: Path) -> None:
    """Test get_domain_structure with no components."""
    structure = get_domain_structure(tmp_path)
    for d in DOMAIN_DIRS:
        assert structure[d] is False
    for f in DOMAIN_REQUIRED_FILES:
        assert structure[f] is False


def test_get_domain_structure_partial(tmp_path: Path) -> None:
    """Test get_domain_structure with some components."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "domain.yaml").write_text("name: test\n")

    structure = get_domain_structure(tmp_path)
    assert structure["docs"] is True
    assert structure["domain.yaml"] is True
    assert structure["content"] is False
    assert structure["CLAUDE.md"] is False


def test_get_domain_structure_string_path(tmp_path: Path) -> None:
    """Test get_domain_structure accepts string path."""
    structure = get_domain_structure(str(tmp_path))
    assert isinstance(structure, dict)


def test_domain_dirs_constant() -> None:
    """Test DOMAIN_DIRS contains expected directories."""
    assert "docs" in DOMAIN_DIRS
    assert "content" in DOMAIN_DIRS
    assert "notes" in DOMAIN_DIRS
    assert "projects" in DOMAIN_DIRS
    assert ".domain" in DOMAIN_DIRS


def test_domain_required_files_constant() -> None:
    """Test DOMAIN_REQUIRED_FILES contains expected files."""
    assert "domain.yaml" in DOMAIN_REQUIRED_FILES
    assert "CLAUDE.md" in DOMAIN_REQUIRED_FILES
    assert ".gitignore" in DOMAIN_REQUIRED_FILES
