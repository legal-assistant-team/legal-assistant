import sys
import pytest

windows_only = pytest.mark.skipif(
    sys.platform != "win32", reason="приём работает только в Windows")

from assistant.security.policy import resolve_allowed
from assistant.exceptions import PathNotAllowed
from assistant.security.policy import resolve_allowed, decide, RISK
def test_file_inside_is_allowed(tmp_path):
    (tmp_path / "a.txt").write_text("привет", encoding="utf-8")
    result = resolve_allowed("a.txt", str(tmp_path))
    assert result == (tmp_path / "a.txt").resolve()
    
    
@pytest.mark.parametrize("bad", [
    "../secret.txt",
    "sub/../../secret.txt",
    "C:\\Windows\\system32\\notepad.exe",
    "///secret.txt",
])
def test_paths_outside_are_rejected(tmp_path, bad):
    with pytest.raises(PathNotAllowed):
        resolve_allowed(bad, str(tmp_path))
        
@windows_only
@pytest.mark.parametrize("name", [
    "a.txt.",          # точка в конце
    "a.txt ",          # пробел в конце
    "CON", "NUL", "COM1",   # имена устройств
    "a.txt:hidden",    # альтернативный поток
])
def test_tricky_windows_names_are_rejected(tmp_path, name):
    with pytest.raises(PathNotAllowed):
        resolve_allowed(name, str(tmp_path))


@windows_only
def test_drive_letter_case_is_ignored(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("привет", encoding="utf-8")
    swapped = str(f)[0].swapcase() + str(f)[1:]   # C:\... -> c:\...
    assert resolve_allowed(swapped, str(tmp_path)) == f.resolve()
    
@pytest.mark.parametrize("tool", [
    "find_file", "read_file", "file_size", "search_legal",
    "web_search", "system_info", "list_processes",
])
def test_low_risk_is_allowed(tool):
    assert decide(tool) == "allow"


@pytest.mark.parametrize("tool", [
    "fetch_url", "open_url", "open_file", "run_program", "delete_file",
])
def test_medium_and_high_risk_asks(tool):
    assert decide(tool) == "ask"


@pytest.mark.parametrize("tool", [
    "",                # пустая строка
    "unknown_tool",    # такого нет в таблице
    "DELETE_FILE",     # другой регистр
    "Delete_File",
    " read_file",      # пробел спереди
    "read_file ",      # пробел сзади
    "read_file\n",     # перевод строки
    "rm",
])
def test_unknown_tool_is_denied(tool):
    assert decide(tool) == "deny"


@pytest.mark.parametrize("tool", [None, 123, ["read_file"]])
def test_non_string_is_denied(tool):
    assert decide(tool) == "deny"


def test_risk_table_has_valid_levels():
    assert set(RISK.values()) <= {"low", "medium", "high"}
    
