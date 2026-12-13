#!/usr/bin/env python3
"""Inventory every project asset and prepare image attachments for OpenCode."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path.cwd().resolve()
ASSETS = ROOT / "assets"
MANIFEST = ASSETS / "ASSET_MANIFEST.md"
IMAGE_LIST = ROOT / ".openblend_image_files.txt"

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
MODEL_EXTENSIONS = {".blend", ".fbx", ".obj", ".glb", ".gltf", ".stl", ".usd", ".usdz", ".ply", ".dae", ".abc"}
TEXTURE_EXTENSIONS = {".tga", ".exr", ".hdr", ".dds", ".ktx", ".ktx2"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".flac", ".aiff", ".m4a"}
DOCUMENT_EXTENSIONS = {".pdf", ".txt", ".md", ".rst", ".doc", ".docx", ".json", ".yaml", ".yml", ".xml", ".csv"}
ARCHIVE_EXTENSIONS = {".zip", ".7z", ".rar", ".tar", ".gz"}
FONT_EXTENSIONS = {".ttf", ".otf", ".woff", ".woff2"}
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_TOTAL_IMAGE_BYTES = 60 * 1024 * 1024


def category(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return "Image / visual reference"
    if ext in MODEL_EXTENSIONS:
        return "3D model / scene"
    if ext in TEXTURE_EXTENSIONS:
        return "Texture / environment map"
    if ext in AUDIO_EXTENSIONS:
        return "Audio"
    if ext in DOCUMENT_EXTENSIONS:
        return "Document / design data"
    if ext in ARCHIVE_EXTENSIONS:
        return "Archive"
    if ext in FONT_EXTENSIONS:
        return "Font"
    return "Other asset"


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    files = sorted(
        (p for p in ASSETS.rglob("*") if p.is_file() and p != MANIFEST and not p.is_symlink()),
        key=lambda p: p.relative_to(ROOT).as_posix().lower(),
    )

    attachments: list[Path] = []
    attached_bytes = 0
    skipped: list[str] = []
    for path in files:
        if path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        size = path.stat().st_size
        rel = path.relative_to(ROOT).as_posix()
        if size == 0:
            skipped.append(f"{rel} (empty)")
        elif size > MAX_IMAGE_BYTES:
            skipped.append(f"{rel} (over 20 MiB; left available in workspace)")
        elif attached_bytes + size > MAX_TOTAL_IMAGE_BYTES:
            skipped.append(f"{rel} (60 MiB total image attachment limit reached; left available in workspace)")
        else:
            attachments.append(path)
            attached_bytes += size

    lines = [
        "# OpenBLEND Asset Manifest",
        "",
        "This inventory is generated automatically at the start of every workflow run.",
        f"- Assets scanned: {len(files)}",
        f"- Images attached to OpenCode: {len(attachments)}",
        f"- Total attached image size: {attached_bytes / (1024 * 1024):.2f} MiB",
        "",
        "## All discovered assets",
    ]
    if files:
        for path in files:
            rel = path.relative_to(ROOT).as_posix()
            size = path.stat().st_size
            lines.append(f"- [{category(path)}] `{rel}` ({size} bytes)")
    else:
        lines.append("- No files found. Add source files anywhere under assets/.")
    lines.extend(["", "## Image attachments"])
    lines.extend([f"- `{p.relative_to(ROOT).as_posix()}`" for p in attachments] or ["- No images attached."])
    lines.extend(["", "## Images not attached"])
    lines.extend([f"- {item}" for item in skipped] or ["- None."])
    lines.extend([
        "",
        "## Instructions for the Blender agent",
        "- Inspect this entire manifest before starting.",
        "- Use every relevant source asset for the requested task; do not assume there is only one reference.",
        "- Images listed above are attached to the OpenCode request for visual understanding.",
        "- Other files are available at their listed workspace paths. Import relevant 3D models, use relevant textures, and read relevant documents as appropriate.",
        "- Do not blindly import unrelated files, and never overwrite or delete original files under assets/.",
    ])
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    IMAGE_LIST.write_text("".join(f"{p.relative_to(ROOT).as_posix()}\n" for p in attachments), encoding="utf-8")

    github_env = os.environ.get("GITHUB_ENV")
    if github_env:
        with Path(github_env).open("a", encoding="utf-8") as env:
            env.write(f"OPENBLEND_ASSET_COUNT={len(files)}\n")
            env.write(f"OPENBLEND_IMAGE_COUNT={len(attachments)}\n")

    print(f"Scanned {len(files)} files under assets/.")
    print(f"Prepared {len(attachments)} image attachment(s) ({attached_bytes / (1024 * 1024):.2f} MiB).")
    for item in skipped:
        print(f"::warning::{item}")
    print(f"Wrote {MANIFEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
