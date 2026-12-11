# HomeKit Multi-Gang for Home Assistant

Put two to eight Home Assistant switches behind one Apple Home accessory. Open the accessory to control each switch independently. This is useful for ducted air-conditioning zones, relay banks, and other controls that belong together.

This custom integration creates its own local HomeKit bridge entry with one multi-switch accessory. It does not modify existing HomeKit Bridge or Homebridge entries, and it does not create an all-on/all-off switch.

## Requirements

- Home Assistant 2026.12.0 or later. The first prerelease was verified on 2026.12.0 using its bundled HAP-python 5.2.0. Later Home Assistant releases, installation types, and iOS versions are not guaranteed compatible until tested.
- Home Assistant and the Apple Home controller must be able to reach each other over the LAN, with IPv4 and mDNS discovery. HA OS was used for the initial live validation; container networking and routed/VLAN setups are not covered by the first test.
- Between two and eight existing `switch`, `input_boolean`, or `light` entities. A light is published as an on/off switch. Only select entities that everyone with access to this Apple Home should be able to control.

## Install

### Manual

1. Back up Home Assistant.
2. Copy `custom_components/homekit_multi_gang` from the release into your Home Assistant configuration’s `custom_components` folder. Do not copy the repository root or test files into that folder.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → HomeKit Multi-Gang**.

### HACS custom repository

In HACS, open **Custom repositories**, add `https://github.com/cenda11/homekit-multi-gang`, and select **Integration**. Download the integration, restart Home Assistant, and add it under **Devices & services**. The [stable release](https://github.com/cenda11/homekit-multi-gang/releases/latest) does not require enabling prereleases. The [default HACS catalogue submission](https://github.com/hacs/default/pull/15840) is awaiting review; use the custom repository in the meantime. See [HACS custom repositories](https://hacs.xyz/docs/faq/custom_repositories/).

## Configure and pair

On a new pairing, Apple Home may show generic switch names initially. The bridge publishes configured names about 30 seconds after the first paired read; reopen the accessory if the names have not refreshed. This does not guarantee a refresh of names cached by an earlier pairing. Do not remove a working bridge just to refresh names.

1. Give the group a name, for example **Aircon Zones**. Select only the individual zone switches. Leave the main air conditioner power switch out unless you specifically want it as its own control.
2. Leave the address blank for automatic LAN IP selection, or specify the Home Assistant host’s LAN IPv4 address if needed. Use an unused TCP port. Each bridge entry needs its own port; the integration defaults to 51840 or higher.
3. Label the switches in the order shown on the second configuration screen.
4. Find the setup code in Home Assistant’s **Notifications**. On your iPhone, open **Home → Add Accessory → More Options**, then look for your bridge name with **MG** appended. Enter the code privately.
5. Open the new accessory and verify its grouped display and individual names. Apple Home controls tile presentation. If it still displays cached names after an upgrade, close and reopen Apple Home first. Do not remove an existing working pairing as a first troubleshooting step.

## Behaviour and limitations

- Home Assistant is the source of truth for on/off state. A HomeKit write is acknowledged when queued, not when the physical device confirms it. The integration serialises commands within each bridge entry and reconciles state after the service call. It cannot prevent another integration or automation from changing the same switches.
- Unavailable targets reject writes. Apple Home may show cached state until the next refresh. Do not expose safety- or security-critical controls.
- An ordinary Home Assistant restart or entry reload retains pairing. **Deleting the entry removes its pairing data.** To add, remove, or reorder gangs, open the integration entry and choose **Configure**. Existing gangs keep their HomeKit ids, including when the list is reordered. A removed gang's ids stay reserved. Apple Home is asked to fetch the accessory again. Do not change membership by editing internal storage.
- The integration itself does not request a cloud service or open an internet-facing port. Do not port-forward the bridge. The unpaired setup code is posted as a Home Assistant notification: share access to that notification only with people authorised to pair. Treat Home Assistant backups as sensitive because they may contain pairing material.
- If replacing Homebridge, update any scenes, automations, or shortcuts pointing to the old accessory before taking it offline. This integration only replaces the selected switches, not separate thermostat, fan, or other controls.

## Verified for the first prerelease

- Four independent helpers in both directions, including HomeKit state notifications.
- Four live zone switches in both directions, one at a time with the HVAC off, restoring the starting state.
- Test-pairing persistence through both full Core restart and integration reload.
- Grouped layout and all four names in Apple Home; updating labels kept an existing pairing and switch IDs.

Work in progress: broader hardware/network/iOS coverage and HACS default-directory review. See [CHANGELOG](CHANGELOG.md) and [SECURITY](SECURITY.md).
