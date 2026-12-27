"""Generate and verify a deterministic exact-match source pack. NOT_DEPLOYED."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "packs"
ARCHIVE_PATH = PACK_DIR / "current-source-pack.zip"
MANIFEST_PATH = PACK_DIR / "current-source-pack-manifest.json"
EXCLUDED_PREFIXES = ("packs/",)


def tracked_source_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    paths = sorted(path for path in result.stdout.decode().split("\0") if path)
    return [
        path
        for path in paths
        if not path.startswith(EXCLUDED_PREFIXES)
        and (ROOT / path).is_file()
    ]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_archive(files: list[str]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as pack:
        for name in files:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            pack.writestr(info, (ROOT / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def build_manifest(files: list[str], archive: bytes) -> bytes:
    manifest = {
        "status": "NOT_DEPLOYED",
        "format": "bavib-current-source-pack-v1",
        "archive": ARCHIVE_PATH.name,
        "archive_sha256": sha256(archive),
        "entries": [
            {"path": name, "sha256": sha256((ROOT / name).read_bytes())}
            for name in files
        ],
    }
    return (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()


def verify(files: list[str], archive: bytes, manifest: bytes) -> None:
    if not ARCHIVE_PATH.is_file() or ARCHIVE_PATH.read_bytes() != archive:
        raise ValueError("source pack is stale or missing; run tools/source_pack.py --write")
    if not MANIFEST_PATH.is_file() or MANIFEST_PATH.read_bytes() != manifest:
        raise ValueError("source pack manifest is stale or missing; run tools/source_pack.py --write")

    expected = {name: (ROOT / name).read_bytes() for name in files}
    with zipfile.ZipFile(ARCHIVE_PATH) as pack:
        names = pack.namelist()
        if names != files:
            raise ValueError("source pack entry list does not exactly match current sources")
        for name, source in expected.items():
            packed = pack.read(name)
            if packed != source:
                raise ValueError(f"source pack entry differs from current source: {name}")
            if sha256(packed) != sha256(source):
                raise ValueError(f"source pack hash mismatch: {name}")
    parsed = json.loads(MANIFEST_PATH.read_bytes())
    if parsed["archive_sha256"] != sha256(ARCHIVE_PATH.read_bytes()):
        raise ValueError("source pack archive hash mismatch")
    print(f"exact source pack match: {len(files)} files")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="regenerate pack and manifest")
    parser.add_argument("--check", action="store_true", help="verify pack bytes against current sources")
    args = parser.parse_args()
    if args.write == args.check:
        parser.error("choose exactly one of --write or --check")

    files = tracked_source_files()
    archive = build_archive(files)
    manifest = build_manifest(files, archive)
    if args.write:
        PACK_DIR.mkdir(parents=True, exist_ok=True)
        ARCHIVE_PATH.write_bytes(archive)
        MANIFEST_PATH.write_bytes(manifest)
        print(f"wrote exact source pack: {len(files)} files")
    else:
        verify(files, archive, manifest)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
        print(f"source pack error: {exc}", file=sys.stderr)
        raise SystemExit(1)
