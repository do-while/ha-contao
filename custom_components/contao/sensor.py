#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Sensors of the Contao integration."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
import math
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfInformation
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MAX_COUNT, MAX_ENTITIES, MAX_TEXT
from .coordinator import ContaoConfigEntry, ContaoCoordinator
from .entity import ContaoEntity

# The coordinator does all requests
PARALLEL_UPDATES = 0


def _text(value: Any) -> str | None:
    """Return a non-empty text, shortened to the maximum length of a state."""
    return value[:MAX_TEXT] if isinstance(value, str) and value else None


def _count(value: Any) -> int | None:
    """Return a whole number which is not negative and not absurdly large."""
    return value if type(value) is int and 0 <= value <= MAX_COUNT else None


def _number(value: Any) -> float | None:
    """Return a finite number of a reasonable size."""
    if type(value) not in (int, float) or not -MAX_COUNT <= value <= MAX_COUNT:
        return None

    # Rules out "NaN", which passes every comparison as False
    return value if math.isfinite(value) else None


def _timestamp(value: Any) -> datetime | None:
    """Return a point in time including its time zone."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None

    return parsed if parsed.tzinfo else None


@dataclass(frozen=True, kw_only=True)
class ContaoSensorDescription(SensorEntityDescription):
    """Where a value is found in the system status and how it is checked."""

    block: str
    field: str
    convert: Callable[[Any], Any]


def _version(key: str, field: str, icon: str) -> ContaoSensorDescription:
    """Describe a version number."""
    return ContaoSensorDescription(
        key=key,
        translation_key=key,
        block="versions",
        field=field,
        convert=_text,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon=icon,
    )


def _measurement(
    key: str, block: str, field: str, icon: str, **kwargs: Any
) -> ContaoSensorDescription:
    """Describe a value which changes over time."""
    return ContaoSensorDescription(
        key=key,
        translation_key=key,
        block=block,
        field=field,
        state_class=SensorStateClass.MEASUREMENT,
        icon=icon,
        **{"convert": _count, **kwargs},
    )


SYSTEM_SENSORS: tuple[ContaoSensorDescription, ...] = (
    _version("php_version", "php", "mdi:language-php"),
    _version("database_version", "database", "mdi:database-cog"),
    _version("contao_version", "contao", "mdi:web"),
    ContaoSensorDescription(
        key="last_cron",
        translation_key="last_cron",
        block="contao",
        field="last_cron",
        convert=_timestamp,
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:clock-check-outline",
    ),
    _measurement(
        "unpublished_comments",
        "contao",
        "unpublished_comments",
        "mdi:comment-alert-outline",
    ),
    _measurement(
        "database_size",
        "database",
        "size_bytes",
        "mdi:database",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.MEGABYTES,
        suggested_display_precision=1,
    ),
    _measurement(
        "database_connections",
        "database",
        "connections",
        "mdi:database-arrow-right",
    ),
    _measurement(
        "database_max_connections",
        "database",
        "max_connections",
        "mdi:database-lock",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    _measurement(
        "database_running_queries",
        "database",
        "running_queries",
        "mdi:database-search",
    ),
    *(
        _measurement(
            key,
            "server",
            key,
            "mdi:gauge",
            convert=_number,
            suggested_display_precision=2,
        )
        for key in ("load_1", "load_5", "load_15")
    ),
)


def _system_value(data: dict[str, Any], description: ContaoSensorDescription) -> Any:
    """Return the checked value, or None if it is not available."""
    block = data["system"].get(description.block, {})

    return description.convert(block.get(description.field))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ContaoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create sensors for all values which the website provides."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def async_add_new_sensors() -> None:
        """Add sensors for values which have not been seen yet."""
        new: list[SensorEntity] = []

        for sensor_class in (
            ContaoMemberGroupSensor,
            ContaoNewsletterSensor,
            ContaoFormSubmissionsSensor,
            ContaoCounterSensor,
        ):
            for item_id in coordinator.data[sensor_class.section]:
                key = f"{sensor_class.prefix}_{item_id}"

                if key not in known:
                    known.add(key)
                    new.append(sensor_class(coordinator, item_id))

        # Only for forms which have received something
        for item_id, form in coordinator.data["forms"].items():
            key = f"form_last_submission_{item_id}"

            if key not in known and _timestamp(form.get("last_submission")):
                known.add(key)
                new.append(ContaoLastSubmissionSensor(coordinator, item_id))

        for description in SYSTEM_SENSORS:
            if (
                description.key not in known
                and _system_value(coordinator.data, description) is not None
            ):
                known.add(description.key)
                new.append(ContaoSystemSensor(coordinator, description))

        # A website which keeps inventing new entries must not flood Home Assistant
        free = MAX_ENTITIES - (len(known) - len(new))

        if new and free > 0:
            async_add_entities(new[:free])

    async_add_new_sensors()
    entry.async_on_unload(coordinator.async_add_listener(async_add_new_sensors))


class ContaoCountSensor(ContaoEntity, SensorEntity):
    """Count of one item, for example the members of a group."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    section: str  # Part of the data which lists the items
    field: str  # Field of an item which holds the count
    prefix: str  # Start of the unique ID

    def __init__(self, coordinator: ContaoCoordinator, item_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"{self.prefix}_{item_id}")

        self._item_id = item_id

    @property
    def available(self) -> bool:
        """Return False if the item is not provided."""
        return super().available and self.native_value is not None

    @property
    def native_value(self) -> int | None:
        """Return the count."""
        item = self.coordinator.data[self.section].get(self._item_id)

        return item[self.field] if item else None


