"""Constants for the Prism WLED integration."""

# This is the domain of your integration. It will be used as the key for various
# Home Assistant configurations and identifiers.
DOMAIN = "prism_wled"

# --- Configuration Constants ---
CONF_HOST = "host"

# --- Data Storage Constants ---
STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}_presets"

# --- Service Constants ---
SERVICE_APPLY_PRESET = "apply_preset"
SERVICE_SAVE_PRESET = "save_preset"
SERVICE_DELETE_PRESET = "delete_preset"
ATTR_PRESET_NAME = "preset_name"
ATTR_PRESET_JSON = "preset_json"

# --- Entity Constants ---
LAST_APPLIED_PRESET_SENSOR_NAME = "Last Applied Preset"
PRESET_SELECT_ENTITY_NAME = "WLED Presets"

# --- Scheduling Constants ---
SCHEDULE_STORAGE_KEY = f"{DOMAIN}_schedules"
SCHEDULE_STORAGE_VERSION = 1
EVENT_TIME_CHANGED = "time_changed"

# --- Default Values ---
DEFAULT_HOST = ""

# --- Attributes ---
ATTR_LAST_APPLIED = "last_applied"
ATTR_PRESETS = "presets"