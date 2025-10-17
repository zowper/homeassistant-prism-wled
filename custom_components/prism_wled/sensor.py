"""Sensor platform for Prism WLED."""

import logging
from typing import Any, Dict

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from .const import DOMAIN, LAST_APPLIED_PRESET_SENSOR_NAME

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    # In a real integration, you would likely use a DataUpdateCoordinator
    # to periodically fetch status from the device. For this boilerplate,
    # we will manually update the sensor state when a service is called.
    # This is a simplified approach.

    # A more robust implementation would involve creating a coordinator in __init__.py
    # and passing it down, like so:
    # coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    last_applied_sensor = LastAppliedPresetSensor(hass, entry)
    async_add_entities([last_applied_sensor])


class LastAppliedPresetSensor(SensorEntity):
    """
    A sensor that displays the name of the last applied WLED preset.

    The state of this sensor is updated programmatically when the
    `apply_preset` service is successfully called.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False  # State is pushed from the parent integration

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        """Initialize the sensor."""
        self._hass = hass
        self._entry = entry
        self._attr_name = LAST_APPLIED_PRESET_SENSOR_NAME
        self._attr_unique_id = f"{entry.entry_id}_last_applied_preset"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"Prism WLED ({entry.data.get('host')})",
            "manufacturer": "Prism WLED",
        }
        self._attr_native_value = None  # Initial state

    @property
    def integration_data(self) -> Dict[str, Any]:
        """Fetch the integration data for this entry."""
        return self._hass.data[DOMAIN][self._entry.entry_id]

    async def async_added_to_hass(self) -> None:
        """Run when entity about to be added to hass."""
        await super().async_added_to_hass()
        # In a real implementation, you would register a listener here
        # to be notified of state changes, e.g., via a coordinator or a signal.
        # For simplicity, we'll rely on external updates.

        # Example of how you might listen for updates:
        # self.async_on_remove(
        #     self.coordinator.async_add_listener(self._handle_coordinator_update)
        # )

        # For this boilerplate, we assume another part of the code will call
        # self.async_write_ha_state() after updating the value in hass.data
        self._update_state()

    @callback
    def _update_state(self) -> None:
        """Update the sensor's state from the central data store."""
        last_preset = self.integration_data.get("last_applied_preset")
        self._attr_native_value = last_preset if last_preset else "None"
        _LOGGER.debug("Updating last applied preset sensor to: %s", self._attr_native_value)
        # self.async_write_ha_state() # This should be called by the parent when data changes

    # This is a placeholder for how you would update the sensor from the parent.
    # You would call this method from `__init__.py` after a successful `apply_preset`.
    def update_from_parent(self):
        """A method to be called by the parent integration to update the state."""
        self._update_state()
        self.async_write_ha_state()