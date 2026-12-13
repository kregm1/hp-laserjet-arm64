#!/usr/bin/env python3
"""Build a private local installer; no installation and no public upload."""
import argparse
import gzip
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from project import INSTALL_DIR, ROOT, generate_ppds, ppd_name, registry

HP_HASHES = {
    "sdtahs10.bin": "efa8a8e8c49da4f6383e20b8cd3187327f4be325dc888956aa631d61bed44cce",
    "sdtahr10.bin": "bee7e551104522f1ccb70f9d1808103d203bc9d97c4f2d1d38e6ffda3d6e2e51",
    "hp1100.ppd.gz": "44e5ccb4e16a65fdc0f85fb50e391c3ea9cd3131abc1b6ebcf5acec206478d4c",
    "hp1100w.ppd.gz": "fef4e6736df707c4971c33243df74584d6bd432e7e651c9d75a7ed701b317e25",
    "hp1100.icns": "4e57aeadfc9fd130ddadd2b9049c78f05a4ab35cd725f55db016cd5c1d4a5b50",
}


def run(args, **kw):
    subprocess.run(list(map(str, args)), check=True, **kw)


def validate_hp(directory):
    for name, digest in HP_HASHES.items():
        path = directory / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Missing or modified HP input: " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hp-dir", type=Path, help="Use these verified HP inputs without downloading")
    args = parser.parse_args()
    if platform.system() != "Darwin":
        raise SystemExit("The installer must be built on macOS with Xcode Command Line Tools.")
    meta = registry()
    version = meta["version"]
    hp = (args.hp_dir or ROOT / ".cache/hp").resolve()
    if not args.hp_dir:
        try:
            validate_hp(hp)
        except ValueError:
            run(["/bin/sh", ROOT / "vendor/p1100/fetch_hp_files.sh", hp])
    validate_hp(hp)  # Check every input, including cached inputs, on every build.
    build = ROOT / "build"
    dist = ROOT / "dist"
    build.mkdir(exist_ok=True)
    dist.mkdir(exist_ok=True)
    run([sys.executable, "-I", ROOT / "vendor/p1100/gen_tables.py", hp, build / "screens.h"])
    run(["xcrun", "clang", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-deprecated-declarations", "-arch", "arm64", "-mmacosx-version-min=11.0", "-I" + str(build), ROOT / "vendor/p1100/rastertop1102.c", "-lcups", "-o", build / "rastertohp"])
    run(["codesign", "-s", "-", "-f", build / "rastertohp"])
    ppds = build / "ppds"
    if ppds.exists():
        shutil.rmtree(ppds)
    generate_ppds(hp, ppds)
    payload = build / "payload"
    if payload.exists():
        shutil.rmtree(payload)
    (payload / "ppds").mkdir(parents=True)
    for name, source in [("rastertohp", build / "rastertohp"), ("printer.icns", hp / "hp1100.icns"), ("LICENSE", ROOT / "LICENSE"), ("README.txt", ROOT / "packaging/README.txt")]:
        shutil.copyfile(source, payload / name)
        (payload / name).chmod(0o755 if name == "rastertohp" else 0o644)
    for source in (ROOT / "packaging/support").glob("*.sh"):
        shutil.copyfile(source, payload / source.name)
        (payload / source.name).chmod(0o755)
    rows = []
    for model in meta["models"]:
        raw = ppds / ppd_name(model)[:-3]
        zipped = payload / "ppds" / ppd_name(model)
        zipped.write_bytes(gzip.compress(raw.read_bytes(), mtime=0))
        zipped.chmod(0o644)
        rows.append("\t".join([model["id"], ppd_name(model), "1" if "socket" in model["transports"] else "0"]))
    (payload / "model-map.tsv").write_text("\n".join(rows) + "\n")
    (payload / "model-map.tsv").chmod(0o644)
    validation = build / "validation-root" / INSTALL_DIR.lstrip("/")
    validation.parent.mkdir(parents=True, exist_ok=True)
    if validation.is_symlink():
        validation.unlink()
    validation.symlink_to(payload)
    for ppd in sorted(ppds.glob("*.ppd")):
        run(["cupstestppd", "-W", "all", "-R", build / "validation-root", ppd])
    for script in (ROOT / "packaging/scripts").iterdir():
        script.chmod(0o755)
    run(["pkgbuild", "--root", payload, "--scripts", ROOT / "packaging/scripts", "--identifier", "local.hp.p1100.arm64", "--version", version, "--install-location", INSTALL_DIR, "--ownership", "recommended", build / "component-raw.pkg"])
    run([sys.executable, "-I", ROOT / "tools/clean_component.py", payload, build / "component-raw.pkg", build / "component.pkg"])
    resources = build / "resources"
    resources.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "packaging/README.txt", resources / "README.txt")
    distribution = build / "distribution.xml"
    distribution.write_text('''<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
  <title>HP P1100 Series ARM64</title>
  <readme file="README.txt" mime-type="text/plain"/>
  <options customize="never" require-scripts="false" hostArchitectures="arm64"/>
  <domains enable_localSystem="true" enable_currentUserHome="false" enable_anywhere="false"/>
  <volume-check><allowed-os-versions><os-version min="11.0"/></allowed-os-versions></volume-check>
  <choices-outline><line choice="default"/></choices-outline>
  <choice id="default" title="HP P1100 ARM64"><pkg-ref id="local.hp.p1100.arm64"/></choice>
  <pkg-ref id="local.hp.p1100.arm64" version="''' + version + '''" onConclusion="none">component.pkg</pkg-ref>
</installer-gui-script>
''')
    target = dist / ("HP-P1100-ARM64-" + version + ".pkg")
    run(["productbuild", "--distribution", distribution, "--resources", resources, "--package-path", build, target])
    run(["codesign", "--verify", "--strict", build / "rastertohp"])
    print("LOCAL PRIVATE INSTALLER: " + str(target))
    print("Contains HP data. Excluded from the public source repository and releases.")


if __name__ == "__main__":
    main()
