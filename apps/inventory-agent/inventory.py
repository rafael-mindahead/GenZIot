"""Synthetic inventory, parameterized SQL and strict tool contracts."""
import sqlite3
from contextlib import closing
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class SKU(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    sku: str = Field(pattern=r"^[A-Z0-9-]{1,24}$")

class Empty(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

SCHEMAS = {"get_stock": SKU, "low_stock": Empty}

class Item(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    sku: str
    name: str
    quantity: int = Field(ge=0)
    minimum: int = Field(ge=0)

class Answer(BaseModel):
    status: Literal["ok", "not_found", "clarify", "blocked", "error"]
    message: str
    items: list[Item] = Field(default_factory=list)
    source: Literal["sqlite-demo"] | None = None

def validate_calls(calls):
    if not calls:
        return None
    if len(calls) != 1:
        raise ValueError("Only one tool call per request")
    call = calls[0]
    name = call.get("name")
    if not isinstance(name, str) or name not in SCHEMAS:
        raise ValueError("Tool not allowed")
    return name, SCHEMAS[name].model_validate(call.get("args")).model_dump()

def query(name, args):
    name, args = validate_calls([{"name": name, "args": args}])
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE inventory(sku TEXT PRIMARY KEY, name TEXT, quantity INTEGER, minimum INTEGER)")
        db.executemany("INSERT INTO inventory VALUES(?,?,?,?)", [
            ("SKU-001", "Sensor", 4, 10),
            ("SKU-002", "Reader", 35, 8),
            ("SKU-003", "Cable", 0, 5),
        ])
        db.execute("PRAGMA query_only=ON")
        if name == "get_stock":
            rows = db.execute("SELECT * FROM inventory WHERE sku=?", (args["sku"],))
        else:
            rows = db.execute("SELECT * FROM inventory WHERE quantity < minimum ORDER BY sku")
        return [Item.model_validate(dict(row)).model_dump() for row in rows]

def answer(name, rows):
    items = [Item.model_validate(row) for row in rows]
    if not items and name == "get_stock":
        return Answer(status="not_found", message="SKU não encontrado.", source="sqlite-demo")
    message = "; ".join(f"{i.sku}: {i.quantity} unidades (mínimo {i.minimum})" for i in items)
    return Answer(status="ok", message=message or "Nenhum item abaixo do mínimo.",
                  items=items, source="sqlite-demo")
