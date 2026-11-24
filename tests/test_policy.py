import pytest

from assistant.security.policy import resolve_allowed
from assistant.exceptions import PathNotAllowed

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