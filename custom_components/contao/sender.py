#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Send selected states to a Contao website."""

import asyncio
from datetime import datetime, timedelta
import logging
import time
from typing import Any

from aiohttp import ClientError, ClientTimeout

from homeassistant.const import CONF_URL
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)

from .const import (
    CONF_ENTITIES,
    CONF_UPDATE_INTERVAL,
    CONF_WRITE_TOKEN,
    DEFAULT_UPDATE_INTERVAL,
    MIN_VALIDITY,
    REQUEST_TIMEOUT,
    SEND_CHUNK,
    SEND_COLLECT,
    SEND_DOMAINS,
    SEND_PAUSE,
    STATES_PATH,
)
from .coordinator import (
    MAINTENANCE_MARKER,
    ContaoAuthError,
    ContaoConfigEntry,
    ContaoError,
    ContaoMaintenanceError,
    ContaoNotConfiguredError,
    ContaoNotFoundError,
    async_read_body,
)

_LOGGER = logging.getLogger(__name__)


async def async_send_states(
    hass: HomeAssistant,
    url: str,
    token: str,
    valid_for: int,
    states: list[dict[str, Any]],
    selection: list[str] | None = None,
) -> None:
    """Send states to a website.

    With a selection, the website deletes all other values. Without one, an
    empty list of states only checks the token.
    """
    session = async_get_clientsession(hass)
    payload: dict[str, Any] = {"valid_for": valid_for, "states": states}

    if selection is not None:
        payload["selection"] = selection

    try:
        async with session.post(
            f"{url}{STATES_PATH}",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
            timeout=ClientTimeout(total=REQUEST_TIMEOUT),
            # A redirect must not carry the token to another address
            allow_redirects=False,
        ) as response:
            status = response.status
            body = await async_read_body(response)
    except (ClientError, TimeoutError, ValueError) as err:
        raise ContaoError(str(err)) from err

    if status == 200:
        return

    if status == 401:
        raise ContaoAuthError

    if status == 404:
        if "not_configured" in body:
            raise ContaoNotConfiguredError
        raise ContaoNotFoundError

    if status == 503 and MAINTENANCE_MARKER in body:
        raise ContaoMaintenanceError

    raise ContaoError(f"Unexpected response (HTTP {status})")


def _record(state: State) -> dict[str, Any]:
    """Return what is transferred of a state. Other attributes stay here."""
    record = {
        "entity_id": state.entity_id,
        "name": state.name,
        "state": state.state,
        "changed": state.last_changed.isoformat(),
    }

    for key, attribute in (
        ("unit", "unit_of_measurement"),
        ("device_class", "device_class"),
    ):
        if value := state.attributes.get(attribute):
            record[key] = str(value)

    return record


class ContaoSender:
    """Send changes of the selected entities and regularly all of them."""

    def __init__(self, hass: HomeAssistant, entry: ContaoConfigEntry) -> None:
        """Initialize the sender."""
        self.hass = hass
        self.entry = entry
        self.token: str = entry.options.get(CONF_WRITE_TOKEN, "")
        self.entities: list[str] = [
            entity_id
            for entity_id in entry.options.get(CONF_ENTITIES, [])
            if entity_id.split(".")[0] in SEND_DOMAINS
        ]
        self.interval = timedelta(
            minutes=entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
        )

        self._pending: set[str] = set()
        self._timer: CALLBACK_TYPE | None = None
        self._last_sent = float("-inf")
        self._lock = asyncio.Lock()
        self._failed = False

    @callback
    def async_start(self) -> None:
        """Start sending, if a token is configured.

        Without any selected entity the website is told to delete all values.
        """
        if not self.token:
            return

        if self.entities:
            self.entry.async_on_unload(
                async_track_state_change_event(
                    self.hass, self.entities, self._async_state_changed
                )
            )
        self.entry.async_on_unload(
            async_track_time_interval(self.hass, self._async_send_all, self.interval)
        )
        self.entry.async_on_unload(self._async_cancel_timer)
        self.entry.async_create_background_task(
            self.hass, self._async_send_all(), "contao_send_states"
        )

    @callback
    def _async_state_changed(self, event: Event) -> None:
        """Remember a change and plan its transmission."""
        self._pending.add(event.data["entity_id"])

        if self._timer is None:
            pause = SEND_PAUSE - (time.monotonic() - self._last_sent)
            self._timer = async_call_later(
                self.hass, max(SEND_COLLECT, pause), self._async_send_pending
            )

    @callback
    def _async_cancel_timer(self) -> None:
        """Forget a planned transmission."""
        if self._timer is not None:
            self._timer()
            self._timer = None

    async def _async_send_pending(self, now: datetime) -> None:
        """Send the changes collected so far."""
        self._timer = None
        self._last_sent = time.monotonic()
        entity_ids, self._pending = self._pending, set()

        await self._async_send(sorted(entity_ids))

    async def _async_send_all(self, now: datetime | None = None) -> None:
        """Send all selected entities, so that no value becomes outdated.

        The selection goes along, so that the website drops everything else.
        """
        await self._async_send(self.entities, self.entities)

    async def _async_send(
        self, entity_ids: list[str], selection: list[str] | None = None
    ) -> None:
        """Send the current states of the given entities."""
        valid_for = max(MIN_VALIDITY, int(self.interval.total_seconds()) * 3)

        # One after the other, so that an old value never overtakes a new one
        async with self._lock:
            records = [
                _record(state)
                for entity_id in entity_ids
                if (state := self.hass.states.get(entity_id)) is not None
            ]

            if not records and selection is None:
                return

            try:
                # At least one request, which carries the selection
                for start in range(0, max(len(records), 1), SEND_CHUNK):
                    await async_send_states(
                        self.hass,
                        self.entry.data[CONF_URL],
                        self.token,
                        valid_for,
                        records[start : start + SEND_CHUNK],
                        selection if start == 0 else None,
                    )
            except ContaoError as err:
                # Logged once only, the next transmission tries again
                if not self._failed:
                    _LOGGER.warning(
                        "Sending to %s failed: %s %s",
                        self.entry.title,
                        err.reason,
                        err,
                    )
                self._failed = True
                return

            if self._failed:
                _LOGGER.info("Sending to %s works again", self.entry.title)
                self._failed = False
