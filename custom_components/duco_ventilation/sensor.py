"""Sensor platform for Duco Ventilation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONCENTRATION_PARTS_PER_MILLION,
    PERCENTAGE,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DucoDataUpdateCoordinator
from .const import DOMAIN
from .entity import DucoNodeEntity


@dataclass
class DucoSensorEntityDescription(SensorEntityDescription):
    """Describe a Duco sensor."""
    json_key: str = ""
    # Which devtypes support this sensor (None = all)
    supported_devtypes: list[str] | None = None


SENSOR_DESCRIPTIONS: list[DucoSensorEntityDescription] = [
    DucoSensorEntityDescription(
        key="temperature",
        json_key="temp",
        name="Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        icon="mdi:thermometer",
    ),
    DucoSensorEntityDescription(
        key="co2",
        json_key="co2",
        name="CO2",
        device_class=SensorDeviceClass.CO2,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        icon="mdi:molecule-co2",
        supported_devtypes=["VLVCO2", "UCCO2", "BOX"],
    ),
    DucoSensorEntityDescription(
        key="humidity",
        json_key="rh",
        name="Humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:water-percent",
        supported_devtypes=["VLVRH", "UCRH", "BOX"],
    ),
    DucoSensorEntityDescription(
        key="ventilation_actual",
        json_key="actl",
        name="Ventilation Actual",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:fan",
    ),
    DucoSensorEntityDescription(
        key="ventilation_target",
        json_key="trgt",
        name="Ventilation Target",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:fan-auto",
    ),
    DucoSensorEntityDescription(
        key="state",
        json_key="state",
        name="State",
        icon="mdi:state-machine",
    ),
    DucoSensorEntityDescription(
        key="mode",
        json_key="mode",
        name="Mode",
        icon="mdi:cog",
    ),
    DucoSensorEntityDescription(
        key="error",
        json_key="error",
        name="Error",
        icon="mdi:alert-circle",
    ),
    DucoSensorEntityDescription(
        key="swversion",
        json_key="swversion",
        name="Firmware Version",
        icon="mdi:chip",
        entity_registry_enabled_default=False,
    ),
    DucoSensorEntityDescription(
        key="serialnb",
        json_key="serialnb",
        name="Serial Number",
        icon="mdi:barcode",
        entity_registry_enabled_default=False,
    ),
]

# Board-level sensors (node=1 / BOX only)
BOARD_SENSOR_DESCRIPTIONS: list[DucoSensorEntityDescription] = [
    DucoSensorEntityDescription(
        key="board_ip",
        json_key="ip",
        name="IP Address",
        icon="mdi:ip-network",
        entity_registry_enabled_default=False,
    ),
    DucoSensorEntityDescription(
        key="board_mac",
        json_key="mac",
        name="MAC Address",
        icon="mdi:network",
        entity_registry_enabled_default=False,
    ),
    DucoSensorEntityDescription(
        key="board_uptime",
        json_key="uptime",
        name="Uptime (seconds)",
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement="s",
        icon="mdi:timer",
        entity_registry_enabled_default=False,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Duco sensors."""
    coordinator: DucoDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SensorEntity] = []

    for node_id, node_data in coordinator.data["nodes"].items():
        devtype = node_data.get("devtype", "")
        location = node_data.get("location", f"Node {node_id}")

        for desc in SENSOR_DESCRIPTIONS:
            # Skip if sensor not relevant for this devtype
            if desc.supported_devtypes and devtype not in desc.supported_devtypes:
                continue
            # Skip if the key doesn't exist in this node's data
            if desc.json_key not in node_data:
                continue
            # Skip temp=0 on BOX node (BOX doesn't have temp sensor)
            if desc.json_key == "temp" and devtype == "BOX":
                continue

            entities.append(
                DucoNodeSensor(coordinator, node_id, desc, location)
            )

    # Board-level sensors
    if coordinator.data.get("board"):
        for desc in BOARD_SENSOR_DESCRIPTIONS:
            if desc.json_key in coordinator.data["board"]:
                entities.append(DucoBoardSensor(coordinator, desc))

    async_add_entities(entities)


class DucoNodeSensor(DucoNodeEntity, SensorEntity):
    """Sensor for a Duco node value."""

    entity_description: DucoSensorEntityDescription

    def __init__(
        self,
        coordinator: DucoDataUpdateCoordinator,
        node_id: int,
        description: DucoSensorEntityDescription,
        location: str,
    ) -> None:
        super().__init__(coordinator, node_id, location)
        self.entity_description = description
        self._attr_unique_id = f"duco_{node_id}_{description.key}"
        self._attr_name = f"{location} {description.name}"

    @property
    def native_value(self) -> Any:
        node_data = self.coordinator.data["nodes"].get(self._node_id, {})
        val = node_data.get(self.entity_description.json_key)
        # Return None for zero temp on non-BOX nodes only if truly missing
        if val is None:
            return None
        return val


class DucoBoardSensor(CoordinatorEntity, SensorEntity):
    """Sensor for board-level data."""

    entity_description: DucoSensorEntityDescription

    def __init__(
        self,
        coordinator: DucoDataUpdateCoordinator,
        description: DucoSensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"duco_board_{description.key}"
        self._attr_name = f"DucoBox {description.name}"

    @property
    def native_value(self) -> Any:
        return self.coordinator.data.get("board", {}).get(
            self.entity_description.json_key
        )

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
