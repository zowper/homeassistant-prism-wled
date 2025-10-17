"""Manages storage for WLED presets using Home Assistant's StorageManager."""

import logging
from typing import Dict, Optional

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_KEY, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)


class PresetStorage:
    """
    Handles the loading, saving, and management of WLED presets.

    This class uses Home Assistant's Store to persist preset data in the
    .storage directory, ensuring that user configurations are safe across
    restarts.
    """

    def __init__(self, hass: HomeAssistant):
        """
        Initialize the preset storage.

        Args:
            hass: The Home Assistant instance.
        """
        self._hass = hass
        self._store: Store[Dict[str, str]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._presets: Optional[Dict[str, str]] = None

    async def async_load(self) -> Dict[str, str]:
        """
        Load presets from the storage file.

        This method reads the data from the .storage file. If the file doesn't
        exist, it returns an empty dictionary.

        Returns:
            A dictionary of presets where the key is the preset name and the
            value is the JSON string.
        """
        _LOGGER.debug("Loading presets from storage")
        data = await self._store.async_load()
        if data is None:
            _LOGGER.info("No preset storage file found, starting with empty presets.")
            self._presets = {}
        else:
            self._presets = data
            _LOGGER.info("Successfully loaded %d presets.", len(self._presets))
        return self._presets

    async def _async_save(self) -> None:
        """Save the current presets to the storage file."""
        if self._presets is None:
            # This should not happen if async_load is called first
            _LOGGER.warning("Attempted to save presets before they were loaded.")
            return

        _LOGGER.debug("Saving %d presets to storage.", len(self._presets))
        await self._store.async_save(self._presets)

    async def get_preset(self, name: str) -> Optional[str]:
        """
        Retrieve a single preset by its name.

        Args:
            name: The name of the preset to retrieve.

        Returns:
            The JSON string of the preset, or None if not found.
        """
        if self._presets is None:
            await self.async_load()
        return self._presets.get(name)

    async def get_all_presets(self) -> Dict[str, str]:
        """
        Retrieve all saved presets.

        Returns:
            A dictionary containing all presets.
        """
        if self._presets is None:
            await self.async_load()
        return self._presets.copy()

    async def save_preset(self, name: str, json_string: str) -> None:
        """
        Save a preset to storage. This will create or overwrite a preset.

        Args:
            name: The unique name for the preset.
            json_string: The JSON API string to save for the preset.
        """
        if self._presets is None:
            await self.async_load()

        _LOGGER.info("Saving preset '%s'.", name)
        self._presets[name] = json_string
        await self._async_save()

    async def delete_preset(self, name: str) -> bool:
        """
        Delete a preset from storage.

        Args:
            name: The name of the preset to delete.

        Returns:
            True if the preset was found and deleted, False otherwise.
        """
        if self._presets is None:
            await self.async_load()

        if name in self._presets:
            _LOGGER.info("Deleting preset '%s'.", name)
            del self._presets[name]
            await self._async_save()
            return True
        else:
            _LOGGER.warning("Attempted to delete non-existent preset '%s'.", name)
            return False