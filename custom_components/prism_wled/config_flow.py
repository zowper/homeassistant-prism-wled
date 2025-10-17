"""Config flow for Prism WLED."""

import logging
from typing import Any, Dict

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WledApiClient
from .const import DOMAIN
from .exceptions import CannotConnect

_LOGGER = logging.getLogger(__name__)


class PrismWledConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Prism WLED."""

    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_LOCAL_POLLING

    async def async_step_user(self, user_input: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Handle the initial step of the config flow.

        This step prompts the user for the WLED device's hostname or IP address.
        It then validates the connection and creates a config entry.
        """
        errors: Dict[str, str] = {}

        if user_input is not None:
            # Prevent duplicate entries for the same host
            await self.async_set_unique_id(user_input[CONF_HOST])
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            api_client = WledApiClient(host=user_input[CONF_HOST], session=session)

            try:
                # Test the connection to the WLED device
                if not await api_client.test_connection():
                    # This case handles if the device is reachable but not a WLED device
                    errors["base"] = "cannot_connect"
                else:
                    # Connection successful, create the config entry
                    _LOGGER.info("Successfully connected to WLED at %s", user_input[CONF_HOST])
                    return self.async_create_entry(
                        title=user_input[CONF_HOST], data=user_input
                    )
            except CannotConnect:
                _LOGGER.error("Could not connect to WLED at %s", user_input[CONF_HOST])
                errors["base"] = "cannot_connect"
            except Exception as e:
                _LOGGER.exception("An unexpected error occurred: %s", e)
                errors["base"] = "unknown"

        # If we fall through to here, it means there was an error or it's the first time
        # the user is seeing the form.
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST): str,
            }),
            errors=errors,
        )

    # @staticmethod
    # @callback
    # def async_get_options_flow(config_entry):
    #     """Get the options flow for this handler."""
    #     # This is not implemented yet, but is good practice to have.
    #     # It would allow users to change settings after initial setup.
    #     # return OptionsFlowHandler(config_entry)
    #     pass

# class OptionsFlowHandler(config_entries.OptionsFlow):
#     """Handle an options flow for Prism WLED."""
#
#     def __init__(self, config_entry):
#         """Initialize options flow."""
#         self.config_entry = config_entry
#
#     async def async_step_init(self, user_input=None):
#         """Manage the options."""
#         # Placeholder for options flow logic
#         return self.async_show_form(
#             step_id="init",
#             data_schema=vol.Schema({
#                 vol.Optional("some_option", default=self.config_entry.options.get("some_option", False)): bool,
#             })
#         )