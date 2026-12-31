"""Convert matched complete-wave comparisons to decision designer tables."""

from .evidence import CHECKS, RECEIPTS
from .records import read
from .scenarios import cell

SCENARIOS = {
    "unavailable": ("continuous", "", "compact"),
    "sampled": ("repair", "67", "compact"),
    "between": ("continuous", "67", "compact"),
    "adjusted": ("continuous", "68", "compact"),
    "ceiling": ("continuous", "68", "sharp"),
    "perfect": ("sites", "258", "joint"),
    "oracle": ("perfect_pair", "133", "joint"),
    "single": ("single_pair", "1", "joint"),
    "dual": ("co_design", "2", "joint"),
    "veto1": ("single_pair", "1", "joint"),
    "veto2": ("co_design", "2", "joint"),
}


def survey_csv(name, checks):
    """Use the score 8 to exclude a new crossing, retaining larger losses."""
    key, suffix, panel = SCENARIOS[name]
    vetoes = set()
    if name in ("veto1", "veto2"):
        vetoes = {tuple(pair) for pair in checks["control_check"]["vetoes"]}
    survey = checks[key]
    layout = checks["joint"] if panel == "joint" else checks["array_limit"][panel]
    levels = layout["levels_um"]
    columns = [
        "world",
        *(f"read:P{i + 1}" for i in range(len(levels))),
        f"loss:A{suffix}",
        f"loss:B{suffix}",
        "loss:Unchanged",
    ]
    loss = {**checks["menus"]["loss"], **checks["repair"]["inner_um"], **survey["inner_um"]}
    hits = survey["hits"]
    baseline = hits.get("untreated", checks["continuous"]["hits"]["untreated"])
    added = checks["sites"]["extra"]["untreated"] if panel == "joint" else []
    lines = [",".join(columns)]
    for i in range(1024):
        before = set(baseline.get(str(i), []))
        before.update(625 + j for j, entry in enumerate(added) if i in entry["exposed"])
        row = [str(i), *(cell(s[i]) for s in levels)]
        for k in ("A" + suffix, "B" + suffix, "untreated"):
            interval = loss[k][i]
            if (i, k) in vetoes or (
                k != "untreated" and not set(hits[k].get(str(i), [])) <= before
            ):
                interval = [max(8000000, v) for v in interval]
            row.append(cell(interval))
        lines.append(",".join(row))
    return "\n".join(lines) + "\n"


def example(name):
    key, _, _ = SCENARIOS[name]
    names = {key, "menus", "repair", "continuous", "sites", "array_limit", "joint"}
    if name in ("veto1", "veto2"):
        names.add("control_check")
    return survey_csv(name, {k: read(CHECKS / RECEIPTS[k]) for k in names})
