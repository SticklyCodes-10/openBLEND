#!/usr/bin/env python3
"""Require at least one valid native Blender project in output/."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

output = Path.cwd() / "output"
output.mkdir(exist_ok=True)
blend_files = sorted(p for p in output.rglob("*.blend") if p.is_file() and p.stat().st_size > 1024)

if not blend_files:
    print("::error::No usable .blend file found in output/. The build cannot succeed without a native Blender project.")
    sys.exit(1)

blender = shutil.which("blender")
if not blender:
    print("::error::Blender executable not found; cannot validate generated projects.")
    sys.exit(1)

failed = False
for blend in blend_files:
    print(f"Validating {blend} ({blend.stat().st_size:,} bytes)")
    try:
        result = subprocess.run(
            [
                blender, "--background", str(blend), "--python-expr",
                "import bpy; assert bpy.data.filepath; print('OPENBLEND_VALIDATION_OK', bpy.data.filepath)",
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=300,
        )
    except subprocess.TimeoutExpired as exc:
        print(f"::error::Timed out reopening {blend} in Blender.")
        if exc.stdout:
            print(exc.stdout[-12000:])
        failed = True
        continue

    print(result.stdout[-12000:])
    if result.returncode != 0 or "OPENBLEND_VALIDATION_OK" not in result.stdout:
        print(f"::error::Blender could not successfully reopen {blend} (exit {result.returncode}).")
        failed = True

if failed:
    sys.exit(1)

print(f"OPENBLEND_VALIDATION_SUCCESS: {len(blend_files)} valid Blender project(s).")
