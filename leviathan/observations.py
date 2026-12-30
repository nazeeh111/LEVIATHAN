"""Fold by year and station. Build past-only histories before attaching labels."""

from __future__ import annotations

import csv
import datetime as dt
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .archive import FIELD, SOURCES, source

STATIONS = (
    "brisbane",
    "goldcoast",
    "mooloolaba",
    "caloundra",
    "northmoretonbay",
    "townsville",
    "bantry_bay",
    "brandon_bay",
    "smartbay_wave_buoy",
)
SPLITS = ("fit", "select", "calibrate", "later", "transfer", "ireland")
HALF_DAY = 24
DAY = 48
HISTORY = 12
EPOCH = dt.date(1970, 1, 1)
CUSTOM = ("time", "hs_m", "hmax_m", "tz_s", "tp_s")
HEADERS = {
    "queensland": ("Date/Time", "Hs", "Hmax", "Tz", "Tp"),
    "ireland": ("time", "SignificantWaveHeight", "Hmax", "UpcrossPeriod", "PeakPeriod"),
    "custom": CUSTOM,
}


def parse_stamp(value: str):
    """Read AEST wall-clock labels, or UTC labels for Ireland and custom data."""
    if value[:4].isdigit() and value[4:5] == "-":
        stamp = dt.datetime.fromisoformat(value)
        if stamp.utcoffset() not in (None, dt.timedelta(0)):
            raise ValueError("Use UTC timestamps or a single local standard time")
    else:
        date, clock = value.split()
        # Both Queensland mirrors use month-first dates (verified at 1/13).
        m, d, y = map(int, date.replace("-", "/").split("/"))
        h, minute = map(int, clock.split(":"))
        stamp = dt.datetime(y, m, d, h, minute)
    if stamp.minute not in (0, 30) or stamp.second or stamp.microsecond:
        return None
    return (stamp.date() - EPOCH).days * DAY + stamp.hour * 2 + stamp.minute // 30


def number(raw):
    return float(raw) if raw.strip() else np.nan


def read_table(path: Path, style: str, audit: Counter):
    """Reject malformed custom input and skip documented archive omissions."""
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file)
        header = [key.strip() for key in next(rows, [])]
        keys = HEADERS[style]
        if any(header.count(k) != 1 for k in keys):
            raise ValueError(f"Require unique columns {keys} in {path.name}")
        cols = [header.index(k) for k in keys]
        if style == "ireland":
            units = next(rows)
            if [units[c] for c in cols] != ["UTC", "cm", "cm", "s", "s"]:
                raise ValueError("Unexpected instrument units")
        for line, row in enumerate(rows, 2):
            audit["input_rows"] += 1
            if not row or not row[cols[0]].strip():
                if style == "custom":
                    raise ValueError(f"{path.name}:{line}: missing time")
                audit["blank_time"] += 1
                continue
            try:
                time = row[cols[0]].strip()
                if style == "custom" and (time[4:5] != "-" or len(time) < 16):
                    raise ValueError("custom times must be ISO with hours and minutes")
                if (
                    style == "queensland"
                    and time[:4].isdigit()
                    and time[4:5] == "-"
                    and time[:4] < "2005"
                ):
                    audit["before_2005"] += 1
                    continue
                slot = parse_stamp(time)
                if slot is None:
                    if style == "custom":
                        raise ValueError("expected a half-hour grid")
                    audit["off_grid"] += 1
                    continue
                hs, hm, tz, tp = (number(row[c]) for c in cols[1:])
            except (IndexError, ValueError) as err:
                raise ValueError(f"{path.name}:{line}: {err}") from err
            if style == "ireland":
                hs, hm = hs / 100, hm / 100
            if not (0 < hs <= hm < np.inf):
                audit["unusable_heights"] += 1
                continue
            if not (1 <= tz <= 30 and 1 <= tp <= 40):
                audit["no_periods"] += 1
                tz, tp = np.nan, np.nan
            yield slot, (hs, hm, tz, tp)


