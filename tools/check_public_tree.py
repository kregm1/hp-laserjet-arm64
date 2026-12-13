#!/usr/bin/env python3
"""Audit the staged Git tree before creating a publishable source archive."""
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
names = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode().split("\0")
blocked = []
files = [n for n in names if n]
if not files:
    raise SystemExit("Stage the public source files first.")
for name in files:
    path = Path(name)
    if any(part in {".cache", "build", "dist", "hp", "__pycache__"} for part in path.parts) or path.suffix.lower() in {".bin", ".icns", ".pkg", ".dmg", ".ppd", ".gz", ".zjs", ".ras", ".pdf", ".zip"} or path.name == "screens.h":
        blocked.append(name + ": build/HP data or binary artifact")
        continue
    data = subprocess.check_output(["git", "-C", str(root), "show", ":" + name])
    personal_prefix = b"/" + b"Users/"
    if b"\0" in data or personal_prefix in data or re.search(rb"-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}", data):
        blocked.append(name + ": binary, personal path or credential pattern")
if blocked:
    raise SystemExit("Public-tree check FAILED:\n" + "\n".join(blocked))
print("Public-tree check PASS: " + str(len(files)) + " source files; no staged HP assets, compiled packages, personal paths or credential patterns.")
