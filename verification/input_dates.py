"""Check recording coverage directly from the three Spotter time columns."""

import datetime as dt
import hashlib
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).parent


def stamp(row, old):
    fields = row.strip().split(",")
    if old:
        year, month, day, hour, minute, second, milliseconds = map(int, fields[:7])
        value = dt.datetime(
            year, month, day, hour, minute, second, milliseconds * 1000, tzinfo=dt.UTC
        )
        return int(value.timestamp()) * 1000 + milliseconds
    number = Decimal(fields[1]) * 1000
    if not number.is_finite() or number != int(number):
        raise ValueError("Missing or sub-millisecond timestamp")
    return int(number)


def verify(raw):
    parent = (
        HERE.parent if (HERE.parent / "sources.json").is_file() else HERE.parent / "leviathan"
    )
    entries = {"spot.csv": json.loads((parent / "sources.json").read_text())["spot.csv"]}
    entries.update(json.loads((parent / "spotter-sources.json").read_text()))
    if len(entries) != 3:
        raise ValueError("Three Spotter recordings required")
    ranges = {}
    last = None
    for name, row in entries.items():
        file = raw / name
        if file.is_symlink() or not file.is_file() or file.stat().st_size != row["bytes"]:
            raise ValueError("Unexpected recording size")
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != row["sha256"]:
                raise ValueError("Recording fingerprint mismatch")
        times = []
        skipped = 0
        with file.open(encoding="utf-8-sig") as f:
            next(f)
            for line in f:
                try:
                    times.append(stamp(line, name == "spot.csv"))
                except (InvalidOperation, ValueError, IndexError, OverflowError):
                    skipped += 1
        if not times or (last is not None and min(times) <= last):
            raise ValueError("Recording time ranges overlap or are out of order")
        last = max(times)
        ranges[name] = dict(
            first_ms=min(times),
            last_ms=last,
            dated_rows=len(times),
            undated_rows=skipped,
            sha256=row["sha256"],
        )
    return dict(status="passed", recordings=ranges, overlap_of_dated_rows=0)


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True, separators=(",", ":")))
