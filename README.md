# Spoolman Picker

Choose a roll from Spoolman on the **stock Snapmaker U1 touchscreen**. Open **Filament Details → Type → Spoolman** to see the colour, remaining weight and tool assignment for each roll. You can assign an untagged roll without opening a browser or writing an RFID tag.

![Spoolman tab on the U1 with seven rolls and four tool assignments](docs/native.png)

**Experimental prerelease for Bespok3D Staging.** Tested on one Snapmaker U1 running firmware **2.2.0.262_20261207151246**. Other builds are disabled by default, even if they also say 2.2.0.

## Before installing

- Install and connect [Spoolman Bridge](https://github.com/Bespok3d/spoolman-klipper-helper) to your Spoolman server.
- Select the stock touchscreen. Disable the picker before switching to HelixScreen or updating firmware.
- Use Bespok3D daemon 0.12.24 or newer and U1 Jinni 0.2.0 or newer. The plugin needs root access to mount a temporary copy of the GUI.
- Wait for the printer to be idle. Changing the plugin setting restarts the display.

## Install

Download the signed **.b3** from [GitHub Releases](https://github.com/AgentKosticka/u1-spoolman-picker/releases). Use the local package installer in a compatible Bespok3D build. If the plugin appears in the Staging catalog, look for **Spoolman Picker** under **Filament**. The first release is subject to maintainer review.

Publisher fingerprint: <code>3C08 B9BE 917C 6FB8 DECB 2BCA 9D81 010E D4EF B824</code> · [Public key](publisher.asc)

## Assign a roll

1. Load the physical roll. On the printer, tap the filament strip and the pencil on an editable tool.
2. Tap **Type → Spoolman**. Choose the roll by its Spoolman ID.
3. Choose the destination tool and tap **Confirm**. Check the tool number before confirming. The picker changes tracking and material metadata. It does not physically load filament.
4. Tap **Check result**. If the request is still processing, tap **Refresh**. After **Assigned**, use the top-left arrow to see the updated details. No extra Save is needed.

| Tool 4 with spool 7 | Tool 4 after restoring spool 5 |
| --- | --- |
| ![Blue Alzament PLA Basic](docs/tool4-7.png) | ![Orange FlashForge PLA Matte](docs/tool4-5.png) |

These are captures from the printer during a live assignment test. The network address strip is omitted.

**T1 to T4** match the numbers printed on the screen. Klipper calls these T0 to T3. A question mark marks a possible match from the bridge. The picker does not bind or overwrite tags. The first 64 nonempty, nonarchived rolls are available. Reopen the tab to read the latest 15-second inventory cache. Names are shortened and multicolour rolls show their first colour.

## Disable or remove

In Bespok3D, open **Manage** for this plugin. Set **Spoolman tab** to **disabled** to keep the package installed, or uninstall it to remove the startup hook. Both restore the original screen and leave Spoolman Bridge and its assignments intact.

The startup hook runs after the screen selector. It checks the firmware version, full build and SHA-256 of the installed GUI. It waits up to two minutes for Moonraker and the stock screen, checks that the printer is idle and builds a verified copy in RAM. The supervisor bind-mounts that copy over /usr/bin/gui. The on-disk executable stays unchanged. If the worker or GUI exits, the supervisor detaches the mount. A reboot reapplies the picker only if it is enabled and passes the checks.

## Troubleshooting

- **Missing tab**: Check the firmware build, screen selection and Spoolman Bridge. On the printer, inspect /userdata/bespok3d/var/log/u1-spoolman-picker.log.
- **Missing tag matches after boot**: If the bridge queried Spoolman before Wi-Fi connected, wait for the connection and rescan tags through the bridge. Check the active tracking spool afterward.
- **Unknown SET_LANE_FILAMENT_NAME**: Some bridge installations issue this warning when AFC is absent. Check the assignment in Spoolman and the tool details.
- **Emergency stop**: While idle, run the following over SSH to stop the picker and remove only its startup link. Uninstall through Bespok3D before reinstalling.

~~~sh
cd /userdata/bespok3d/etc/init.d/autostart
./s95u1-spoolman-picker stop && unlink s95u1-spoolman-picker
~~~

## Review and build

The [package](package) contains the manifest, supervisor, bridge adapter and a compact binary delta. No complete printer executable is distributed. The native extension is in [native.c](native.c). See [build and verification notes](docs/build.md) for reproduction and the hardware test record.

Independent community project. Please include the firmware build and plugin version in [bug reports](https://github.com/AgentKosticka/u1-spoolman-picker/issues). Remove network addresses, tag identifiers and credentials from logs.
