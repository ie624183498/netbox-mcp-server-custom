"""Rack management MCP tools."""

from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP

from netbox_mcp_server.netbox_client import NetBoxRestClient
from netbox_mcp_server.netbox_types import NETBOX_OBJECT_TYPES

RACK_ENDPOINT = NETBOX_OBJECT_TYPES["dcim.rack"]["endpoint"]

RACK_WRITABLE_FIELDS = frozenset(
    {
        "name",
        "facility_id",
        "site",
        "location",
        "status",
        "role",
        "tenant",
        "rack_type",
        "width",
        "u_height",
        "starting_unit",
        "desc_units",
        "outer_width",
        "outer_depth",
        "outer_unit",
        "weight",
        "max_weight",
        "weight_unit",
        "serial",
        "asset_tag",
        "description",
        "comments",
        "custom_fields",
        "tags",
    }
)


def create_rack(
    client: NetBoxRestClient,
    *,
    name: str,
    site_id: int,
    facility_id: str | None = None,
    location_id: int | None = None,
    status: str | None = None,
    role_id: int | None = None,
    tenant_id: int | None = None,
    u_height: int | None = None,
    description: str | None = None,
) -> dict[str, Any]:
    """Create a rack and return the created NetBox object.

    Args:
        client: NetBox API client.
        name: Rack name.
        site_id: ID of the site that owns the rack.
        facility_id: Optional facility identifier.
        location_id: Optional location ID.
        status: Optional NetBox status value.
        role_id: Optional rack role ID.
        tenant_id: Optional tenant ID.
        u_height: Optional rack height in rack units.
        description: Optional description.

    Returns:
        The created rack as returned by NetBox.
    """
    payload: dict[str, Any] = {"name": name, "site": site_id}
    optional = {
        "facility_id": facility_id,
        "location": location_id,
        "status": status,
        "role": role_id,
        "tenant": tenant_id,
        "u_height": u_height,
        "description": description,
    }
    payload.update({key: value for key, value in optional.items() if value is not None})
    return client.create(RACK_ENDPOINT, payload)


def update_rack(
    client: NetBoxRestClient,
    rack_id: int,
    changes: dict[str, Any],
) -> dict[str, Any]:
    """Partially update a rack.

    Args:
        client: NetBox API client.
        rack_id: ID of the rack to update.
        changes: NetBox write fields to change.

    Returns:
        The updated rack as returned by NetBox.

    Raises:
        ValueError: If changes is empty or contains unsupported fields.
    """
    if not changes:
        raise ValueError("changes must not be empty")
    unknown = set(changes) - RACK_WRITABLE_FIELDS
    if unknown:
        raise ValueError(f"Unsupported rack field(s): {', '.join(sorted(unknown))}")
    return client.update(RACK_ENDPOINT, rack_id, changes)


def delete_rack(
    client: NetBoxRestClient,
    rack_id: int,
    confirm: bool = False,
) -> dict[str, Any]:
    """Delete an empty rack.

    Args:
        client: NetBox API client.
        rack_id: ID of the rack to delete.
        confirm: Must be True to allow deletion.

    Returns:
        A summary of the deleted rack.

    Raises:
        ValueError: If confirm is False or the rack still has devices.
    """
    if not confirm:
        raise ValueError("Deleting a rack requires confirm=True")

    rack = client.get(RACK_ENDPOINT, id=rack_id, params={"fields": "id,name"})
    devices = client.get(
        "dcim/devices",
        params={"rack_id": rack_id, "limit": 1, "fields": "id"},
    )
    if devices["count"]:
        raise ValueError(
            f"Rack {rack_id} ({rack['name']}) still has {devices['count']} device(s); "
            "move or remove them first"
        )

    deleted = client.delete(RACK_ENDPOINT, rack_id)
    return {"rack_id": rack_id, "name": rack["name"], "deleted": deleted}


def register_tools(
    mcp: FastMCP,
    get_client: Callable[[], NetBoxRestClient],
) -> None:
    """Register rack tools with the FastMCP server."""

    @mcp.tool(
        annotations={
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        }
    )
    def netbox_create_rack(
        name: str,
        site_id: int,
        facility_id: str | None = None,
        location_id: int | None = None,
        status: str | None = None,
        role_id: int | None = None,
        tenant_id: int | None = None,
        u_height: int | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        """Create a rack in NetBox.

        Args:
            name: Rack name.
            site_id: ID of the owning site. Sent to NetBox as ``site``.
            facility_id: Optional facility identifier.
            location_id: Optional location ID, sent as ``location``.
            status: Optional NetBox status value.
            role_id: Optional rack role ID, sent as ``role``.
            tenant_id: Optional tenant ID, sent as ``tenant``.
            u_height: Optional rack height in rack units.
            description: Optional description.

        Returns:
            The created rack as returned by NetBox.
        """
        return create_rack(
            get_client(),
            name=name,
            site_id=site_id,
            facility_id=facility_id,
            location_id=location_id,
            status=status,
            role_id=role_id,
            tenant_id=tenant_id,
            u_height=u_height,
            description=description,
        )

    @mcp.tool(
        annotations={
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        }
    )
    def netbox_update_rack(
        rack_id: int,
        changes: dict[str, Any],
    ) -> dict[str, Any]:
        """Partially update a rack.

        The ``changes`` keys are NetBox write field names, for example
        ``{"site": 2}`` or ``{"u_height": 45}``. Only supplied fields are changed.

        Args:
            rack_id: ID of the rack to update.
            changes: Non-empty mapping of NetBox write fields to new values.

        Returns:
            The updated rack as returned by NetBox.
        """
        return update_rack(get_client(), rack_id, changes)

    @mcp.tool(
        annotations={
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": True,
            "openWorldHint": True,
        }
    )
    def netbox_delete_rack(
        rack_id: int,
        confirm: bool = False,
    ) -> dict[str, Any]:
        """Delete an empty rack. Requires ``confirm=True``.

        Args:
            rack_id: ID of the rack to delete.
            confirm: Must be True to allow deletion.

        Returns:
            A summary containing the rack ID, name, and delete result.
        """
        return delete_rack(get_client(), rack_id, confirm)
