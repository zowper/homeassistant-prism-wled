"""The Prism WLED integration."""

import logging
from datetime import time

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.const import CONF_HOST, Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change

from .api import WledApiClient
from .const import (
    DOMAIN,
    SERVICE_APPLY_PRESET,
    SERVICE_SAVE_PRESET,
    SERVICE_DELETE_PRESET,
    ATTR_PRESET_NAME,
    ATTR_PRESET_JSON,
    LAST_APPLIED_PRESET_SENSOR_NAME,
)
from .store import PresetStorage

_LOGGER = logging.getLogger(__name__)

# Define the platforms that this integration will support.
PLATFORMS = [Platform.SENSOR, Platform.SELECT]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Set up Prism WLED from a config entry.

    This function is called by Home Assistant when the integration is loaded.
    It sets up the API client, data storage, services, and forwards the setup
    to the entity platforms.
    """
    hass.data.setdefault(DOMAIN, {})

    # --- Initialize API Client and Preset Storage ---
    session = async_get_clientsession(hass)
    host = entry.data[CONF_HOST]
    api_client = WledApiClient(host=host, session=session)
    preset_store = PresetStorage(hass)

    # Load presets from storage. This is crucial to do early.
    await preset_store.async_load()

    # --- Store instances for use in other parts of the integration ---
    hass.data[DOMAIN][entry.entry_id] = {
        "api_client": api_client,
        "preset_store": preset_store,
        "last_applied_preset": None,  # Initialize with no preset applied
    }

    # --- Register Custom Services ---
    await async_register_services(hass, api_client, preset_store)

    # --- Forward the setup to entity platforms ---
    # This will call `async_setup_entry` in sensor.py and select.py
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # --- Basic Scheduling Example ---
    # This is a placeholder for the scheduling logic. It reads a hardcoded
    # schedule and applies a preset at a specific time. A real implementation
    # would involve a UI to configure these schedules.
    async def apply_scheduled_preset(now):
        """A coroutine that is called at a scheduled time."""
        _LOGGER.info("Executing scheduled event: Applying 'Evening Relax' preset.")
        # In a real scenario, you'd fetch the preset from the store
        # preset_json = await preset_store.get_preset("Evening Relax")
        # if preset_json:
        #     await api_client.apply_json_preset(preset_json)
        #     hass.data[DOMAIN][entry.entry_id]["last_applied_preset"] = "Evening Relax"
        #     # You would then need to update the sensor state.
        # else:
        #     _LOGGER.warning("Scheduled preset 'Evening Relax' not found in storage.")
        pass # Placeholder

    # Example: Trigger at 8:00 PM (20:00) every day.
    # async_track_time_change(hass, apply_scheduled_preset, hour=20, minute=0, second=0)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """
    Unload a config entry.

    This is called when the integration is removed or reloaded. It should clean
    up all resources, such as service listeners and platform setups.
    """
    # Unload the entity platforms
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        # Remove the data and services associated with this entry
        hass.data[DOMAIN].pop(entry.entry_id)
        # If this is the last entry, remove the services
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_APPLY_PRESET)
            hass.services.async_remove(DOMAIN, SERVICE_SAVE_PRESET)
            hass.services.async_remove(DOMAIN, SERVICE_DELETE_PRESET)
        _LOGGER.info("Successfully unloaded Prism WLED integration.")

    return unload_ok


async def async_register_services(hass: HomeAssistant, api_client: WledApiClient, preset_store: PresetStorage):
    """Register the global services for the Prism WLED integration."""

    @callback
    async def handle_apply_preset(call: ServiceCall):
        """Handle the service call to apply a preset."""
        preset_name = call.data.get(ATTR_PRESET_NAME)
        if not preset_name:
            _LOGGER.error("Service call `apply_preset` is missing 'preset_name'.")
            return

        preset_json = await preset_store.get_preset(preset_name)
        if preset_json:
            try:
                await api_client.apply_json_preset(preset_json)
                _LOGGER.info("Successfully applied preset: %s", preset_name)
                # Store the last applied preset name for the sensor
                # This assumes a single config entry. For multiple, you'd need to
                # figure out which entry this service call belongs to.
                for entry_id in hass.data[DOMAIN]:
                    hass.data[DOMAIN][entry_id]["last_applied_preset"] = preset_name
                # You would then need to signal the sensor to update.
            except Exception as e:
                _LOGGER.error("Failed to apply preset '%s': %s", preset_name, e)
        else:
            _LOGGER.warning("Attempted to apply non-existent preset: %s", preset_name)

    @callback
    async def handle_save_preset(call: ServiceCall):
        """Handle the service call to save a preset."""
        preset_name = call.data.get(ATTR_PRESET_NAME)
        preset_json = call.data.get(ATTR_PRESET_JSON)

        if not preset_name or not preset_json:
            _LOGGER.error("Service call `save_preset` is missing 'preset_name' or 'preset_json'.")
            return

        await preset_store.save_preset(preset_name, preset_json)
        _LOGGER.info("Successfully saved preset: %s", preset_name)
        # You might want to signal the select entity to update its options here.

    @callback
    async def handle_delete_preset(call: ServiceCall):
        """Handle the service call to delete a preset."""
        preset_name = call.data.get(ATTR_PRESET_NAME)
        if not preset_name:
            _LOGGER.error("Service call `delete_preset` is missing 'preset_name'.")
            return

        success = await preset_store.delete_preset(preset_name)
        if success:
            _LOGGER.info("Successfully deleted preset: %s", preset_name)
        else:
            _LOGGER.warning("Attempted to delete non-existent preset: %s", preset_name)
        # You might want to signal the select entity to update its options here.

    hass.services.async_register(DOMAIN, SERVICE_APPLY_PRESET, handle_apply_preset)
    hass.services.async_register(DOMAIN, SERVICE_SAVE_PRESET, handle_save_preset)
    hass.services.async_register(DOMAIN, SERVICE_DELETE_PRESET, handle_delete_preset)