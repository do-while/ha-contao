#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Sensors of the Contao integration."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ContaoConfigEntry, ContaoCoordinator

# The coordinator does all requests
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ContaoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create one sensor per shared member group."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def async_add_new_groups() -> None:
        """Add sensors for groups which have not been seen yet."""
        new = coordinator.data["member_groups"].keys() - known

        if new:
            known.update(new)
            async_add_entities(
                ContaoMemberGroupSensor(coordinator, group_id) for group_id in new
            )

    async_add_new_groups()
    entry.async_on_unload(coordinator.async_add_listener(async_add_new_groups))


class ContaoMemberGroupSensor(CoordinatorEntity[ContaoCoordinator], SensorEntity):
    """Number of active members of a member group."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:account-group"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ContaoCoordinator, group_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        entry = coordinator.config_entry

        self._group_id = group_id
        self._attr_name = coordinator.data["member_groups"][group_id]["name"]
        self._attr_unique_id = f"{entry.unique_id}_member_group_{group_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name=entry.title,
            manufacturer="Contao",
            sw_version=coordinator.data.get("contao_version"),
            configuration_url=f"{entry.data[CONF_URL]}/contao",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        """Return False if the group is no longer shared."""
        return super().available and self._group_id in self.coordinator.data["member_groups"]

    @property
    def native_value(self) -> int | None:
        """Return the number of active members."""
        group = self.coordinator.data["member_groups"].get(self._group_id)

        return group["active"] if group else None
