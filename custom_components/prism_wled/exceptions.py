"""Custom exceptions for the Prism WLED integration."""

from homeassistant.exceptions import HomeAssistantError


class PrismWledError(HomeAssistantError):
    """Base class for Prism WLED exceptions."""


class CannotConnect(PrismWledError):
    """Exception to indicate a connection error."""


class InvalidAuth(PrismWledError):
    """Exception to indicate an authentication error."""