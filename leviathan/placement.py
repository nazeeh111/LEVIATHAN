"""Build the pooled launch table from the linear surveys and interval pilot levels."""

from __future__ import annotations

from .evidence import CHECKS, RECEIPTS
from .records import read
from .scenarios import cell

EXAMPLES = ("first-five", "screened-five", "revised-five", "add-sixth")
COMMANDS = ("A1", "B1", "A2", "B2", "untreated")
LIMIT = 8_000_000
SOURCES = ("menus", "continuous", "sites", "single_pair", "co_design", "control_check", "five")


def study():
    return {k: read(CHECKS / RECEIPTS[k]) for k in (*SOURCES, "placement")}


def costs(checks, exclude):
    old = checks["continuous"]["hits"]["untreated"]
    extra = checks["sites"]["extra"]["untreated"]
    vetoes = set(map(tuple, checks["control_check"]["vetoes"])) if exclude else set()
    first, second = checks["single_pair"], checks["co_design"]
    levels = {**checks["menus"]["loss"], **first["inner_um"], **second["inner_um"]}
    flags = {**first["hits"], **second["hits"]}
    result = []
    for word in range(1024):
        high = set(old.get(str(word), []))
        high.update(625 + j for j, site in enumerate(extra) if word in site["exposed"])
        row = []
        for key in COMMANDS:
            pair = levels[key][word]
            added = key != "untreated" and not set(flags[key].get(str(word), [])) <= high
            if added or (word, key) in vetoes:
                pair = [max(LIMIT, n) for n in pair]
            row.append(pair)
        result.append(row)
    return result


def example(name, checks=None):
    if name not in EXAMPLES:
        raise ValueError("Unknown gauge layout")
    if checks is None:
        checks = study()
    layout = "revised" if name == "revised-five" else "initial"
    readings = list(checks["five"]["layouts"][layout]["levels_um"])
    if name == "add-sixth":
        readings.append(checks["placement"]["extra"]["levels_um"])
    header = [
        "world",
        *(f"read:G{j + 1}" for j in range(len(readings))),
        "loss:A1",
        "loss:B1",
        "loss:A2",
        "loss:B2",
        "loss:Unchanged",
    ]
    lines = [",".join(header)]
    for w, losses in enumerate(costs(checks, name != "first-five")):
        lines.append(",".join([str(w), *(cell(v[w]) for v in readings), *map(cell, losses)]))
    return "\n".join(lines) + "\n"
