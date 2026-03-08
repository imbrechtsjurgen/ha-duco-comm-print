"""Button platform for Duco Ventilation."""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DucoDataUpdateCoordinator
from .const import DOMAIN
from .entity import DucoNodeEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Duco buttons."""
    coordinator: DucoDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[ButtonEntity] = []
    entities.append(DucoBoardResetButton(coordinator))

    for node_id, node_data in coordinator.data["nodes"].items():
        location = node_data.get("location", f"Node {node_id}")
        # Boost: set overrule to 100%
        entities.append(DucoBoostButton(coordinator, node_id, location))
        # Clear overrule: set overrule to 255 (auto) + state to AUTO
        entities.append(DucoClearOverruleButton(coordinator, node_id, location))
        # Node reset button (not for the main BOX)
        if node_data.get("devtype") != "BOX":
            entities.append(DucoNodeResetButton(coordinator, node_id, location))

    async_add_entities(entities)


class DucoBoardResetButton(CoordinatorEntity, ButtonEntity):
    """Reboot the Duco Communication Print."""

    _attr_unique_id = "duco_board_reset"
    _attr_name = "DucoBox Reboot"
    _attr_icon = "mdi:restart"

    def __init__(self, coordinator: DucoDataUpdateCoordinator) -> None:
        super().__init__(coordinator)

    async def async_press(self) -> None:
        _LOGGER.warning("Rebooting DucoBox Communication Print")
        await self.coordinator.api.board_reset()

    @property
    def device_info(self):
        board = self.coordinator.data.get("board", {})
        return {
            "identifiers": {(DOMAIN, "board")},
            "name": "DucoBox Communication Print",
            "manufacturer": "Duco",
            "model": "Communication Print",
            "sw_version": board.get("swversion"),
        }


class DucoBoostButton(DucoNodeEntity, ButtonEntity):
    """Set node to 100% overrule (boost) for 15 minutes via nodesetoperstate + nodesetoverrule."""

    _attr_icon = "mdi:fan-speed-3"

    def __init__(self, coordinator, node_id, location):
        super().__init__(coordinator, node_id, location)
        self._attr_unique_id = f"duco_{node_id}_boost"
        self._attr_name = f"{location} Boost"

    async def async_press(self) -> None:
        """Boost: set overrule to 100% and state to MAN3."""
        ok1 = await self.coordinator.api.set_node_overrule(self._node_id, 100)
        ok2 = await self.coordinator.api.set_node_oper_state(self._node_id, "MAN3")
        if ok1 and ok2:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.error("Boost failed on node %s (ovrl=%s, state=%s)", self._node_id, ok1, ok2)


class DucoClearOverruleButton(DucoNodeEntity, ButtonEntity):
    """Clear any manual overrule and return node to AUTO."""

    _attr_icon = "mdi:fan-auto"

    def __init__(self, coordinator, node_id, location):
        super().__init__(coordinator, node_id, location)
        self._attr_unique_id = f"duco_{node_id}_clear_overrule"
        self._attr_name = f"{location} Clear Overrule"

    async def async_press(self) -> None:
        """Clear overrule (255 = auto) and set state to AUTO."""
        ok1 = await self.coordinator.api.set_node_overrule(self._node_id, 255)
        ok2 = await self.coordinator.api.set_node_oper_state(self._node_id, "AUTO")
        if ok1 and ok2:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.error("Clear overrule failed on node %s", self._node_id)


class DucoNodeResetButton(DucoNodeEntity, ButtonEntity):
    """Request a device reset for a node via /nodereset."""

    _attr_icon = "mdi:restore"
    _attr_entity_registry_enabled_default = False  # Hidden by default, advanced use

    def __init__(self, coordinator, node_id, location):
        super().__init__(coordinator, node_id, location)
        self._attr_unique_id = f"duco_{node_id}_node_reset"
        self._attr_name = f"{location} Node Reset"

    async def async_press(self) -> None:
        success = await self.coordinator.api.reset_node(self._node_id)
        if not success:
            _LOGGER.error("Node reset failed for node %s", self._node_id)
