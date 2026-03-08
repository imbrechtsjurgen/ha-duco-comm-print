"""Base entity for Duco Ventilation."""
from __future__ import annotations

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DucoDataUpdateCoordinator
from .const import DOMAIN


class DucoNodeEntity(CoordinatorEntity):
    """Base class for Duco node entities."""

    def __init__(
        self,
        coordinator: DucoDataUpdateCoordinator,
        node_id: int,
        location: str,
    ) -> None:
        super().__init__(coordinator)
        self._node_id = node_id
        self._location = location

    @property
    def node_data(self) -> dict:
        return self.coordinator.data["nodes"].get(self._node_id, {})

    @property
    def device_info(self):
        node = self.node_data
        devtype = node.get("devtype", "Unknown")
        serial = node.get("serialnb", f"node_{self._node_id}")
        swversion = node.get("swversion")

        # Device type friendly name
        devtype_names = {
            "BOX": "DucoBox Focus",
            "VLVCO2": "CO2 Valve",
            "VLVRH": "Humidity Valve",
            "VLVBSC": "Basic Valve",
            "UCCO2": "CO2 Unit Controller",
            "UCRH": "Humidity Unit Controller",
            "UCBSC": "Basic Unit Controller",
            "SENSOR": "Sensor Node",
        }
        model = devtype_names.get(devtype, devtype)

        return {
            "identifiers": {(DOMAIN, serial)},
            "name": self._location,
            "manufacturer": "Duco",
            "model": model,
            "sw_version": swversion,
            "via_device": (DOMAIN, "board") if self._node_id != 1 else None,
        }
