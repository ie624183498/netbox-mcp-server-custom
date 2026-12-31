"""MCP tool module registration."""

from collections.abc import Callable

from fastmcp import FastMCP

from netbox_mcp_server.netbox_client import NetBoxRestClient
from netbox_mcp_server.tools import racks


def register_tool_modules(
    mcp: FastMCP,
    get_client: Callable[[], NetBoxRestClient],
) -> None:
    """Register all feature tool modules."""
    racks.register_tools(mcp, get_client)
