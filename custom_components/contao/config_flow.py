#
# @copyright  Softleister 2026
# @package    ha-contao
# @license    MIT
# @see        https://github.com/do-while/ha-contao
#
"""Config flow of the Contao integration."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_NAME, CONF_TOKEN, CONF_URL
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    API_PATH,
    CONF_ENTITIES,
    CONF_UPDATE_INTERVAL,
    CONF_WRITE_TOKEN,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    MAX_UPDATE_INTERVAL,
    MIN_UPDATE_INTERVAL,
    MIN_VALIDITY,
    SEND_DOMAINS,
)
from .coordinator import ContaoError, async_fetch_status
from .sender import async_send_states

TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): str,
        vol.Required(CONF_TOKEN): TOKEN_SELECTOR,
        vol.Optional(CONF_NAME): str,
    }
)

REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_TOKEN): TOKEN_SELECTOR})

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_UPDATE_INTERVAL): NumberSelector(
            NumberSelectorConfig(
                min=MIN_UPDATE_INTERVAL,
                max=MAX_UPDATE_INTERVAL,
                step=1,
                unit_of_measurement="min",
                mode=NumberSelectorMode.BOX,
            )
        ),
        vol.Optional(CONF_WRITE_TOKEN): TOKEN_SELECTOR,
        vol.Optional(CONF_ENTITIES, default=[]): EntitySelector(
            EntitySelectorConfig(domain=SEND_DOMAINS, multiple=True)
        ),
    }
)


def normalize_url(url: str) -> str:
    """Return the base address of the website."""
    url = url.strip()

    if "://" not in url:
        url = f"https://{url}"

    return url.rstrip("/").removesuffix(API_PATH).rstrip("/")


class ContaoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a Contao website."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> "ContaoOptionsFlow":
        """Return the dialog for the settings of a website."""
        return ContaoOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for address, token and an optional name."""
        errors: dict[str, str] = {}
        suggested: dict[str, str] = {}

        if user_input is not None:
            url = normalize_url(user_input[CONF_URL])
            token = user_input[CONF_TOKEN].strip()
            name = user_input.get(CONF_NAME, "").strip()
            suggested = {CONF_URL: user_input[CONF_URL], CONF_NAME: name}

            try:
                data = await async_fetch_status(self.hass, url, token)
            except ContaoError as err:
                errors["base"] = err.reason
            else:
                await self.async_set_unique_id(data["instance_id"])
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    # The title is also used as the name of the device
                    title=name or urlsplit(url).netloc or url,
                    data={CONF_URL: url, CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, suggested),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start over because the token was rejected."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new token."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()

            try:
                data = await async_fetch_status(self.hass, entry.data[CONF_URL], token)
            except ContaoError as err:
                errors["base"] = err.reason
            else:
                await self.async_set_unique_id(data["instance_id"])
                self._abort_if_unique_id_mismatch()

                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: token}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            errors=errors,
            description_placeholders={"url": entry.data[CONF_URL]},
        )


class ContaoOptionsFlow(OptionsFlowWithReload):
    """Change the settings of a website; the entry is reloaded afterwards."""

    _removal_failed = False

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the polling interval and what is sent to the website."""
        options = self.config_entry.options
        errors: dict[str, str] = {}

        if user_input is not None:
            minutes = int(user_input[CONF_UPDATE_INTERVAL])
            token = user_input.get(CONF_WRITE_TOKEN, "").strip()

            # A new token is checked before it is saved
            if token and token != options.get(CONF_WRITE_TOKEN):
                try:
                    await async_send_states(
                        self.hass,
                        self.config_entry.data[CONF_URL],
                        token,
                        MIN_VALIDITY,
                        [],
                    )
                except ContaoError as err:
                    errors["base"] = err.reason

            # Without the token nothing can be removed later, so do it now
            old_token = options.get(CONF_WRITE_TOKEN)

            if not token and old_token and not self._removal_failed:
                try:
                    await async_send_states(
                        self.hass,
                        self.config_entry.data[CONF_URL],
                        old_token,
                        MIN_VALIDITY,
                        [],
                        [],
                    )
                except ContaoError:
                    # Saving a second time goes ahead nevertheless
                    self._removal_failed = True
                    errors["base"] = "remove_failed"

            if not errors:
                return self.async_create_entry(
                    data={
                        CONF_UPDATE_INTERVAL: minutes,
                        CONF_WRITE_TOKEN: token,
                        CONF_ENTITIES: user_input.get(CONF_ENTITIES, []),
                    }
                )

        suggested = user_input or {
            CONF_UPDATE_INTERVAL: DEFAULT_UPDATE_INTERVAL,
            **options,
        }

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, suggested),
            errors=errors,
        )
