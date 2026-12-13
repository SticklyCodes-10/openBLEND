#!/usr/bin/env python3
"""Render a bounded preview of the saved .blend outside the OpenCode session.

GitHub-hosted runners are headless and may not expose an EGL-capable GPU.
Prefer Cycles on the CPU so preview generation does not initialize EEVEE's
EGL/OpenGL context. The workflow also installs Mesa/EGL libraries for scenes
or Blender builds that require them.
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

output_dir = Path("output").resolve()
output_dir.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene

if scene.camera is None:
    print("::error::The saved Blender scene has no active camera; cannot render preview.")
    sys.exit(1)

available_engines = {
    item.identifier
    for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
}

if "CYCLES" in available_engines:
    # Explicit CPU rendering avoids EEVEE/EGL initialization on headless CI.
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = max(1, min(scene.cycles.samples or 16, 16))
    scene.cycles.use_denoising = False
elif "BLENDER_EEVEE_NEXT" in available_engines:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in available_engines:
    scene.render.engine = "BLENDER_EEVEE"
else:
    print("::error::No supported Blender render engine is available.")
    sys.exit(1)

scene.render.resolution_x = min(scene.render.resolution_x or 1280, 1280)
scene.render.resolution_y = min(scene.render.resolution_y or 720, 720)
scene.render.resolution_percentage = min(scene.render.resolution_percentage, 75)
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(output_dir / "preview.png")
scene.render.use_file_extension = True

print(f"OPENBLEND_RENDER_START: {scene.render.engine} -> {scene.render.filepath}", flush=True)
bpy.ops.render.render(write_still=True)

preview = output_dir / "preview.png"
if not preview.is_file() or preview.stat().st_size < 1024:
    print("::error::Blender render completed without producing a usable output/preview.png.")
    sys.exit(1)

print(f"OPENBLEND_RENDER_OK: {preview} ({preview.stat().st_size:,} bytes)", flush=True)