class ContaoMemberGroupSensor(ContaoCountSensor):
    """Number of active members of a member group."""

    _attr_icon = "mdi:account-group"
    _attr_translation_key = "member_group"

    section = "member_groups"
    field = "active"
    prefix = "member_group"

    def __init__(self, coordinator: ContaoCoordinator, item_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, item_id)

        self._attr_translation_placeholders = {
            "group": coordinator.data[self.section][item_id]["name"]
        }


class ContaoNewsletterSensor(ContaoCountSensor):
    """Number of active subscribers of a newsletter channel."""

    _attr_icon = "mdi:email-newsletter"
    _attr_translation_key = "newsletter"

    section = "newsletters"
    field = "subscribers"
    prefix = "newsletter"

    def __init__(self, coordinator: ContaoCoordinator, item_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, item_id)

        self._attr_translation_placeholders = {
            "channel": coordinator.data[self.section][item_id]["name"]
        }


class ContaoFormSubmissionsSensor(ContaoCountSensor):
    """Number of submissions of a form."""

    _attr_icon = "mdi:form-select"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_translation_key = "form_submissions"

    section = "forms"
    field = "submissions"
    prefix = "form_submissions"

    def __init__(self, coordinator: ContaoCoordinator, item_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, item_id)

        self._attr_translation_placeholders = {
            "form": coordinator.data[self.section][item_id]["name"]
        }


class ContaoCounterSensor(ContaoCountSensor):
    """Counter defined in the configuration of the website."""

    _attr_icon = "mdi:counter"

    section = "counters"
    field = "count"
    prefix = "counter"

    def __init__(self, coordinator: ContaoCoordinator, item_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, item_id)

        # The label is chosen on the website, so it is used as it is
        self._attr_name = coordinator.data[self.section][item_id]["name"]


class ContaoLastSubmissionSensor(ContaoEntity, SensorEntity):
    """Time of the last submission of a form."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:calendar-clock"
    _attr_translation_key = "form_last_submission"

    def __init__(self, coordinator: ContaoCoordinator, item_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"form_last_submission_{item_id}")

        self._item_id = item_id
        self._attr_translation_placeholders = {
            "form": coordinator.data["forms"][item_id]["name"]
        }

    @property
    def available(self) -> bool:
        """Return False if the time is not provided."""
        return super().available and self.native_value is not None

    @property
    def native_value(self) -> datetime | None:
        """Return the time of the last submission."""
        form = self.coordinator.data["forms"].get(self._item_id, {})

        return _timestamp(form.get("last_submission"))


class ContaoSystemSensor(ContaoEntity, SensorEntity):
    """One value of the system status."""

    entity_description: ContaoSensorDescription

    def __init__(
        self, coordinator: ContaoCoordinator, description: ContaoSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        """Return False if the value is not provided."""
        return super().available and self.native_value is not None

    @property
    def native_value(self) -> Any:
        """Return the value."""
        return _system_value(self.coordinator.data, self.entity_description)
