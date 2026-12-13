#!/usr/bin/env python3
"""Download and validate an image reference for OpenCode."""

from __future__ import annotations

import ipaddress
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path.cwd().resolve()
DESTINATION = ROOT / "assets" / "reference_images"
MAX_DOWNLOAD = 20 * 1024 * 1024

SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8\xff", ".jpg"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
)


def validate_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Reference image URL must be an absolute HTTPS URL.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing embedded credentials are not allowed.")
    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith((".localhost", ".local")):
        raise ValueError("Local network hosts are not allowed.")
    try:
        addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve reference image host: {host}") from exc
    for entry in addresses:
        address = ipaddress.ip_address(entry[4][0])
        if not address.is_global:
            raise ValueError(f"Reference image host resolves to a non-public IP: {address}")
    return url


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def main() -> int:
    url = os.environ.get("REFERENCE_IMAGE_URL", "").strip()
    if not url:
        print("REFERENCE_IMAGE_URL is empty; skipping reference image.")
        return 0

    temp = DESTINATION / ".reference.download"
    try:
        DESTINATION.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(
            validate_url(url),
            headers={"User-Agent": "openBLEND-reference-fetcher/1.0"},
        )
        opener = urllib.request.build_opener(SafeRedirectHandler)
        total = 0
        chunks: list[bytes] = []
        with opener.open(request, timeout=30) as response:
            validate_url(response.geturl())
            declared = response.headers.get("Content-Length")
            if declared and int(declared) > MAX_DOWNLOAD:
                raise ValueError("Reference image exceeds the 20 MiB limit.")
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD:
                    raise ValueError("Reference image exceeds the 20 MiB limit.")
                chunks.append(chunk)

        data = b"".join(chunks)
        if not data:
            raise ValueError("Downloaded reference image is empty.")

        extension = None
        for signature, candidate in SIGNATURES:
            if data.startswith(signature):
                extension = candidate
                break
        if extension is None and len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            extension = ".webp"
        if extension is None:
            raise ValueError("Unsupported image. Use PNG, JPEG, GIF, or WebP.")

        destination = DESTINATION / f"reference{extension}"
        for old in DESTINATION.glob("reference.*"):
            if old.is_file():
                old.unlink()
        temp.write_bytes(data)
        temp.replace(destination)

        relative = destination.relative_to(ROOT).as_posix()
        with Path(os.environ["GITHUB_ENV"]).open("a", encoding="utf-8") as env_file:
            env_file.write(f"OPENBLEND_REFERENCE_IMAGE={relative}\n")
        print(f"Reference image staged at {relative} ({len(data)} bytes).")
        return 0
    except (OSError, ValueError, urllib.error.URLError) as exc:
        print(f"Reference image preparation failed: {exc}", file=sys.stderr)
        return 1
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
