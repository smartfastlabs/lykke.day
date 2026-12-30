"""Unit tests for writing whole files in one go."""

from pathlib import Path

import pytest

from lykke.core.utils.files import create_file, read_file, replace_file


def test_a_missing_file_has_no_content(tmp_path: Path) -> None:
    assert read_file(tmp_path / "keys.json") is None


def test_only_the_first_one_creates_a_file(tmp_path: Path) -> None:
    path = tmp_path / "new" / "keys.json"

    assert create_file(path, "first")
    assert not create_file(path, "second")

    assert read_file(path) == "first"
    assert path.stat().st_mode & 0o777 == 0o600
    assert list(path.parent.iterdir()) == [path]


def test_replacing_keeps_a_link_in_place(tmp_path: Path) -> None:
    file, link = tmp_path / "file", tmp_path / "link"
    file.write_text("before")
    link.symlink_to(file)

    replace_file(link, "after")

    assert link.is_symlink()
    assert file.read_text() == "after"


def test_a_failure_leaves_the_file_as_it_was(tmp_path: Path) -> None:
    path = tmp_path / "new" / "file"
    replace_file(path, "before")

    with pytest.raises(UnicodeEncodeError):
        replace_file(path, "\ud800")  # Half a character can't be written.

    assert path.read_text() == "before"
    assert list(path.parent.iterdir()) == [path]
