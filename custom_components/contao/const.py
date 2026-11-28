#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Constants of the Contao integration."""

DOMAIN = "contao"

API_PATH = "/_homeassistant/status"
API_VERSION = 1

REQUEST_TIMEOUT = 10

# Limits which protect Home Assistant against a faulty or hijacked website
MAX_RESPONSE_BYTES = 1024 * 1024
MAX_ITEMS = 200  # Entries in each part of the data
MAX_ENTITIES = 500  # Sensors of one website
MAX_TEXT = 255
MAX_ID = 128
MAX_COUNT = 2**53

# Sending values to the website
STATES_PATH = "/_homeassistant/states"
CONF_WRITE_TOKEN = "write_token"
CONF_ENTITIES = "entities"
SEND_DOMAINS = ["binary_sensor", "sensor"]
SEND_COLLECT = 5  # Seconds to wait for further changes
SEND_PAUSE = 60  # Minimum seconds between two transmissions of changes
SEND_CHUNK = 200  # Maximum number of entries in one request
MIN_VALIDITY = 300

# Polling interval in minutes
CONF_UPDATE_INTERVAL = "update_interval"
DEFAULT_UPDATE_INTERVAL = 5
MIN_UPDATE_INTERVAL = 1
MAX_UPDATE_INTERVAL = 1440
