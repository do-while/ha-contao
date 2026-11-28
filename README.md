# Contao for Home Assistant

Shows data of a [Contao](https://contao.org) website in [Home Assistant](https://www.home-assistant.io).

> **Early development:** There is no release yet. Interfaces and behaviour may change at any time.

## Features

- One sensor for each shared and active member group, showing its number of active members
- Polls the website every 5 minutes, adjustable for each website
- Several websites can be added
- Setup in the user interface, in English and German

## Requirements

- Home Assistant 2026.3 or newer
- A Contao website with the [Contao Home Assistant Bundle](https://github.com/do-while/contao-home-assistant-bundle), a configured `HOME_ASSISTANT_TOKEN` and at least one shared member group
- Home Assistant must be able to reach the website. The website needs no access to Home Assistant.

## Installation

1. Copy the folder `custom_components/contao` into the folder `custom_components` of your Home Assistant configuration directory.
2. Restart Home Assistant.

## Setup

1. Open *Settings → Devices & services* and add the integration **Contao**.
2. Enter the address of the website and the token. Optionally enter a display name, otherwise the domain is used.

To add another website, add a further entry in the same way.

Without a protocol, HTTPS is used. Redirects are not followed, so enter the final address of the website, for example with or without `www`. For a local test installation you can enter an address starting with `http://`, but then the token is sent in plain text.

## Settings

Select **Configure** (gear icon) on the entry of a website to change the polling interval, from 1 to 1440 minutes. The default is 5 minutes.

## Entities

Each website appears as a device with one sensor per member group. The sensor is named after the group, and its state is the number of active members.

| Change in Contao | Effect in Home Assistant |
|---|---|
| A group is shared or activated | A new sensor appears with the next update |
| A group is deactivated or no longer shared | Its sensor becomes unavailable |
| A group is renamed | The new name is used after reloading the integration |

## Changing token or address

If the website rejects the token, Home Assistant asks for the new one. To change the address, remove the entry and add the website again.

## Troubleshooting

| Message | What to do |
|---|---|
| Cannot connect | Check address and certificate, and make sure the address does not redirect |
| The token was rejected | Compare the token with `HOME_ASSISTANT_TOKEN` in Contao |
| No interface found at this address | Install the bundle on the website |
| No token is configured in Contao | Set `HOME_ASSISTANT_TOKEN` |
| This website is already set up, but it is a different one | The installation is a copy. Set `HOME_ASSISTANT_INSTANCE_ID` in Contao, see the bundle documentation |
| The bundle and this integration do not match | Update both |

## Note

This is a community project and not an official product of Contao or Home Assistant.

## License

[MIT](LICENSE)
