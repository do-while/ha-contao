#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Binary sensors of the Contao integration."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ContaoConfigEntry, ContaoCoordinator
from .entity import ContaoEntity

# The coordinator does all requests
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ContaoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the maintenance sensor."""
    async_add_entities([ContaoMaintenanceSensor(entry.runtime_data)])


class ContaoMaintenanceSensor(ContaoEntity, BinarySensorEntity):
    """On while the website is in maintenance mode.

    The maintenance mode of the whole installation is always detected, the one
    of a website root only if the Contao status is shared.
    """

    _attr_icon = "mdi:wrench"
    _attr_translation_key = "maintenance"

    def __init__(self, coordinator: ContaoCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "maintenance")

    @property
    def is_on(self) -> bool:
        """Return True if one of the maintenance modes is active."""
        data = self.coordinator.data

        return (
            data["maintenance_page"]
            or data["system"].get("contao", {}).get("maintenance") is True
        )
