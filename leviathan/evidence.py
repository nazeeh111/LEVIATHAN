"""Build the offline study without source observations under restricted terms."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from . import __version__, extended
from .archive import SOURCES as CORE_SOURCES
from .publication import chart_hash, check_public, release
from .records import read, serialize
from .workflow import JOBS, ROOT, checked, stages

ADDITIONAL = {**read(ROOT / "spotter-sources.json"), **read(ROOT / "laser-sources.json")}
SOURCES = {**CORE_SOURCES, **extended.COAST, **extended.AMETS, **ADDITIONAL}
WEB = ROOT / "web"
PREFIX = "const Study = "
SCHEMA = "leviathan.study/1"
CHECKS = ROOT / "verification"
if not CHECKS.is_dir():
    CHECKS = ROOT.parent / "verification"
RECEIPTS = {
    "position": "position-receipt.json",
    "selection": "selection.json",
    "acquisition": "acquisition.json",
    "laser": "laser.json",
    "clock_study": "clock-study.json",
    "clock_raw": "clock-raw.json",
    "guarded": "guarded.json",
    "control_check": "control-check.json",
    "ambiguity": "ambiguity.json",
    "ambiguity_check": "ambiguity-check.json",
    "common": "common-receipt.json",
    "strategy_check": "strategy-check.json",
    "strategy_floor": "strategy-floor.json",
    "five": "five-gauges.json",
    "placement": "placement.json",
    "site_choices": "site-comparison.json",
    "objectives": "site-objectives.json",
    "forced": "forced.json",
    "obligations": "obligations.json",
    "relocation": "relocation.json",
    "repair_groups": "repair-groups.json",
    "outside_wave": "outside-wave.json",
    "outside_check": "outside-check.json",
    "after_move": "after-move.json",
    "after_check": "after-check.json",
    "setup": "setup-error.json",
    "calibration": "calibration.json",
    "patch": "patch.json",
    "spatial": "spatial.json",
    "alternate": "alternate.json",
    "followup": "followup-check.json",
    "retest": "retest.json",
    "retest_check": "retest-check.json",
    "field_addition": "field-addition.json",
    "field_replay": "field-replay.json",
    "added_waves": "added-waves.json",
    "strategy_single": "adaptive-single.json",
    "strategy_dual": "adaptive-dual.json",
    "strategy_veto1": "adaptive-veto1.json",
    "strategy_veto2": "adaptive-veto2.json",
    "repair": "repair-receipt.json",
    "continuous": "continuous-receipt.json",
    "array_limit": "array-limit.json",
    "resolution_test": "survey-resolution.json",
    "margin": "margin-receipt.json",
    "sites": "sites-receipt.json",
    "authority": "authority-receipt.json",
    "perfect_pair": "perfect-pair.json",
    "single_pair": "single-pair.json",
    "co_design": "co-design.json",
    "joint": "joint-receipt.json",
    "adjustment": "adjustment.json",
    "trace": "sampling-trace.json",
    "between": "between-receipt.json",
    "input_dates": "input-dates.json",
    "retrieval": "retrieval.json",
    "range": "receipt.json",
    "launch": "launch-receipt.json",
    "schedules": "decision.json",
    "decision": "decision-receipt.json",
    "menus": "menus.json",
    "sign": "sign-receipt.json",
    "boxes": "pilot-boxes.json",
    "pilot_search": "pilot-search.json",
    "secondary": "secondary.json",
    "policy": "policy.json",
    "startup": "startup.json",
    "survey": "survey.json",
    "focus_grid": "grid-152.json",
    "replays": "replays.json",
    "cover": "cover-receipt.json",
    "first_placement": "first-placement.json",
    "precision": "precision-receipt.json",
    "redeploy": "redeploy-receipt.json",
    "grid_search": "optimized-pair.json",
    "refinement": "refinement.json",
    "continuum": "continuum-receipt.json",
    "structure": "structure.json",
    "oscillator": "resonance-receipt.json",
    "transfer": "transfer-study.json",
    "panel": "panel-study.json",
    "probe": "probe-receipt.json",
    "clock": "clock-receipt.json",
    "alerts": "alerts-receipt.json",
    "coast": "coast-receipt.json",
    "amets": "amets-receipt.json",
    "waiting": "waiting-receipt.json",
    "delivery": "delivery.json",
    "ablate": "ablate.json",
    "masks": "mask-study.json",
    "mask_check": "mask-receipt.json",
    "medium": "response-study.json",
    "response": "response-receipt.json",
}
ARTIFACTS = {
    **{
        k: "physics/" + k + ".json"
        for k in [
            "twins",
            "bounds",
            "euler",
            "control",
            "challenge",
            "timing",
            "swift",
            "latency",
            "catalogue",
            "resolution",
            "yura",
            "yura_response",
            "ewdm",
            "ewdm_response",
            "orbital",
            "cases",
        ]
    },
    "law": "scientist/law.json",
    "contrast": "scientist/contrast.json",
    "overlap": "field/overlap.json",
    "followup": "field/followup.json",
    "onsets": "field/onsets.json",
    "audit": "field/audit.json",
    **{k: f"field/{k}/report.json" for k in JOBS},
    **{k: extended.report_path(k) for k in extended.EXPERIMENTS},
}


def package(run: Path):
    provenance = {}
    for stage in stages(["all"]):
        item = checked(stage, run)
        provenance[stage] = {
            "id": item["identity"],
            "files": item["files"],
            "env": item["env"],
            "code": item["code"],
            "inputs": item["inputs"],
        }
    for stage in extended.EXPERIMENTS:
        provenance[stage] = extended.checked(stage, run)
    return build({k: read(run / v) for k, v in ARTIFACTS.items()}, provenance)


def build(results, provenance):
    results = release(results)
    check_public(results)
    # These six public projections deliberately differ from private local run files.
    views = {name: chart_hash(results[name]) for name in (*JOBS, "cases")}
    body = serialize(
        dict(
            version=__version__,
            schema=SCHEMA,
            results=results,
            projections=views,
            sources=SOURCES,
            provenance=provenance,
            checks={key: read(CHECKS / name) for key, name in RECEIPTS.items()},
        )
    )
    # Keep the file both a plain ECMAScript constant and extractable JSON. Encode
    # the HTML-significant character so the exact same object can be embedded.
    return PREFIX + body.replace("<", r"\u003c") + ";\n"


def load_bundle(path=None):
    text = (path or WEB / "evidence.js").read_text(encoding="utf-8")
    if not text.startswith(PREFIX) or not text.endswith(";\n"):
        raise ValueError("Invalid offline study wrapper")
    data = json.loads(text[len(PREFIX) : -2])
    if data["schema"] != SCHEMA or set(data["results"]) != set(ARTIFACTS):
        raise ValueError("Missing or incompatible experiment results")
    return data


def single_file(bundle=None):
    html = (WEB / "index.html").read_text(encoding="utf8")
    css = (WEB / "style.css").read_text()
    for name, mime in [("mark.svg", "image/svg+xml"), ("public-sans.ttf", "font/ttf")]:
        uri = f"data:{mime};base64," + base64.b64encode((WEB / name).read_bytes()).decode(
            "ascii"
        )
        for quote in ['"', "'"]:
            css = css.replace(quote + name + quote, quote + uri + quote)
        html = html.replace('"' + name + '"', '"' + uri + '"')
    html = html.replace(
        '<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>"
    )
    html = html.replace(
        '<link rel="stylesheet" href="workspace.css">',
        "<style>" + (WEB / "workspace.css").read_text() + "</style>",
    )
    for script in sorted(WEB.glob("*.js")):
        content = bundle if bundle and script.name == "evidence.js" else script.read_text()
        if "</script" in content.lower():
            raise ValueError(f"Unsafe inline script ending in {script.name}")
        html = html.replace(
            '<script src="' + script.name + '"></script>', "<script>" + content + "</script>"
        )
    licenses = "\n".join(file.read_text() for file in sorted((WEB / "licenses").glob("*.txt")))
    if (
        '<link rel="stylesheet"' in html
        or "<script src=" in html
        or 'href="mark.svg"' in html
        or "const Study =" not in html
    ):
        raise ValueError("Missing inline dependency")
    # Keep font and observation credits with every export of the application.
    return html.replace(
        "</body>",
        '<script type="text/plain" id="licenses">\n' + licenses + "\n</script>\n</body>",
    )


def fingerprint(study):
    return hashlib.sha256(serialize(study).encode()).hexdigest()
