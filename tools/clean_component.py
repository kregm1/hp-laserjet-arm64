#!/usr/bin/env python3
"""Normalize the local component payload to root:wheel, without AppleDouble files."""
import gzip
import importlib.util
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

base = Path(__file__).resolve().parents[1]
root, raw, final = map(Path, sys.argv[1:4])
work = base / "build/clean-component"
if work.exists():
    shutil.rmtree(work)
subprocess.run(["/usr/sbin/pkgutil", "--expand", str(raw), str(work)], check=True)
spec = importlib.util.spec_from_file_location("mkpayload", base / "vendor/p1100/mkpayload.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
allowed = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789./_-+"
module.mtree_escape = lambda p: "".join(chr(b) if b in allowed else "\\%03o" % b for b in p.encode())
module.SYSTEM_DIRS = {".": (0o755, 0, 0)}  # '.' is our new install directory.
mtree, bomlist = base / "build/payload.mtree", base / "build/payload.bomlist"
module.main(str(root), str(mtree), str(bomlist))
payload = subprocess.check_output(["/usr/bin/tar", "--format", "odc", "--no-xattrs", "--no-mac-metadata", "-cf", "-", "@" + str(mtree)], env={"PATH":"/usr/bin:/bin:/usr/sbin:/sbin", "COPYFILE_DISABLE":"1"})
(work / "Payload").write_bytes(gzip.compress(payload, mtime=0))
(work / "Bom").unlink()
subprocess.run(["/usr/bin/mkbom", "-i", str(bomlist), str(work / "Bom")], check=True)
tree = ET.parse(work / "PackageInfo")
info = tree.getroot().find("payload")
info.set("numberOfFiles", str(len(bomlist.read_text().splitlines())))
info.set("installKBytes", str((len(payload) + 1023) // 1024))
tree.write(work / "PackageInfo", encoding="UTF-8", xml_declaration=True)
subprocess.run(["/usr/bin/xattr", "-cr", str(work)], check=True)
if final.exists():
    final.unlink()
subprocess.run(["/usr/sbin/pkgutil", "--flatten", str(work), str(final)], check=True)
assert not any(Path(p).name.startswith("._") for p in subprocess.check_output(["/usr/bin/lsbom", "-s", str(work / "Bom")], text=True).splitlines())
