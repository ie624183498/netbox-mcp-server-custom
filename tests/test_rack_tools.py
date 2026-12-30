"""Tests for rack tools."""

from unittest.mock import Mock

import pytest

from netbox_mcp_server.tools.racks import create_rack, delete_rack, update_rack


def test_create_rack_maps_site_id_to_site():
    client = Mock()
    client.create.return_value = {"id": 7, "name": "rack-01"}

    result = create_rack(client, name="rack-01", site_id=3, facility_id="F1")

    client.create.assert_called_once_with(
        "dcim/racks",
        {"name": "rack-01", "site": 3, "facility_id": "F1"},
    )
    assert result["id"] == 7


@pytest.mark.parametrize("changes", [{}, {"site_id": 2}])
def test_update_rack_rejects_invalid_changes(changes):
    client = Mock()

    with pytest.raises(ValueError, match=r"changes must not be empty|Unsupported rack field"):
        update_rack(client, 7, changes)

    client.update.assert_not_called()


def test_delete_rack_blocks_non_empty_rack():
    client = Mock()
    client.get.side_effect = [
        {"id": 7, "name": "rack-01"},
        {"count": 2, "results": [{"id": 1}]},
    ]

    with pytest.raises(ValueError, match="still has 2 device"):
        delete_rack(client, 7, confirm=True)

    client.delete.assert_not_called()
