#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Fetch the status of a Contao website."""

from datetime import timedelta
import json
import logging
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    API_PATH,
    API_VERSION,
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)

type ContaoConfigEntry = ConfigEntry[ContaoCoordinator]


class ContaoError(Exception):
    """The status could not be fetched."""

    reason = "cannot_connect"


class ContaoAuthError(ContaoError):
    """The token was rejected."""

    reason = "invalid_auth"


class ContaoNotFoundError(ContaoError):
    """There is no interface at this address."""

    reason = "not_found"


class ContaoNotConfiguredError(ContaoError):
    """The website has no token configured."""

    reason = "not_configured"


class ContaoVersionError(ContaoError):
    """The bundle speaks another API version."""

    reason = "unsupported_version"


class ContaoMaintenanceError(ContaoError):
    """The whole website is in maintenance mode."""

    reason = "maintenance"


# Part of the maintenance page which Contao answers with
MAINTENANCE_MARKER = "Contao Open Source CMS"


def _as_dict(value: Any) -> dict[str, Any]:
    """Return the value if it is an object, otherwise an empty one."""
    return value if isinstance(value, dict) else {}


def _counted_items(value: Any, field: str) -> dict[str, Any]:
    """Return the items which have a name and a count in the given field."""
    return {
        item_id: item
        for item_id, item in _as_dict(value).items()
        if isinstance(item, dict)
        and isinstance(item.get("name"), str)
        and type(item.get(field)) is int
    }


def _normalize(data: dict[str, Any]) -> dict[str, Any]:
    """Drop everything which does not have the expected format."""
    return {
        **data,
        "maintenance_page": False,
        "member_groups": _counted_items(data.get("member_groups"), "active"),
        "newsletters": _counted_items(data.get("newsletters"), "subscribers"),
        "forms": _counted_items(data.get("forms"), "submissions"),
        "counters": _counted_items(data.get("counters"), "count"),
        "system": {
            name: block
            for name, block in _as_dict(data.get("system")).items()
            if isinstance(block, dict)
        },
    }


async def async_fetch_status(
    hass: HomeAssistant, url: str, token: str
) -> dict[str, Any]:
    """Return the status document of a Contao website."""
    session = async_get_clientsession(hass)

    try:
        async with session.get(
            f"{url}{API_PATH}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=ClientTimeout(total=REQUEST_TIMEOUT),
            # A redirect must not carry the token to another address
            allow_redirects=False,
        ) as response:
            status = response.status
            body = await response.text(errors="replace")
    except (ClientError, TimeoutError, ValueError) as err:
        raise ContaoError(str(err)) from err

    try:
        data = json.loads(body)
    except ValueError:
        data = None

    if status == 503 and MAINTENANCE_MARKER in body:
        raise ContaoMaintenanceError

    if status == 401:
        raise ContaoAuthError

    if status == 404:
        if isinstance(data, dict) and data.get("error") == "not_configured":
            raise ContaoNotConfiguredError
        raise ContaoNotFoundError

    if status != 200 or not isinstance(data, dict) or "api_version" not in data:
        raise ContaoError(f"Unexpected response (HTTP {status})")

    if data["api_version"] != API_VERSION:
        raise ContaoVersionError

    if not isinstance(data.get("instance_id"), str) or not data["instance_id"]:
        raise ContaoError("Incomplete response")

    return _normalize(data)


class ContaoCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll one Contao website."""

    config_entry: ContaoConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: ContaoConfigEntry) -> None:
        """Initialize the coordinator."""
        minutes = config_entry.options.get(
            CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL
        )

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=minutes),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch the current data."""
        try:
            return await async_fetch_status(
                self.hass,
                self.config_entry.data[CONF_URL],
                self.config_entry.data[CONF_TOKEN],
            )
        except ContaoAuthError as err:
            # Starts the dialog asking for a new token
            raise ConfigEntryAuthFailed from err
        except ContaoMaintenanceError:
            # No values, but the maintenance sensor has to stay available
            return {**_normalize({}), "maintenance_page": True}
        except ContaoError as err:
            raise UpdateFailed(f"{err.reason} {err}".strip()) from err
