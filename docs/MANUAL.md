# Contao for Home Assistant: Manual

[Overview](../README.md) · [Deutsche Anleitung](ANLEITUNG.md)

## Requirements

- Home Assistant 2026.3 or newer
- A Contao website with the [Contao Home Assistant Bundle](https://github.com/do-while/contao-home-assistant-bundle), with a configured `HOME_ASSISTANT_TOKEN`
- Home Assistant must be able to reach the website. The website needs no access to Home Assistant.

## Installation

### Marketplace (HACS)

From Home Assistant 2026.11:

1. Go to **Settings → Marketplace**.
2. Select **Add from link** in the upper right corner.
3. Enter `https://github.com/do-while/ha-contao` under **GitHub link** and select **Add**. If you are asked for the type, choose *Integration*. The Marketplace asks you to connect GitHub if you have not done so yet.
4. Download the integration and restart Home Assistant.

Older versions use HACS: open its menu (three dots), choose **Custom repositories**, add the address above with the category *Integration*, download the integration and restart Home Assistant.

### Manual

1. Copy the folder `custom_components/contao` into the folder `custom_components` of your Home Assistant configuration directory.
2. Restart Home Assistant.

## Setup

1. Open *Settings → Devices & services* and add the integration **Contao**.
2. Enter the address of the website and the token. Optionally enter a display name, otherwise the domain is used.

To add another website, add a further entry in the same way.

Without a protocol, HTTPS is used. Redirects are not followed, so enter the final address of the website, for example with or without `www`. For a local test installation you can enter an address starting with `http://`, but then the token is sent in plain text.

## Settings

Select **Configure** (gear icon) on the entry of a website to change the polling interval, from 1 to 1440 minutes. The default is 5 minutes.

## Sending values to the website

Home Assistant can send selected values to the website. In the same dialog enter the write token, which is the value of `HOME_ASSISTANT_WRITE_TOKEN` in Contao, and select the entities. Nothing is sent without a token.

- Only entities of the types `sensor` and `binary_sensor` can be selected. **This does not protect sensitive data**, see the warning below.
- Transferred are entity ID, name, state, unit, device class and the time of the last change. Other attributes stay in Home Assistant.
- Changes are collected and sent at most once a minute. All selected entities are sent again in every polling interval.
- On the website a value counts as outdated after three polling intervals, at least after 5 minutes.
- If sending fails, this is written to the log once, and the next transmission tries again.

> **Warning:** Selected values may be published on your website, and the integration cannot tell which of them are sensitive. Many sensors describe persons, for example the geocoded location or the next alarm of the mobile app, calendar related sensors or room presence. Others reveal it indirectly, such as power consumption, motion or door contacts. Check every entity you select.

The website holds exactly the selected entities: together with all values Home Assistant sends its selection, and the website deletes everything else. This also happens when you deselect all entities, remove the write token or remove the entry. If the website cannot be reached while you remove the token or the entry, delete the values in the Contao back end.

## Entities

Each website appears as a device. Which entities it has depends on what is shared in Contao. Every shared member group has a sensor named *Member group* followed by the name of the group; its state is the number of active members.

| Change in Contao | Effect in Home Assistant |
|---|---|
| A group is shared or activated | A new sensor appears with the next update |
| A group is deactivated or no longer shared | Its sensor becomes unavailable |
| A group is renamed | The new name is used after reloading the integration |

### Newsletter channels

Each shared channel appears as a sensor named *Newsletter* followed by the name of the channel. Like the group sensors it appears automatically and becomes unavailable if the channel is no longer provided.

### Forms

Each shared form has a sensor with the number of submissions. A second sensor with the time of the last submission appears as soon as something has been submitted. A new submission is noticed with the next update.

Example of an automation which sends a notification. Replace the entity with your own:

```yaml
alias: Contact form used
triggers:
  - trigger: state
    entity_id: sensor.example_org_form_contact_submissions
conditions:
  - condition: template
    value_template: >
      {{ trigger.from_state is not none
         and trigger.from_state.state | int(-1) >= 0
         and trigger.to_state.state | int(-1) > trigger.from_state.state | int(-1) }}
actions:
  - action: notify.notify
    data:
      message: The contact form of the website has been used.
```

### Own counters

Each counter defined in the website's `config.yaml` appears as a sensor named after its label. See the bundle documentation for the configuration. A new label is used after reloading the integration. Changing the key of a counter creates a new sensor.

### System status

Which values are available depends on the areas selected in the Contao settings and on what the host allows to read.

| Area | Entities |
|---|---|
| Versions | PHP version, database version, Contao version |
| Contao | Last cron run, unpublished comments |
| Database | Database size, connections, maximum connections, running queries |
| Server | Server load over 1, 5 and 15 minutes |

- An entity is only created once its value has been provided.
- If a value disappears later, its entity becomes unavailable until the value returns.

### Maintenance mode

This sensor always exists. It is on while the maintenance mode of the whole installation (Contao Manager) is active, recognised by the Contao maintenance page with status `503`. All other entities are unavailable then. It is also on while the maintenance mode of a website root is active, if the Contao status is shared.

A customised maintenance page which does not contain `Contao Open Source CMS` is treated as unreachable.

## Limits

To protect Home Assistant against a faulty or hijacked website, an answer may be 1 MB at most, up to 200 groups, channels, forms and counters each are read, and one website gets at most 500 new sensors at a time.

## Changing token or address

If the website rejects the token, Home Assistant asks for the new one. To change the address, remove the entry and add the website again.

## Troubleshooting

| Message | What to do |
|---|---|
| Cannot connect | Check address and certificate, and make sure the address does not redirect |
| The token was rejected | Compare the token with `HOME_ASSISTANT_TOKEN` in Contao |
| No interface found at this address | Install the bundle on the website |
| No token is configured in Contao | Set `HOME_ASSISTANT_TOKEN` with at least 32 characters |
| This website is already set up, but it is a different one | The installation is a copy. Set `HOME_ASSISTANT_INSTANCE_ID` in Contao, see the bundle documentation |
| The bundle and this integration do not match | Update both |
