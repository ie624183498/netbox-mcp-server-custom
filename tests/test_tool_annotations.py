"""Tests for MCP tool annotations."""

import asyncio

from netbox_mcp_server.server import mcp

WRITE_TOOL_ANNOTATIONS = {
    "netbox_create_rack": {"read_only_hint": False, "destructive_hint": False},
    "netbox_update_rack": {"read_only_hint": False, "destructive_hint": False},
    "netbox_delete_rack": {"read_only_hint": False, "destructive_hint": True},
}


def test_tools_declare_expected_annotations():
    tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}

    assert set(WRITE_TOOL_ANNOTATIONS) <= set(tools)

    for name, tool in tools.items():
        assert tool.annotations is not None, name
        if name in WRITE_TOOL_ANNOTATIONS:
            expected = WRITE_TOOL_ANNOTATIONS[name]
            assert tool.annotations.read_only_hint is expected["read_only_hint"], name
            assert tool.annotations.destructive_hint is expected["destructive_hint"], name
        else:
            assert tool.annotations.read_only_hint is True, name
