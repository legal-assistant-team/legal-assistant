import pytest

from assistant.exceptions import PathNotAllowed
from assistant.tools import registry
from assistant.tools.files import file_size, read_file, find_file


@pytest.fixture
def sandbox(tmp_path):
    (tmp_path / "a.txt").write_text("привет", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "contract_1.txt").write_text("договор", encoding="utf-8")
    return tmp_path


def test_file_size(sandbox):
    # "привет" в utf-8 это 12 байт
    assert file_size("a.txt", str(sandbox)) == "12 байт"


def test_read_file(sandbox):
    assert read_file("a.txt", str(sandbox)) == "привет"


def test_read_file_respects_max_chars(sandbox):
    assert read_file("a.txt", str(sandbox), max_chars=3) == "при"


def test_find_file_by_part_of_name(sandbox):
    result = find_file("contract", str(sandbox))
    assert "contract_1.txt" in result
    assert "a.txt" not in result


def test_find_file_nothing_found(sandbox):
    assert find_file("zzz", str(sandbox)) == "Ничего не найдено"


@pytest.mark.parametrize("bad", ["", "../a", "sub/contract", "..\\a"])
def test_find_file_rejects_path_like_names(sandbox, bad):
    assert "без путей" in find_file(bad, str(sandbox))


@pytest.mark.parametrize("func", [file_size, read_file])
@pytest.mark.parametrize("bad", [
    "../secret.txt",
    "sub/../../secret.txt",
    "C:\\Windows\\system32\\notepad.exe",
])
def test_paths_outside_are_rejected(sandbox, func, bad):
    with pytest.raises(PathNotAllowed):
        func(bad, str(sandbox))


def test_tools_are_registered_with_schema():
    for name in ("file_size", "read_file", "find_file"):
        assert name in registry.TOOLS
        assert registry.TOOLS[name]["parameters"]["required"]


def test_call_tool_blocks_path_escape(sandbox):
    with pytest.raises(PathNotAllowed):
        registry.call_tool("read_file", {"path": "../x.txt"},
                           lambda n, a: True, str(sandbox))


def test_call_tool_reads_file_without_confirm(sandbox):
    def confirm(n, a):
        raise AssertionError("confirm не должен вызываться")

    assert registry.call_tool("read_file", {"path": "a.txt"},
                              confirm, str(sandbox)) == "привет"