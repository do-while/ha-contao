#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""The Contao integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import ContaoConfigEntry, ContaoCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ContaoConfigEntry) -> bool:
    """Set up one Contao website."""
    coordinator = ContaoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ContaoConfigEntry) -> bool:
    """Unload one Contao website."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
