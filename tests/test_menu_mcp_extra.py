"""Public MCP tool transport and privacy coverage."""

from helpers import staff_headers


def rpc(client, method, params=None):
    response = client.post("/mcp/", json={"jsonrpc": "2.0", "id": 1,
                                          "method": method, "params": params or {}},
                           headers={"Accept": "application/json, text/event-stream"})
    assert response.status_code == 200, response.text
    return response.json()["result"]


def test_public_mcp_tools_show_only_available_menu(client):
    rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "test", "version": "1"}})
    listing = rpc(client, "tools/list")
    assert {tool["name"] for tool in listing["tools"]} == {
        "list_available_dishes", "get_available_dish_price"}
    assert all(tool["annotations"]["readOnlyHint"] for tool in listing["tools"])
    dishes = rpc(client, "tools/call", {"name": "list_available_dishes",
                                        "arguments": {"spicy": True}})
    text = str(dishes)
    assert "Nihari" not in text
    assert "Karahi" in text
    assert "password" not in text and "cost_price" not in text
    price = rpc(client, "tools/call", {"name": "get_available_dish_price",
                                       "arguments": {"name": "Chai"}})
    assert "80" in str(price)
