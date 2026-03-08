"""Select platform for Duco Ventilation mode control."""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DucoDataUpdateCoordinator
from .const import DOMAIN, OPER_STATES
from .entity import DucoNodeEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Duco mode selects."""
    coordinator: DucoDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities = []
    for node_id, node_data in coordinator.data["nodes"].items():
        # All nodes with a mode field get a mode selector
        if "mode" in node_data:
            location = node_data.get("location", f"Node {node_id}")
            entities.append(DucoModeSelect(coordinator, node_id, location))

    async_add_entities(entities)


class DucoModeSelect(DucoNodeEntity, SelectEntity):
    """Select entity to control ventilation mode for a node."""

    _attr_options = OPER_STATES
    _attr_icon = "mdi:fan-auto"

    def __init__(
        self,
        coordinator: DucoDataUpdateCoordinator,
        node_id: int,
        location: str,
    ) -> None:
        super().__init__(coordinator, node_id, location)
        self._attr_unique_id = f"duco_{node_id}_mode_select"
        self._attr_name = f"{location} Ventilation Mode"

    @property
    def current_option(self) -> str | None:
        return self.node_data.get("mode")

    async def async_select_option(self, option: str) -> None:
        """Change the operation state."""
        success = await self.coordinator.api.set_node_oper_state(self._node_id, option)
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.error("Failed to set oper state %s on node %s", option, self._node_id)