def load_tables(raw: Path):
    tables = defaultdict(dict)
    audit = defaultdict(Counter)
    conflicts = defaultdict(set)
    for file, s in SOURCES.items():
        if s["source"] not in FIELD:
            continue
        st = s["station"]
        for slot, row in read_table(source(raw, file), s["source"], audit[st]):
            if slot in tables[st]:
                audit[st]["repeated_slot"] += 1
                if not np.array_equal(row, tables[st][slot], equal_nan=True):
                    conflicts[st].add(slot)
            else:
                tables[st][slot] = row
    out = {}
    for st, d in tables.items():
        for index in conflicts[st]:
            del d[index]
        audit[st]["conflicting_slots_removed"] = len(conflicts[st])
        slots = np.array(sorted(d), dtype=np.int32)
        values = np.array([d[i] for i in slots], dtype=np.float64)
        audit[st]["retained_slots"] = len(slots)
        out[st] = (slots, values)
    return out, dict(audit)


def period(slots: np.ndarray):
    return (slots // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970


def partition(station: str, year: np.ndarray):
    if station in STATIONS[6:]:
        return np.full_like(year, 5)
    if station in STATIONS[3:6]:
        return np.full_like(year, 4)
    if station not in STATIONS:
        raise ValueError("Unregistered station")
    return np.searchsorted([2014, 2015, 2016], year)


@dataclass(frozen=True)
class Sample:
    """Every history ends at 'slot'. Future height columns stay separate."""

    slot: np.ndarray
    station: np.ndarray
    fold: np.ndarray
    past: np.ndarray
    future: np.ndarray
    offset: int

    def mask(self, name):
        return self.fold == SPLITS.index(name)

    def labels(self, threshold=2.0, absolute=None):
        hm = self.future[:, 1]
        return hm >= threshold * self.future[:, 0] if absolute is None else hm >= absolute


def past_windows(slots, values):
    """Fully observed, contiguous, same-year, 12-report histories only."""
    if len(slots) < HISTORY or np.any(np.diff(slots) <= 0):
        raise ValueError("Need at least 12 unique, ordered observations")
    years = period(slots)
    j = np.arange(HISTORY - 1, len(slots))
    start = j - HISTORY + 1
    ok = (
        (slots[j] - slots[start] == HISTORY - 1)
        & (years[start] == years[j])
        & (values[j, 0] >= 0.5)
    )
    miss = np.r_[0, np.cumsum(~np.isfinite(values).all(axis=1))]
    return j[ok & (miss[j + 1] == miss[start])]


def examples(tables, offset=2):
    if not isinstance(offset, int) or offset < 1:
        raise ValueError("A positive number of half hours is required")
    batches = []
    for st, (slots, array) in tables.items():
        years = period(slots)
        j = past_windows(slots, array)
        future_slot = slots[j] + offset
        k = np.searchsorted(slots, future_slot).clip(max=len(slots) - 1)
        valid = (slots[k] == future_slot) & (years[k] == years[j])
        j, k = j[valid], k[valid]
        history = array[j[:, None] - np.arange(HISTORY - 1, -1, -1)]
        batches.append(
            (
                slots[j],
                np.full(len(j), STATIONS.index(st), dtype=np.int8),
                partition(st, years[j]).astype(np.int8),
                history,
                array[k, :2],
            )
        )
    return Sample(*(np.concatenate(col) for col in zip(*batches, strict=True)), offset)


def custom_history(path: Path):
    audit = Counter()
    pairs = list(read_table(path, "custom", audit))
    if len(pairs) != audit["input_rows"]:
        raise ValueError("Missing or invalid heights in input")
    slots, values = map(np.asarray, zip(*pairs, strict=True)) if pairs else ([], [])
    j = past_windows(slots, values)
    if not len(j) or j[-1] != len(pairs) - 1:
        raise ValueError("Latest history is gapped, ineligible or missing periods")
    return values[-HISTORY:][None], int(slots[-1])
