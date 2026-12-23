#!/usr/bin/env python3
"""Build a commit-specific source ZIP for the KnowCO2 Flasher. No board I/O."""
from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
import re
import subprocess
import zipfile

if __package__:
    from .build_device_image import clean_revision, validate_trust_source
else:
    from build_device_image import clean_revision, validate_trust_source

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ("boot.py", "code.py", "knowco2", "assets", "LICENSE", "THIRD_PARTY_NOTICES.md")
VERSION = "knowco2/version.py"


def build(root: Path, output_dir: Path) -> Path:
    revision = clean_revision(root)
    # Read only committed paths. Exclude settings, host bytecode, test fixtures,
    # build tools and precompiled libraries.
    raw = subprocess.check_output(
        ["git", "archive", "--format=zip", revision, "--", *INPUTS], cwd=root)
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as source:
        for item in source.infolist():
            if item.is_dir():
                continue
            name = item.filename
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("Unexpected symlink: " + name)
            if name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
                name = "assets/legal/" + name
            elif not name.endswith((".py", ".bmp", ".pack")):
                raise ValueError("Unexpected device input: " + name)
            if name in files:
                raise ValueError("Duplicate device input: " + name)
            files[name] = source.read(item)
    version = files[VERSION].decode("utf-8")
    if 'FIRMWARE_COMMIT = "' + revision + '"' not in version.splitlines():
        raise ValueError("Git did not stamp the expected commit in version.py")
    # The flasher parses a literal and checks that same value over USB.
    # A stale device with the same development version must fail verification.
    version, count = re.subn(r'^FIRMWARE_VERSION = "([0-9A-Za-z.-]+)"$',
                             lambda m: 'FIRMWARE_VERSION = "' + m[1] + '+' + revision[:12] + '"',
                             version, flags=re.M)
    if count != 1:
        raise ValueError("Expected one literal development version")
    files[VERSION] = version.encode("utf-8")
    for name in ("boot.py", "code.py", "assets/splash.bmp", "knowco2/usb_api.py"):
        if not files.get(name):
            raise ValueError("Missing required device file: " + name)
    validate_trust_source(files["knowco2/ota_trust.py"], require_unprovisioned=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / ("KnowCO2-bench-" + revision[:12] + ".zip")
    with zipfile.ZipFile(path, "x") as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    path = build(ROOT, args.output_dir)
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path)
