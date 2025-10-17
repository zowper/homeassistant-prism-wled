"""API client for interacting with a WLED device."""

import asyncio
import json
import logging
from typing import Any, Dict

import aiohttp
from aiohttp.client_exceptions import ClientConnectorError

from .exceptions import CannotConnect, InvalidAuth

_LOGGER = logging.getLogger(__name__)


class WledApiClient:
    """
    A dedicated async client for the WLED JSON API.

    This class handles all HTTP communication with a WLED device, including
    sending commands and handling connection errors.
    """

    def __init__(self, host: str, session: aiohttp.ClientSession):
        """
        Initialize the API client.

        Args:
            host: The hostname or IP address of the WLED device.
            session: An `aiohttp.ClientSession` for making requests.
        """
        self._host = host
        self._base_url = f"http://{self._host}/json/state"
        self._session = session

    async def test_connection(self) -> bool:
        """
        Test the connection to the WLED device.

        This method sends a simple request to the device's status endpoint
        to verify connectivity and that the device is a valid WLED device.

        Returns:
            True if the connection is successful, False otherwise.

        Raises:
            CannotConnect: If the client cannot connect to the host.
            InvalidAuth: Placeholder for auth errors, not typically used by WLED.
        """
        try:
            async with self._session.get(f"http://{self._host}/json/info", timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    # A simple check to see if it looks like a WLED device
                    if "ver" in data and "name" in data:
                        _LOGGER.info("Successfully connected to WLED device: %s", data.get("name"))
                        return True
                    _LOGGER.warning("Device at %s does not appear to be a WLED device.", self._host)
                    return False
                if response.status == 401:
                    raise InvalidAuth("Authentication failed. Please check credentials.")

                # For other non-successful status codes
                response.raise_for_status()

        except ClientConnectorError as e:
            _LOGGER.error("Connection error to WLED device at %s: %s", self._host, e)
            raise CannotConnect(f"Could not connect to WLED device at {self._host}") from e
        except asyncio.TimeoutError as e:
            _LOGGER.error("Timeout connecting to WLED device at %s", self._host)
            raise CannotConnect(f"Timeout connecting to WLED device at {self._host}") from e
        except Exception as e:
            _LOGGER.error("An unexpected error occurred while connecting to %s: %s", self._host, e)
            raise

    async def apply_json_preset(self, preset_json: str) -> Dict[str, Any]:
        """
        Send a JSON preset to the WLED device.

        This method takes a raw JSON string, validates it, and sends it to the
        WLED device's state endpoint.

        Args:
            preset_json: A string containing the JSON payload for the WLED API.

        Returns:
            The JSON response from the WLED device.

        Raises:
            ValueError: If the provided string is not valid JSON.
            CannotConnect: If the request to the device fails.
        """
        try:
            # Validate that the preset is valid JSON before sending
            payload = json.loads(preset_json)
        except json.JSONDecodeError as e:
            _LOGGER.error("Invalid JSON in preset: %s", preset_json)
            raise ValueError("The provided preset string is not valid JSON.") from e

        _LOGGER.debug("Applying WLED preset to %s: %s", self._host, payload)
        try:
            async with self._session.post(self._base_url, json=payload, timeout=10) as response:
                response.raise_for_status()  # Raises HTTPError for bad responses (4xx or 5xx)
                result = await response.json()
                _LOGGER.info("Successfully applied preset to %s. Response: %s", self._host, result)
                return result
        except ClientConnectorError as e:
            _LOGGER.error("Failed to apply preset to %s: %s", self._host, e)
            raise CannotConnect(f"Could not connect to WLED device at {self._host}") from e
        except asyncio.TimeoutError as e:
            _LOGGER.error("Timeout applying preset to WLED device at %s", self._host)
            raise CannotConnect(f"Timeout applying preset to WLED device at {self._host}") from e
        except Exception as e:
            _LOGGER.error("An unexpected error occurred while applying preset to %s: %s", self._host, e)
            raise