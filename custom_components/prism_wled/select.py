"""Select platform for Prism WLED."""

import logging
from typing import Any, Dict, List

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, PRESET_SELECT_ENTITY_NAME
from .store import PresetStorage
from .api import WledApiClient

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the select platform."""
    # Retrieve the instances of the API client and preset store
    api_client = hass.data[DOMAIN][entry.entry_id]["api_client"]
    preset_store = hass.data[DOMAIN][entry.entry_id]["preset_store"]

    # Create the select entity
    preset_selector = PresetSelectEntity(hass, entry, api_client, preset_store)
    async_add_entities([preset_selector])


class PresetSelectEntity(SelectEntity):
    """
    A select entity that lists all saved WLED presets.

    This entity allows users to choose a preset from a dropdown in the UI,
    which then triggers the `apply_preset` service. The list of options is
    dynamically populated from the `PresetStorage`.
    """

    _attr_has_entity_name = True
    _attr_should_poll = True  # Poll to check for new/deleted presets

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api_client: WledApiClient,
        preset_store: PresetStorage,
    ):
        """Initialize the select entity."""
        self._hass = hass
        self._entry = entry
        self._api_client = api_client
        self._preset_store = preset_store

        self._attr_name = PRESET_SELECT_ENTITY_NAME
        self._attr_unique_id = f"{entry.entry_id}_presets"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"Prism WLED ({entry.data.get('host')})",
            "manufacturer": "Prism WLED",
        }
        self._attr_options = []  # Initial list of options
        self._attr_current_option = None  # The currently selected option

    async def async_added_to_hass(self) -> None:
        """Run when entity about to be added to hass."""
        await super().async_added_to_hass()
        # Load the initial options when the entity is first added.
        await self.async_update()

    async def async_update(self) -> None:
        """
        Update the list of available presets.

        This method is called periodically by Home Assistant (due to `should_poll=True`)
        or can be triggered manually. It re-reads the presets from storage and
        updates the dropdown options.
        """
        _LOGGER.debug("Updating preset list for select entity.")
        presets_dict = await self._preset_store.get_all_presets()
        self._attr_options = sorted(list(presets_dict.keys()))

        # Update the current selected option based on the last applied preset
        last_applied = self._hass.data[DOMAIN][self._entry.entry_id].get("last_applied_preset")
        if last_applied in self._attr_options:
            self._attr_current_option = last_applied
        elif self._attr_current_option not in self._attr_options:
            # If the previously selected option was deleted, reset it
            self._attr_current_option = None

        _LOGGER.debug("Updated options: %s", self._attr_options)

    async def async_select_option(self, option: str) -> None:
        """
        Handle the user selecting a new option.

        This method is called by Home Assistant when a user selects an item
        from the dropdown list. It retrieves the corresponding preset JSON
        and sends it to the WLED device.

        Args:
            option: The preset name that the user selected.
        """
        _LOGGER.info("User selected preset: '%s'", option)
        preset_json = await self._preset_store.get_preset(option)

        if preset_json:
            try:
                await self._api_client.apply_json_preset(preset_json)
                self._attr_current_option = option
                # Update the central last_applied_preset value
                self._hass.data[DOMAIN][self._entry.entry_id]["last_applied_preset"] = option
                self.async_write_ha_state()

                # Manually update the sensor as well
                # In a more advanced setup, you'd use a coordinator or signal for this
                # to avoid such tight coupling.
                # sensor = self.hass.helpers.entity_registry.async_get_entity("sensor.last_applied_preset")
                # if sensor:
                #     sensor.update_from_parent()

            except Exception as e:
                _LOGGER.error("Failed to apply selected preset '%s': %s", option, e)
                # Optionally, reset the selection if the call fails
                self._attr_current_option = None
                self.async_write_ha_state()
        else:
            _LOGGER.warning("Selected preset '%s' not found in storage. Refreshing options.", option)
            # The preset might have been deleted, so force an update.
            await self.async_update()
            self.async_write_ha_state()