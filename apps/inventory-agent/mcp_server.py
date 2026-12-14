"""MCP v1 server, stdio transport. No arbitrary SQL or write tools."""
import json
from mcp.server.fastmcp import FastMCP
from inventory import query

server = FastMCP("genziot-inventory")

@server.tool()
def get_stock(sku: str) -> str:
    """Find one product by exact SKU in the synthetic inventory."""
    return json.dumps(query("get_stock", {"sku": sku}), ensure_ascii=False)

@server.tool()
def low_stock() -> str:
    """List products with quantity strictly below their minimum."""
    return json.dumps(query("low_stock", {}), ensure_ascii=False)

if __name__ == "__main__":
    server.run(transport="stdio")
