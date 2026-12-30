"""Small auditable output files and read-only input verification."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def builtin(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"Unsupported record type {type(value)}")


def serialize(data) -> str:
    return json.dumps(
        data, allow_nan=False, sort_keys=True, default=builtin, separators=(",", ":")
    )


def save(path: Path, data) -> None:
    """Replace a complete generated result only after a finite JSON round trip."""
    encoded = serialize(data) + "\n"
    json.loads(encoded)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf8") as f:
        tmp = Path(f.name)
        f.write(encoded)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf8"))
