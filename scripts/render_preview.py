#!/usr/bin/env python3
"""Render a bounded preview of the saved .blend outside the OpenCode session."""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

output_dir = Path("output").resolve()
output_dir.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene

if scene.camera is None:
    print("OPENBLEND_RENDER_SKIPPED: scene has no active camera")
    sys.exit(0)

# Prefer Eevee for a predictable CPU preview; otherwise retain the current engine.
available_engines = {
    item.identifier
    for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
}
if "BLENDER_EEVEE_NEXT" in available_engines:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in available_engines:
    scene.render.engine = "BLENDER_EEVEE"
elif scene.render.engine == "CYCLES":
    scene.cycles.samples = min(scene.cycles.samples, 24)
    scene.cycles.use_denoising = False

scene.render.resolution_x = min(scene.render.resolution_x or 1280, 1280)
scene.render.resolution_y = min(scene.render.resolution_y or 720, 720)
scene.render.resolution_percentage = min(scene.render.resolution_percentage, 75)
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(output_dir / "preview.png")
scene.render.use_file_extension = True

print(f"OPENBLEND_RENDER_START: {scene.render.engine} -> {scene.render.filepath}", flush=True)
bpy.ops.render.render(write_still=True)
print("OPENBLEND_RENDER_OK", flush=True)
