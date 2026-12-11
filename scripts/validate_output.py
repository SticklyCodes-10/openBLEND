#!/usr/bin/env python3
"""Report generated Blender project files and verify them with Blender."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

root = Path.cwd()
output = root / "output"
output.mkdir(exist_ok=True)
blend_files = sorted(output.rglob("*.blend"))

if not blend_files:
    print("::warning::No .blend file was found in output/.")
    sys.exit(0)

blender = shutil.which("blender")
if not blender:
    print("::error::Blender executable not found.")
    sys.exit(1)

failed = False
for blend in blend_files:
    print(f"Validating {blend}")
    result = subprocess.run(
        [
            blender, "--background", str(blend), "--python-expr",
            "import bpy; print('OPENBLEND_VALIDATION_OK', bpy.data.filepath)",
        ],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=180,
    )
    print(result.stdout[-12000:])
    if result.returncode != 0 or "OPENBLEND_VALIDATION_OK" not in result.stdout:
        print(f"::error::Blender could not open {blend}")
        failed = True

if failed:
    sys.exit(1)

print(f"Validated {len(blend_files)} Blender project(s).")
