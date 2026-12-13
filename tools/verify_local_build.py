#!/usr/bin/env python3
"""Verify a private local installer and twelve real PPDs without installing/printing."""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from project import INSTALL_DIR, ROOT, ppd_name, registry

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--pdf", required=True, type=Path, help="Local test PDF; no physical jobs are submitted")
parser.add_argument("--hp-reference", type=Path, help="Optional installed HP x86_64 filter for byte comparison (needs Rosetta)")
args = parser.parse_args()
build = ROOT / "build"
unpacked = build / "verified-package"
if unpacked.exists():
    shutil.rmtree(unpacked)
meta = registry()
package = ROOT / "dist" / ("HP-P1100-ARM64-" + meta["version"] + ".pkg")
subprocess.run(["pkgutil", "--expand-full", str(package), str(unpacked)], check=True)
info_path = next(unpacked.rglob("PackageInfo"))
info = ET.parse(info_path).getroot()
assert info.attrib["install-location"] == INSTALL_DIR
assert info.attrib["identifier"] == "local.hp.p1100.arm64"
payload = info_path.parent / "Payload"
binary = payload / "rastertohp"
assert binary.read_bytes() == (build / "rastertohp").read_bytes()
assert subprocess.check_output(["lipo", "-archs", str(binary)]).strip() == b"arm64"
subprocess.run(["codesign", "--verify", "--strict", str(binary)], check=True)
for row in subprocess.check_output(["lsbom", str(info_path.parent / "Bom")], text=True).splitlines():
    assert row.split("\t")[2] == "0/0", row
assert not list(payload.rglob("._*"))
assert len(list((payload / "ppds").glob("*.ppd.gz"))) == 12
results = []
raster = build / "software-verification.ras"
try:
    for model in meta["models"]:
        ppd = build / "ppds" / ppd_name(model)[:-3]
        assert gzip.decompress((payload / "ppds" / ppd_name(model)).read_bytes()) == ppd.read_bytes()
        with raster.open("wb") as dst:
            subprocess.run(["cupsfilter", "-p", str(ppd), "-m", "application/vnd.cups-raster", "-o", "PageSize=A4", str(args.pdf.resolve())], stdout=dst, stderr=subprocess.PIPE, check=True, timeout=60)
        with raster.open("rb") as src:
            result = subprocess.run([str(binary), "1", "user", "software compatibility test", "1", "PageSize=A4"], stdin=src, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={"PPD":str(ppd), "LANG":"en_US.UTF-8"}, check=True, timeout=30)
        assert b"JZJZ" in result.stdout and b"@PJL EOJ" in result.stdout and len(result.stdout) > 2000
        compared = False
        if args.hp_reference:
            with raster.open("rb") as src:
                reference = subprocess.run([str(args.hp_reference), "1", "user", "software compatibility test", "1", "PageSize=A4"], stdin=src, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ, PPD=str(ppd), DEVICE_URI="file:///dev/null"), check=True, timeout=15)
            assert result.stdout == reference.stdout, "HP output differs for " + model["id"]
            compared = True
        results.append({"model":model["id"],"software_pipeline":"pass","compared_byte_for_byte_to_hp":compared,"print_stream_bytes":len(result.stdout),"print_stream_sha256":hashlib.sha256(result.stdout).hexdigest(),"physical_test_this_run":False})
        print("PASS " + model["id"] + (" (HP reference bytes identical)" if compared else ""), flush=True)
finally:
    raster.unlink(missing_ok=True)
report={"version":meta["version"],"package_sha256":hashlib.sha256(package.read_bytes()).hexdigest(),"installed_or_printed":False,"results":results,"note":"Model PPD/rendering/encoding checks do not replace physical hardware tests. Prior P1102 USB hardware verification is documented in README."}
(build / "local-verification.json").write_text(json.dumps(report,indent=2)+"\n")
print("PASS: package architecture, ownership, twelve profiles and local PDF-to-ZJS checks.")
