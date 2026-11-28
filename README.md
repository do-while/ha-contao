# Contao for Home Assistant

Connects a [Contao](https://contao.org) website with [Home Assistant](https://www.home-assistant.io), in both directions.

## Documentation

- **[English manual](docs/MANUAL.md)**
- **[Deutsche Anleitung](docs/ANLEITUNG.md)**

The website needs the counterpart [Contao Home Assistant Bundle](https://github.com/do-while/contao-home-assistant-bundle).

## Features

**From Contao to Home Assistant**

- Sensors for member groups, newsletter channels, forms and your own counters
- Sensors for the system status of the website and a maintenance mode sensor
- Adjustable polling interval, several websites can be added

**From Home Assistant to Contao**

- Sends the values of selected sensors, which the website can show

Setup in the user interface, in English and German. Home Assistant always initiates the connection, so the website needs no access to your home network. Reading and writing use separate tokens.

## Requirements

- Home Assistant 2026.3 or newer
- A Contao website with the bundle

## Note

This is a community project and not an official product of Contao or Home Assistant.

## License

[MIT](LICENSE)
