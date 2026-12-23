# KnowCO2 Firmware — CircuitPython

> **1.0.0 integration / development only.** See [release blockers and test boundaries](docs/releases/1.0.0-readiness.md). No customer release or device update is approved; legacy unsigned publication is disabled on this branch.
> **Optional experiment — CircuitPython 11.0.0-beta.0, bench devices only.**
> [Reverse TFT test kit, display comparison and rollback instructions](bench/circuitpython11/README.md).
> The release installation instructions below describe the production baseline.

KnowCO2-authored firmware is licensed under [MIT](LICENSE). Bundled dependencies remain under their respective upstream licenses; see [LICENSING.md](LICENSING.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

> **Bench installation.** Use a spare device and a physical USB install for
> this integration. Normal builds trust no OTA key. The historical
> [security fixture](SECURITY_TESTING.md) is a separate test with a publicly
> known key and must stay off normal bench devices.

## Overview

The KnowCO2 firmware runs on [CircuitPython](https://circuitpython.org) on the **Adafruit Feather ESP32-S3 Reverse TFT**. It reads CO₂, temperature, and humidity from an SCD40/SCD41 or SCD30 sensor and displays them locally while optionally publishing to MQTT and cloud services.

SCD43 is under evaluation: command-level compatibility tests and explicit model
identification are included, but physical compatibility is not yet verified.
See the [two-unit SCD43 validation procedure](docs/scd43-validation.md).
The candidate pins upstream Adafruit SCD4X 1.4.13 for complete installs;
[driver strategy and upgrade compatibility](docs/scd4x-driver-strategy.md)
explain why no separate SCD43 driver is needed.

---

## Installing on Your Device

This branch is for USB bench testing. Back up settings, identity and
calibration before flashing. A manufacturing flash can erase the entire
device. Use the USB flasher with this branch’s bench image. Downloading
an existing published release installs a different build.

The repository’s [dependency lock](dependencies/firmware-build-lock.json)
describes an engineering profile for CircuitPython 10.2.1. Record the actual
runtime, libraries and firmware commit used for each flash. Keep any working
10.3.2 device as a reference and avoid downgrading it to match the old lock.
For service access, hold physical button **B** at power-up or reset to show
the `KNOWCO2` volume. Eject it before rebooting.

## Fast onboarding

Connect to the WPA-protected `knowco2-…` setup network and open
`http://192.168.4.1`. The Fast device setup card saves Wi-Fi and can also
accept the 8-character, one-time code created in the signed-in cloud portal.
The app path sends a high-entropy activation token to the same local API.

The browser/app never receives the permanent device secret. The device leaves
AP mode only after returning a complete response, redeems the temporary claim
at the fixed `https://api.knowco2.com/v1/devices/activate` endpoint, stores the
returned `cloud_device_id` and secret, then continues to use the existing
HMAC-authenticated `/v1/ingest` protocol. A failed Wi-Fi connection restores
the setup AP. A power loss before activation clears the RAM-only claim, so the
user must create a new one-time code.

Local API v1 routes are JSON and intentionally do not enable wildcard CORS on
writes:

| Route | Purpose |
|---|---|
| `GET /api/v1/info` | Secret-free identity, capability, Wi-Fi, and cloud state |
| `GET/PATCH /api/v1/settings` | Public settings only; credentials are excluded |
| `POST /api/v1/wifi` | Write-only WPA/WPA2 credentials |
| `POST /api/v1/cloud/claim` | Write-only one-time cloud credential |
| `POST /api/v1/onboarding` | Atomic browser/app Wi-Fi plus optional cloud setup |
| `POST /api/v1/cloud/enabled` | Explicitly enable or disable uploads |
| `POST /api/v1/cloud/credentials/forget` | Forget local credentials only; does not release cloud ownership |
| `POST /api/v1/factory-reset` | Erase all stored settings and secrets, then reboot into setup mode; needs the on-screen unlock code |

Provisioning writes are allowed on the physical setup AP. On a shared STA
network they require both the configured admin password and the temporary
physical-unlock window.

State-changing requests (`POST`/`PATCH`) take settings from the body.
The signed uploader uses a routing flag and separate credential headers.
Credentials in a query string are rejected. Incomplete request headers
and headers over 4 KiB on writes return `431`.

## Security model

- **Physical presence.** Holding **A** + **B** for 3 seconds opens a 5-minute
  window and shows a one-time 6-digit code on the screen. Firmware installs
  and factory reset must quote that code, so only someone who can see the
  device can use the window. Five wrong codes close it.
- **Settings password.** New passwords use salted hashes. On first boot,
  legacy plaintext values migrate when hashing and storage are available.
  Shared-network settings writes need both a configured password and the
  unlock window. Repeated wrong passwords trigger a lockout of 1–15 minutes.
  An A + B hold clears the lock.
- **Factory reset.** Hold A + B, open `/update`, enter the code and choose
  *Erase & reset*. This is the recovery path for a forgotten settings password
  and the way to wipe a unit before it changes hands.
- **What physical access can still reach.** `settings.json` on the device holds
  Wi-Fi and service credentials in cleartext, and the maintenance boot (B held
  at power-up) exposes it over USB. On networks you do not control, give the
  device a guest or IoT network rather than the main Wi-Fi password.
- **`settings.json` is device state, not source.** It is git-ignored and
  excluded from release packages; never copy one between devices.

---

## Repository Layout

```
knowco2-firmware/
├── code.py              # Entry point — boot sequence and main loop
├── boot.py              # Runs at power-up (USB drive mode, display init)
├── settings.json        # User settings (created automatically on first boot)
├── assets/
│   └── splash.bmp       # Boot logo
├── knowco2/             # Firmware package
│   ├── version.py       # Firmware version string
│   ├── config.py        # Constants and thresholds
│   ├── state.py         # Shared runtime state
│   ├── runtime.py       # Module registry and main-loop orchestration
│   ├── helpers.py       # Utilities
│   ├── battery.py       # Battery monitor (MAX17048)
│   ├── crypto.py        # Device ID / token helpers
│   ├── ids.py           # Hardware identity
│   ├── settings.py      # Persistent settings read/write
│   ├── sensors/         # Sensor drivers (SCD4x, SCD30, base class)
│   ├── net/             # WiFi, NTP
│   ├── telemetry/       # Cloud publish, MQTT
│   ├── ui/              # Display widgets and screen logic
│   └── web/             # HTTP portal, OTA update handler
└── lib/                 # Third-party CircuitPython libraries (see below)
```

---

## Continuous integration

All GitHub Actions jobs for this repository run on the project's **ephemeral AWS CodeBuild GitHub Actions runner**, not on shared GitHub-hosted `ubuntu-latest`, `macos-*`, or `windows-*` runners.

The required runner label is:

```text
codebuild-knowco2-firmware-${{ github.run_id }}-${{ github.run_attempt }}
```

This applies to pull-request CI, scheduled dependency monitoring, and release builds. The CodeBuild environment is created for the individual Actions run and is discarded afterward. Workflow changes must preserve this runner policy unless the project's CI architecture is deliberately changed and reviewed.

`tools/check_ci_runner_policy.py` is executed by CI and fails if a workflow job falls back to a GitHub-hosted runner or another unapproved runner label. The OTA staged-install test intentionally writes to root-level paths to emulate the CircuitPython filesystem; it therefore runs directly inside the disposable CodeBuild environment rather than inside a GitHub Actions job container.

---

## Dependencies

All libraries in `lib/` are from the official [Adafruit CircuitPython Bundle](https://github.com/adafruit/Adafruit_CircuitPython_Bundle) (MIT licensed). The pre-compiled `.mpy` snapshot shipped in this repo targets **CircuitPython 10.x**. You can also install them yourself with [`circup`](https://github.com/adafruit/circup):

```
circup install adafruit_scd4x adafruit_scd30 adafruit_max1704x \
               adafruit_minimqtt adafruit_requests adafruit_ntp \
               adafruit_httpserver adafruit_display_text adafruit_miniqr \
               adafruit_connection_manager adafruit_ticks adafruit_hashlib \
               adafruit_register adafruit_stcc4
```

| Library                       | Purpose                         |
|-------------------------------|---------------------------------|
| `adafruit_scd4x`              | SCD40 / SCD41 CO₂ sensor driver |
| `adafruit_scd30`              | SCD30 CO₂ sensor driver         |
| `adafruit_stcc4`              | stcc4 CO₂ sensor driver         |
| `adafruit_max1704x`           | Battery fuel-gauge (MAX17048)   |
| `adafruit_minimqtt`           | MQTT client                     |
| `adafruit_requests`           | HTTP client                     |
| `adafruit_ntp`                | NTP time sync                   |
| `adafruit_httpserver`         | Local web portal                |
| `adafruit_display_text`       | TFT text rendering              |
| `adafruit_miniqr`             | QR code generation              |
| `adafruit_connection_manager` | Socket pool helper              |
| `adafruit_ticks`              | Tick/timeout utilities          |
| `adafruit_hashlib`            | SHA / HMAC for cloud auth       |
| `adafruit_register`           | I²C register helpers            |

---

## Physical buttons

All customer instructions and on-device/web interfaces use the enclosure
labels **A**, **B**, and **C**:

| Physical control | Action |
|---|---|
| A | Toggle °C / °F |
| B | Cycle display mode (Text → Big CO₂ → Graph) |
| C (short press) | Toggle the measurement and network-information screens |
| C (hold about 2 seconds) | Switch between setup access-point and Wi-Fi client modes |
| A + B (hold about 3 seconds) | Unlock firmware update / factory reset for 5 minutes and show the one-time code |
| B held during power-up/reset | Show the `KNOWCO2` service volume for maintenance |

For firmware contributors only, the internal board-pin mapping is A =
`board.D0`, B = `board.D1`, and C = `board.D2`. Do not expose those pin names
in customer-facing text.

---

## OTA Updates

Normal bench builds have no OTA verification key. Install this build over
USB. Only explicitly provisioned, isolated test builds can accept a matching
signed ZIP. Unsigned ZIP files, standalone Python files and URL installs are
disabled. The ZIP upload cap is 400,000 bytes and the device also checks
available staging space.

On a provisioned device hold **A + B** for 3 seconds, open
`http://knowco2-XXXX.local/update` and enter the six-digit code shown on the
device. Wi-Fi client mode always requires a configured settings password.
On the setup AP, enter it when configured. Use an isolated network because
the local portal uses HTTP. Each upload that reaches storage consumes the
code, even if the package fails verification.

---

## License

KnowCO2-authored firmware is MIT licensed — see the canonical [MIT license text](LICENSE) and the [licensing map](LICENSING.md).

The versioned `lib-*-release/` directory contains pre-compiled Adafruit CircuitPython libraries distributed under their respective upstream licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the bundled-component inventory, copyright notices, license terms, and source locations.

Product-facing names are defined in [PRODUCT_NAMING.md](PRODUCT_NAMING.md).
