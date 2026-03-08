"""Number platform for Duco Ventilation overrule control."""
from __future__ import annotations

import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DucoDataUpdateCoordinator
from .const import DOMAIN
from .entity import DucoNodeEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Duco number controls."""
    coordinator: DucoDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities = []
    for node_id, node_data in coordinator.data["nodes"].items():
        location = node_data.get("location", f"Node {node_id}")
        if "ovrl" in node_data:
            entities.append(DucoOverruleNumber(coordinator, node_id, location))

    async_add_entities(entities)


class DucoOverruleNumber(DucoNodeEntity, NumberEntity):
    """Number to set ventilation overrule for a node.

    Endpoint: GET /nodesetoverrule?node={id}&value={val}
    Value 0-100 = manual override %, 255 = auto (no override).
    In HA we expose 0 = clear (sends 255), 1-100 = active override %.
    """

    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:fan-plus"

    def __init__(self, coordinator, node_id, location):
        super().__init__(coordinator, node_id, location)
        self._attr_unique_id = f"duco_{node_id}_overrule"
        self._attr_name = f"{location} Overrule"

    @property
    def native_value(self):
        val = self.node_data.get("ovrl")
        if val is None:
            return None
        return 0 if val == 255 else val

    async def async_set_native_value(self, value: float) -> None:
        """Set overrule. 0 disables (sends 255), 1-100 sets override %."""
        send_value = 255 if int(value) == 0 else int(value)
        success = await self.coordinator.api.set_node_overrule(self._node_id, send_value)
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.error("Failed to set overrule %s on node %s", send_value, self._node_id)
