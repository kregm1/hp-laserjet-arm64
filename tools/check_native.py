#!/usr/bin/env python3
"""Structural codec checks with original synthetic data, no HP download."""
import struct
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
b = root / "build/ci"
for pages, compression, copies, options in [(1, 401, 1, ""), (1, 1, 2, "copies=2"), (3, 401, 1, "sides=two-sided-long-edge")]:
    raster = subprocess.check_output([str(b / "make_fixture"), str(pages), str(compression), str(copies)])
    result = subprocess.run([str(b / "rastertohp-host"), "1", "user", "synthetic", str(copies), options], input=raster, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={"LANG":"en_US.UTF-8"}, check=True, timeout=30)
    data = result.stdout
    pos = data.index(b"JZJZ") + 4
    types = []
    while data[pos:pos + 2] != b"\x1b%":
        size, typ, count, reserved, signature = struct.unpack_from(">IIIHH", data, pos)
        assert size >= 16 and pos + size <= len(data)
        types.append(typ)
        pos += size
    expected_pages = pages + 1 if pages == 3 else pages
    assert types.count(2) == types.count(3) == expected_pages
    assert types[0] == 0 and types[-1] == 1 and 5 in types
    assert b"@PJL EOJ" in data[pos:]
    if pages == 3:
        assert types.count(11) == 1
    for bad in [b"", b"not a raster", raster[:2000]]:
        invalid = subprocess.run([str(b / "rastertohp-host"), "1", "user", "bad", "1", ""], input=bad, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        assert invalid.returncode != 0 and b"ERROR:" in invalid.stderr
print("Native codec: simplex, copies, both quality encodings, odd-page manual duplex and invalid-input checks passed (synthetic data).")
