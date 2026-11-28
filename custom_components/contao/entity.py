#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Base entity of the Contao integration."""

from homeassistant.const import CONF_URL
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MAX_TEXT
from .coordinator import ContaoCoordinator


class ContaoEntity(CoordinatorEntity[ContaoCoordinator]):
    """Entity which belongs to one Contao website."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ContaoCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry

        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name=entry.title,
            manufacturer="Contao",
            configuration_url=f"{entry.data[CONF_URL]}/contao",
            entry_type=DeviceEntryType.SERVICE,
        )

        # Unknown while the website is in maintenance mode
        if version := coordinator.data.get("contao_version"):
            self._attr_device_info["sw_version"] = str(version)[:MAX_TEXT]
