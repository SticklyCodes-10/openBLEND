#!/usr/bin/env python3
"""Download a direct 3D asset URL and safely stage it under assets/."""

from __future__ import annotations

import ipaddress
import os
import shutil
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path.cwd().resolve()
ASSETS = ROOT / "assets"
MAX_DOWNLOAD = 500 * 1024 * 1024
MAX_EXTRACTED = 1_000 * 1024 * 1024
MAX_FILES = 10_000
MODEL_EXTENSIONS = {
    ".blend", ".fbx", ".obj", ".glb", ".gltf", ".stl",
    ".usd", ".usdz", ".ply", ".dae",
}


def validate_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise ValueError("Asset URL must be an absolute HTTP(S) URL.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing embedded credentials are not allowed.")
    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Local network hosts are not allowed.")
    try:
        addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve asset host: {host}") from exc
    for entry in addresses:
        address = ipaddress.ip_address(entry[4][0])
        if not address.is_global:
            raise ValueError(f"Asset host resolves to a non-public IP: {address}")
    return url


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def safe_name(value: str) -> str:
    value = Path(value).name
    cleaned = "".join(c for c in value if c.isalnum() or c in "._- ").strip(" .")
    return cleaned[:100] or "downloaded_asset"


def download(url: str, destination: Path) -> tuple[str, str]:
    opener = urllib.request.build_opener(SafeRedirectHandler)
    request = urllib.request.Request(
        validate_url(url),
        headers={"User-Agent": "openBLEND-asset-fetcher/1.0"},
    )
    total = 0
    with opener.open(request, timeout=30) as response, destination.open("wb") as out:
        final_url = response.geturl()
        validate_url(final_url)
        declared = response.headers.get("Content-Length")
        if declared and int(declared) > MAX_DOWNLOAD:
            raise ValueError("Download exceeds the 500 MiB limit.")
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_DOWNLOAD:
                raise ValueError("Download exceeds the 500 MiB limit.")
            out.write(chunk)
        content_type = response.headers.get_content_type()
    if total == 0:
        raise ValueError("The downloaded file is empty.")
    return final_url, content_type


def extract_zip(archive: Path, destination: Path) -> list[str]:
    extracted: list[str] = []
    total = 0
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_FILES:
            raise ValueError(f"ZIP contains more than {MAX_FILES} entries.")
        for info in infos:
            name = info.filename.replace("\\", "/")
            target = (destination / name).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise ValueError(f"Unsafe ZIP path rejected: {info.filename}")
            mode = (info.external_attr >> 16) & 0xFFFF
            if (mode & 0o170000) == 0o120000:
                raise ValueError(f"ZIP symlink rejected: {info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            total += info.file_size
            if total > MAX_EXTRACTED:
                raise ValueError("ZIP expands beyond the 1 GiB extraction limit.")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            extracted.append(name)
    return extracted


def main() -> int:
    url = os.environ.get("ASSET_URL", "").strip()
    if not url:
        print("ASSET_URL is empty; skipping asset preparation.")
        return 0

    ASSETS.mkdir(parents=True, exist_ok=True)
    parsed = urllib.parse.urlparse(url)
    filename = safe_name(urllib.parse.unquote(Path(parsed.path).name)) or "downloaded_asset"
    temp = ASSETS / f".{filename}.download"

    try:
        final_url, content_type = download(url, temp)
        is_zip = zipfile.is_zipfile(temp) or filename.lower().endswith(".zip")
        if is_zip:
            if not zipfile.is_zipfile(temp):
                raise ValueError("URL has a .zip extension but the downloaded content is not a valid ZIP.")
            folder = ASSETS / safe_name(Path(filename).stem)
            if folder.exists():
                shutil.rmtree(folder)
            folder.mkdir(parents=True)
            entries = extract_zip(temp, folder)
            model_files = [
                f"{folder.name}/{entry}" for entry in entries
                if Path(entry).suffix.lower() in MODEL_EXTENSIONS
            ]
            summary = [
                "# Asset manifest",
                f"- Source URL: {final_url}",
                f"- Downloaded file: {filename}",
                f"- Content type: {content_type}",
                f"- Extracted to: {folder.relative_to(ROOT)}",
                f"- Files extracted: {len(entries)}",
                "",
                "## Supported model files",
                *([f"- {name}" for name in model_files] or ["- No recognized model extension found; inspect archive contents."]),
                "",
                "## Extracted files (first 300)",
                *[f"- {folder.name}/{name}" for name in entries[:300]],
            ]
        else:
            extension = Path(filename).suffix.lower()
            if extension not in MODEL_EXTENSIONS:
                raise ValueError(
                    f"Unsupported model extension {extension or '(none)'}. "
                    f"Supported: {', '.join(sorted(MODEL_EXTENSIONS))}"
                )
            target = ASSETS / filename
            if target.exists():
                target.unlink()
            temp.replace(target)
            summary = [
                "# Asset manifest",
                f"- Source URL: {final_url}",
                f"- Downloaded file: {filename}",
                f"- Content type: {content_type}",
                f"- Staged at: {target.relative_to(ROOT)}",
                "",
                "## Supported model files",
                f"- {filename}",
            ]

        (ASSETS / "ASSET_MANIFEST.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
        print("\n".join(summary))
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, urllib.error.URLError) as exc:
        print(f"Asset preparation failed: {exc}", file=sys.stderr)
        return 1
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
