"""Duco Ventilation Integration for Home Assistant."""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp
import async_timeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR, Platform.SELECT, Platform.BUTTON, Platform.NUMBER]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Duco Ventilation from a config entry."""
    host = entry.data[CONF_HOST]
    session = async_get_clientsession(hass)
    api = DucoAPI(host, session)

    coordinator = DucoDataUpdateCoordinator(hass, api)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


class DucoAPI:
    """Handle all communication with the Duco Communication Print."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        self.host = host
        self._session = session
        self.base_url = f"http://{host}"

    async def get_node_list(self) -> list[int]:
        """Fetch list of all nodes."""
        async with async_timeout.timeout(10):
            resp = await self._session.get(f"{self.base_url}/nodelist")
            resp.raise_for_status()
            data = await resp.json(content_type=None)
            return data.get("nodelist", [])

    async def get_node_info(self, node: int) -> dict:
        """Fetch info for a specific node."""
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodeinfoget", params={"node": node}
            )
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def get_board_info(self) -> dict:
        """Fetch board/system info."""
        async with async_timeout.timeout(10):
            resp = await self._session.get(f"{self.base_url}/board_info")
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def get_node_config(self, node: int) -> dict:
        """Fetch editable config for a node (with Val/Min/Max/Inc per parameter)."""
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodeconfigget", params={"node": node}
            )
            resp.raise_for_status()
            return await resp.json(content_type=None)

    async def set_node_config(self, node: int, para: str, value) -> bool:
        """Set a config parameter for a node.
        
        Endpoint: GET /nodeconfigset?node={id}&para={key}&value={val}
        Returns "SUCCESS" or error string.
        """
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodeconfigset",
                params={"node": node, "para": para, "value": value},
            )
            text = await resp.text()
            return text.strip() == "SUCCESS"

    async def set_node_oper_state(self, node: int, state: str) -> bool:
        """Set the operation state for a node.
        
        Valid states: AUTO, AUT1, AUT2, AUT3, MAN1, MAN2, MAN3,
                      EMPT, CNT1, CNT2, CNT3, MAN1x2, MAN2x2, MAN3x2,
                      MAN1x3, MAN2x3, MAN3x3
        Endpoint: GET /nodesetoperstate?node={id}&value={state}
        """
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodesetoperstate",
                params={"node": node, "value": state},
            )
            text = await resp.text()
            return text.strip() == "SUCCESS"

    async def set_node_overrule(self, node: int, value: int) -> bool:
        """Set an overrule (boost) value for a node.
        
        Value: 0-100 (%), 255 = no overrule (auto).
        Endpoint: GET /nodesetoverrule?node={id}&value={val}
        """
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodesetoverrule",
                params={"node": node, "value": value},
            )
            text = await resp.text()
            return text.strip() == "SUCCESS"

    async def reset_node(self, node: int) -> bool:
        """Request a device reset for a node.
        
        Endpoint: GET /nodereset?node={id}
        """
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodereset", params={"node": node}
            )
            text = await resp.text()
            return text.strip() == "SUCCESS"

    async def load_node_defaults(self, node: int) -> bool:
        """Load data defaults for a node.
        
        Endpoint: GET /nodeloaddefaults?node={id}
        """
        async with async_timeout.timeout(10):
            resp = await self._session.get(
                f"{self.base_url}/nodeloaddefaults", params={"node": node}
            )
            text = await resp.text()
            return text.strip() == "SUCCESS"

    async def board_reset(self) -> None:
        """Reboot the Duco Communication Print."""
        async with async_timeout.timeout(10):
            await self._session.get(f"{self.base_url}/boardreset")

    async def fetch_all(self) -> dict:
        """Fetch all node data plus board info."""
        result = {"nodes": {}, "board": {}}
        try:
            node_list = await self.get_node_list()
        except Exception as err:
            raise UpdateFailed(f"Cannot fetch node list: {err}") from err

        for node_id in node_list:
            try:
                result["nodes"][node_id] = await self.get_node_info(node_id)
            except Exception as err:
                _LOGGER.warning("Failed to fetch node %s: %s", node_id, err)

        try:
            result["board"] = await self.get_board_info()
        except Exception as err:
            _LOGGER.warning("Failed to fetch board info: %s", err)

        return result


class DucoDataUpdateCoordinator(DataUpdateCoordinator):
    """Coordinator to manage fetching Duco data."""

    def __init__(self, hass: HomeAssistant, api: DucoAPI) -> None:
        self.api = api
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL),
        )

    async def _async_update_data(self) -> dict:
        """Fetch data from Duco API."""
        try:
            return await self.api.fetch_all()
        except UpdateFailed:
            raise
        except Exception as err:
            raise UpdateFailed(f"Error communicating with Duco: {err}") from err
