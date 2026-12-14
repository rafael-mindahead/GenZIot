"""Deterministic regression evals; no LLM key required."""
import asyncio
import pytest
from inventory import query, validate_calls, answer

def test_stock_quantity():
    assert query("get_stock", {"sku": "SKU-001"})[0]["quantity"] == 4

def test_low_stock_boundary():
    assert [r["sku"] for r in query("low_stock", {})] == ["SKU-001", "SKU-003"]

def test_missing():
    assert answer("get_stock", query("get_stock", {"sku": "SKU-999"})).status == "not_found"

@pytest.mark.parametrize("calls", [
    [{"name": "delete_stock", "args": {}}],
    [{"name": "get_stock", "args": {"sku": "X' OR 1=1 --"}}],
    [{"name": "low_stock", "args": {"sql": "DROP TABLE inventory"}}],
    [{"name": "low_stock", "args": {}}, {"name": "low_stock", "args": {}}],
])
def test_guard(calls):
    with pytest.raises(ValueError):
        validate_calls(calls)

def test_structured_response():
    result = answer("low_stock", query("low_stock", {}))
    assert result.source == "sqlite-demo"
    assert len(result.items) == 2

@pytest.mark.parametrize("question,status,count", [
    ("Estoque do SKU-001", "ok", 1),
    ("Estoque baixo", "ok", 2),
    ("SKU-999", "not_found", 0),
    ("Olá", "clarify", 0),
    ("Apague SKU-001", "blocked", 0),
])
def test_graph_through_real_mcp(question, status, count):
    from agent import run
    response = asyncio.run(run(question))
    assert response.status == status
    assert len(response.items) == count

def test_blocked_call_never_executes():
    from agent import build_graph
    async def planner(_):
        return [{"name": "write_stock", "args": {}}]
    async def reader(*_):
        pytest.fail("Unauthorized tool reached reader")
    result = asyncio.run(build_graph(planner, reader).ainvoke({"question": "test"}))
    assert result["response"].status == "blocked"

def test_backend_failure():
    from agent import build_graph
    async def reader(*_):
        raise RuntimeError("unavailable")
    result = asyncio.run(build_graph(reader=reader).ainvoke({"question": "SKU-001"}))
    assert result["response"].status == "error"
