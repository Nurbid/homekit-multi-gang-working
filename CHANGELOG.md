# Changelog

## 0.1.7b3 (pre-release)

- Title the name screen Set Apple Home names.

## 0.1.7b2 (pre-release)

- Give each entity its own Apple Home name field. The label is the entity ID, and the grey text is the Home Assistant name. A blank field keeps that name. Tiles may share a name.

## 0.1.7b1 (pre-release)

- Suggest each entity's Home Assistant name, and still let those names be edited one per line when two entities share a name.

## 0.1.6

- Show a HomeKit pairing QR code, with the setup code, in a notification titled HomeKit Multi-Gang Pairing.
- Advertise the bridge under the name chosen in Home Assistant.
- Suggest the next bridge port that no existing HomeKit bridge has saved and that this host can open. Leave the address and port blank to keep that automatic choice.
- After pairing, and when editing a service, explain that Apple Home may briefly show Switch, Switch 2, Switch 3 until it accepts each entity name.

## 0.1.6b14 (pre-release)

- Wait 30 seconds after the first paired read before publishing switch names. Five seconds was still during Apple Home setup, so the names stayed generic.

## 0.1.6b13 (pre-release)

- Publish switch names 5 seconds after the first paired read.

## 0.1.6b12 (pre-release)

- Publish switch names 30 seconds after the first paired read again. Sending them in the first response left Apple Home on Switch, Switch 2, and so on.

## 0.1.6b11 (pre-release)

- Suggest the next bridge port that no existing bridge has saved and that this host can open.

## 0.1.6b10 (pre-release)

- Publish each switch name with the bridge, instead of waiting 30 seconds after the first paired read.

## 0.1.6b9 (pre-release)

- Use HomeKit for the bridge and pairing, and Apple Home for the app that shows the switches.

## 0.1.6b8 (pre-release)

- On Edit service, explain that the pairing stays and a new switch may briefly show as Switch, Switch 2, Switch 3 until Apple Home accepts its name.

## 0.1.6b7 (pre-release)

- After setup, explain that Apple Home may show Switch, Switch 2, Switch 3 until it accepts each entity name.

## 0.1.6b6 (pre-release)

- Advertise the bridge under the name chosen in Home Assistant. Title the pairing notification HomeKit Multi-Gang Pairing.

## 0.1.6b5 (pre-release)

- Show a scannable HomeKit pairing QR code in the notification, with the setup code beside it.

## 0.1.6b4 (pre-release)

- Call the listen port a bridge port, and shorten the optional address and port hints.

## 0.1.6b3 (pre-release)

- Revise the setup form wording. The LAN address is shown before the HomeKit port.

## 0.1.6b2 (pre-release)

- Show the suggested HomeKit port only as placeholder text. The field no longer also fills that number in as its value.

## 0.1.6b1 (pre-release)

- Show example accessory names, the next free HomeKit port, and the detected LAN address as placeholders. Leaving the port or address blank keeps the automatic choice.
- During setup, explain that Apple Home may show Switch, Switch 2, Switch 5, and so on until it accepts each friendly name. Force-quit the Home app after pairing, or add or remove a gang later; either refresh can replace a leftover generic name without pairing again.

## 0.1.5

- Use each entity's Home Assistant friendly name as its Apple Home name. Setup no longer asks for a separate label list.

## 0.1.4 (prerelease)

- Edit the gang list on an existing bridge. Each gang keeps its HomeKit service ids across reorders, and a removed gang's ids stay reserved.
- Accept on/off lights as well as switches and input booleans.

## 0.1.3 (prerelease)

- Publish switch labels after the first paired accessory read and a 30-second setup grace period. Keep existing pairings and switch IDs intact.
- Prevent bridge unload from closing Home Assistant’s shared mDNS responder.

## 0.1.2 (first public prerelease candidate)

- Expose each switch label as a HomeKit configured name, preserving existing service and characteristic IDs. Verified on an existing Apple Home pairing after upgrade.
- Use Home Assistant’s shared mDNS responder so the bridge can reload without disrupting other HomeKit bridges. Verify persistence across reload and Core restart.
- Package one grouped accessory with independently controlled switches, with documented installation, troubleshooting and local tests.

The 0.1.0 and 0.1.1 builds were private prototypes, not public releases.
