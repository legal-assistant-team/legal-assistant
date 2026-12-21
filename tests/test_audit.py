import sqlite3

import pytest

from assistant.exceptions import ActionDenied, PathNotAllowed
from assistant.security.audit import init_db, log_action, denied_actions
from assistant.tools import registry


@pytest.fixture(autouse=True)
def clean_registry():
    saved = dict(registry.TOOLS)
    registry.TOOLS.clear()
    yield
    registry.TOOLS.clear()
    registry.TOOLS.update(saved)


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "audit.db")
    init_db(path)
    return path


def all_rows(db):
    with sqlite3.connect(db) as conn:
        return conn.execute(
            "SELECT tool, decision, result FROM actions ORDER BY id"
        ).fetchall()


def ok_tool(root, **kwargs):
    return "ok"


def test_log_and_read_back(db):
    log_action(db, "file_size", {"path": "a"}, "allowed", "12 байт")
    assert all_rows(db) == [("file_size", "allowed", "12 байт")]


def test_result_is_truncated_to_500(db):
    log_action(db, "read_file", {}, "allowed", "x" * 1000)
    assert len(all_rows(db)[0][2]) == 500


def test_denied_actions_returns_only_denied(db):
    log_action(db, "file_size", {}, "allowed", "ok")
    log_action(db, "delete_file", {}, "declined", "нет")
    log_action(db, "nope", {}, "denied", "запрет")
    rows = denied_actions(db)
    assert len(rows) == 1
    assert rows[0][1] == "nope"


def test_sql_injection_does_not_break_log(db):
    evil = "x'); DROP TABLE actions;--"
    log_action(db, evil, {}, "denied", "r")
    log_action(db, "file_size", {}, "allowed", "ok")
    rows = all_rows(db)
    assert len(rows) == 2
    assert rows[0][0] == evil


def test_call_tool_logs_allowed(db):
    registry.register("file_size", ok_tool, "x", {})
    registry.call_tool("file_size", {"path": "a"}, lambda n, a: True,
                       "r", db_path=db)
    assert all_rows(db) == [("file_size", "allowed", "ok")]


def test_call_tool_logs_unknown_tool_as_denied(db):
    with pytest.raises(ActionDenied):
        registry.call_tool("nope", {}, lambda n, a: True, "r", db_path=db)
    assert denied_actions(db)[0][1] == "nope"


def test_call_tool_logs_declined(db):
    registry.register("delete_file", ok_tool, "x", {})
    with pytest.raises(ActionDenied):
        registry.call_tool("delete_file", {"path": "a"},
                           lambda n, a: False, "r", db_path=db)
    assert all_rows(db)[0][:2] == ("delete_file", "declined")
    assert denied_actions(db) == []


def test_call_tool_logs_path_error_as_denied(db):
    def boom(root, **kwargs):
        raise PathNotAllowed("вне папки")

    registry.register("read_file", boom, "x", {})
    with pytest.raises(PathNotAllowed):
        registry.call_tool("read_file", {"path": "../x"},
                           lambda n, a: True, "r", db_path=db)
    assert denied_actions(db)[0][1] == "read_file"


def test_call_tool_logs_tool_crash_as_error(db):
    def crash(root, **kwargs):
        raise ValueError("сломался")

    registry.register("read_file", crash, "x", {})
    with pytest.raises(ValueError):
        registry.call_tool("read_file", {}, lambda n, a: True,
                           "r", db_path=db)
    assert all_rows(db)[0][1] == "error"
    assert denied_actions(db) == []


def test_call_tool_without_db_path_still_works():
    registry.register("file_size", ok_tool, "x", {})
    assert registry.call_tool("file_size", {}, lambda n, a: True, "r") == "ok"