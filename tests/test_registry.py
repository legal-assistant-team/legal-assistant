import pytest

from assistant.exceptions import ActionDenied
from assistant.tools import registry


@pytest.fixture(autouse=True)
def clean_registry():
    """Перед каждым тестом реестр пустой, после теста возвращаем как было."""
    saved = dict(registry.TOOLS)
    registry.TOOLS.clear()
    yield
    registry.TOOLS.clear()
    registry.TOOLS.update(saved)


def make_tool(calls):
    def fake(root, **kwargs):
        calls.append(kwargs)
        return "ok"
    return fake


def test_unknown_tool_is_denied():
    with pytest.raises(ActionDenied):
        registry.call_tool("nope", {}, lambda n, a: True, "root")


def test_tool_missing_from_risk_table_is_denied():
    calls = []
    registry.register("secret_tool", make_tool(calls), "x", {})
    with pytest.raises(ActionDenied):
        registry.call_tool("secret_tool", {}, lambda n, a: True, "root")
    assert calls == []


def test_non_dict_args_are_denied():
    calls = []
    registry.register("file_size", make_tool(calls), "x", {})
    with pytest.raises(ActionDenied):
        registry.call_tool("file_size", "path=a", lambda n, a: True, "r")
    assert calls == []


def test_low_risk_runs_without_confirm():
    calls = []
    registry.register("file_size", make_tool(calls), "x", {})

    def confirm(n, a):
        raise AssertionError("confirm не должен вызываться")

    assert registry.call_tool("file_size", {"path": "a"}, confirm, "r") == "ok"
    assert calls == [{"path": "a"}]


def test_declined_confirm_does_not_call_tool():
    calls = []
    registry.register("delete_file", make_tool(calls), "x", {})
    with pytest.raises(ActionDenied):
        registry.call_tool("delete_file", {"path": "a"},
                           lambda n, a: False, "r")
    assert calls == []


def test_accepted_confirm_calls_tool():
    calls = []
    registry.register("delete_file", make_tool(calls), "x", {})
    registry.call_tool("delete_file", {"path": "a"}, lambda n, a: True, "r")
    assert calls == [{"path": "a"}]


def test_model_cannot_override_root():
    calls = []
    registry.register("file_size", make_tool(calls), "x", {})
    with pytest.raises(TypeError):
        registry.call_tool("file_size", {"root": "C:/Windows"},
                           lambda n, a: True, "safe")
    assert calls == []