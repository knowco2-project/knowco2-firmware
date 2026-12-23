# KC2-01 USB bench test

Use a spare Feather ESP32-S3 Reverse TFT with an **SCD41**. Keep a working monitor unchanged for comparison. The manufacturing cycle erases the target, writes station records and can allocate a product serial. Back up any settings, calibration and identity privately. Record the current firmware, runtime, HWID, sensor serial and recovery image before erasing. Use an isolated test network and test credentials.

## Prepare the Mac

1. Use the [Mac flasher and its rebuild instructions](https://github.com/knowco2-project/knowco2-flasher/pull/17). The check below targets its USB data verifier at commit `688f5088ca45`. Connect one test board with a known data cable.
2. For this engineering run, select **CircuitPython 10.3.2** and **Adafruit source bundle 20261222** if offered. The previously tested **20261112** bundle also includes SCD4X 1.4.13. Record the actual pair. The online list can change. Keep the existing working runtime on the reference device.
3. Click **Prepare all recommended inputs**. After preparation finishes, on the KnowCO2 card click **Choose source ZIP…** and choose `KnowCO2-bench-<12 hex digits>.zip` last. The flasher compiles this source itself. Keep the ZIP intact. The complete repository, CP11 kit and security experiment are different inputs.
4. Verify **Local override**, the filename and a firmware value ending in `+<the same 12 digits>` before confirming erase. The catalog heading alone can refer to a previous release. All five inputs and the storage check must pass. Stop on a mismatch or capacity warning. Do not relax the reserve or USB checks.

The flasher chooses its own source libraries. Its default 10.2.1 / 20260520 bundle uses SCD4X 1.4.11 through the migration path. The firmware repository's 10.2.1 lock separately replaces that component with 1.4.13. These are distinct builds. The application commit alone cannot identify the runtime, libraries or final compiled bytes. Keep the flasher manifest with the test record.

## Pass criteria

- Complete exact-board identification, sensor self-test, three samples, display initialization and A/B/C checks. Follow the reset and eject prompts. Keep **B released** on the final boot. Holding B at reset starts maintenance mode and disables the USB data endpoint.
- Require the flasher to confirm board, HWID, sensor model and serial, firmware and runtime, then **two advancing sensor samples**, **PASS** and **SAFE TO UNPLUG**. A working TFT alone cannot resolve a timeout near 94%. Record the last successful step, error, run ID and timestamps if it stalls. Keep logs private until credentials and identifiers have been removed.
- From the readings screen tap **C** once. Verify the 12 digits after **FW** against the ZIP filename, the **CP** line against the chosen runtime and the sensor ID and QR on screen. The full Git commit is `firmware_commit` in USB `hello`, USB `status.get` identity and HTTP `/status`. An unstamped source copy shows `unversioned`. Rebuild the ZIP if you see this.
- Cycle Text, Big CO₂ and Graph with B. Check new readings about every five seconds in normal mode, readable digits and warning rows, and that the QR still scans. Change a harmless setting and cold-boot on external USB power. Check persistence, sensor readings, ID and commit again. Try Wi-Fi reconnect and a one-hour run away from the computer.
- Clear the local source override and confirm the approved station inputs before any production work. Keep test records separate. To recover, use the known-good runtime and matching app and library set. Restore only the test board's own data. Leave SCD43 qualification and the optional CP11 comparison for separate runs.

## Rebuild a source ZIP

From a clean checkout at the **PR head** intended for installation, run the following commands. Each build writes a new ZIP in `dist/`. Use a fresh output directory for a repeat build of the same commit.

```sh
git rev-parse HEAD
python3 tools/build_flasher_source.py
```

Git expands the full commit in the archive. The builder also adds the short SHA to the version literal checked by the flasher, so a different build with the same development version fails USB verification. It excludes local settings, the OTA test key, development tools and precompiled libraries. It never contacts a device.

## Scope of this integration

| PR | What changes on this branch |
| --- | --- |
| #22, #26 | Signed-only OTA checks, staging and rollback protections. The USB build trusts no OTA key. Customer release publishing is disabled. |
| #23 | Explicit SCD4x variant detection and changes to calibration, restart and low-power handling. The station still targets SCD41. |
| #24 | Button queue and hold fixes, plus virtual input replay. |
| #25 | USB receive and identity fixes already on main. |
| #27 | Five-digit ppm readings and battery/sensor warning layout. |
| #28 | Optional energy observation and MQTT example, disabled by default. No power estimates without a measured profile. |
| #29 | Request and credential checks, on-screen code, password migration and factory reset. Raw Python and URL updates stay disabled. |
| #30 | Splash, board identity and runtime reporting compatibility, plus a separate CP11 experiment. |

**USB only.** The separate signed OTA fixture exceeds the conservative peak storage budget with this integration. Do not upload this source ZIP to the portal, provision the public test key or reduce the staging reserve. See the [release blockers](../releases/1.0.0-readiness.md).
