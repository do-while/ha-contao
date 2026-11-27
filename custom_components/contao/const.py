#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Constants of the Contao integration."""

from datetime import timedelta

DOMAIN = "contao"

API_PATH = "/_homeassistant/status"
API_VERSION = 1

REQUEST_TIMEOUT = 10
UPDATE_INTERVAL = timedelta(minutes=5)
