import pytest

from assistant.main import confirm, parse_line


@pytest.mark.parametrize("answer", ["да", "  ДА  ", "Да"])
def test_confirm_accepts_only_explicit_yes(monkeypatch, answer):
    monkeypatch.setattr("builtins.input", lambda prompt: answer)
    assert confirm("delete_file", {"path": "a"}) is True


@pytest.mark.parametrize("answer", ["нет", "", "yes", "y", "да!", "даа"])
def test_confirm_refuses_everything_else(monkeypatch, answer):
    monkeypatch.setattr("builtins.input", lambda prompt: answer)
    assert confirm("delete_file", {"path": "a"}) is False


def test_confirm_refuses_on_end_of_input(monkeypatch):
    def raise_eof(prompt):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    assert confirm("delete_file", {}) is False


def test_parse_line():
    assert parse_line("file_size path=a.txt") == (
        "file_size", {"path": "a.txt"})
    assert parse_line("find_file name=a=b") == (
        "find_file", {"name": "a=b"})


def test_parse_line_without_equals_raises():
    with pytest.raises(ValueError):
        parse_line("file_size a.txt")