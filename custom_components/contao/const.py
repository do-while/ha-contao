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

# Polling interval in minutes
CONF_UPDATE_INTERVAL = "update_interval"
DEFAULT_UPDATE_INTERVAL = 5
MIN_UPDATE_INTERVAL = 1
MAX_UPDATE_INTERVAL = 1440
