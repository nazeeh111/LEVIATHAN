"""Verified archive reads. No remote models, executable downloads or pickle inputs."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from .records import digest, read

SOURCES = {
    **read(Path(__file__).with_name("sources.json")),
    **read(Path(__file__).with_name("array-sources.json")),
}
FIELD = ("queensland", "ireland")


def verify(path: Path, entry: dict):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != entry["bytes"]:
        raise ValueError(f"Missing or wrong size for {path.name}")
    if digest(path) != entry["sha256"]:
        raise ValueError(f"Archive fingerprint mismatch for {path.name}")
    return path


def source(raw: Path, name: str) -> Path:
    return verify(raw / name, SOURCES[name])


def fetch(raw: Path, groups=FIELD) -> list[str]:
    """Fetch explicitly selected, immutable data into a content-checked local cache."""
    unknown = set(groups) - {x["source"] for x in SOURCES.values()}
    if unknown:
        raise ValueError(f"Unknown sources {sorted(unknown)}")
    raw.mkdir(parents=True, exist_ok=True)
    verified = []
    for name, item in SOURCES.items():
        if item["source"] not in groups:
            continue
        path = raw / name
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=raw, delete=False, suffix=".partial") as f:
                tmp = Path(f.name)
            try:
                subprocess.run(
                    [
                        "curl",
                        "-q",
                        "-fsSL",
                        "--retry",
                        "2",
                        "--max-time",
                        "180",
                        "--proto",
                        "=https",
                        "--proto-redir",
                        "=https",
                        "--max-filesize",
                        str(item["bytes"]),
                        "--output",
                        str(tmp),
                        item["url"],
                    ],
                    check=True,
                )
                verify(tmp, item)
                # Never replace an existing file, even after a concurrent fetch.
                try:
                    os.link(tmp, path)
                except FileExistsError:
                    verify(path, item)
            finally:
                tmp.unlink(missing_ok=True)
        source(raw, name)
        verified.append(name)
    return verified
