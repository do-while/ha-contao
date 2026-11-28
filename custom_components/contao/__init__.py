#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""The Contao integration."""

import logging

from homeassistant.const import CONF_URL, Platform
from homeassistant.core import HomeAssistant

from .const import CONF_WRITE_TOKEN, MIN_VALIDITY
from .coordinator import ContaoConfigEntry, ContaoCoordinator, ContaoError
from .sender import ContaoSender, async_send_states

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ContaoConfigEntry) -> bool:
    """Set up one Contao website."""
    coordinator = ContaoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Does nothing unless a write token is configured
    ContaoSender(hass, entry).async_start()

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ContaoConfigEntry) -> bool:
    """Unload one Contao website."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ContaoConfigEntry) -> None:
    """Remove the published values when a website is removed."""
    if token := entry.options.get(CONF_WRITE_TOKEN):
        try:
            await async_send_states(
                hass, entry.data[CONF_URL], token, MIN_VALIDITY, [], []
            )
        except ContaoError as err:
            _LOGGER.warning(
                "Values could not be removed from %s, delete them in the back end: %s",
                entry.title,
                err.reason,
            )
