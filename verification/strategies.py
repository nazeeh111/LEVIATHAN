"""Recreate decision tables and check their adaptive witnesses, without a search."""

from __future__ import annotations

import hashlib
import json

if __package__:
    from . import adaptive, ambiguity, transfer
else:
    import adaptive
    import ambiguity
    import transfer


def verify():
    base = transfer.read("guarded.json")
    scores = {}
    for key in ("single", "dual", "veto1", "veto2"):
        proof = transfer.read("adaptive-" + key + ".json")
        menu = "1" if key in ("single", "veto1") else "2"
        text = ambiguity.table(base, menu, "both" if key.startswith("veto") else "none")
        transfer.require(
            proof["options"] == dict(error="0.55", limit="8", by=0, known={}, missing=0),
            "Check the game assumptions",
        )
        r = adaptive.verify(text, proof)
        scores[key] = dict(
            **r,
            certificate=transfer.digest(transfer.HERE / ("adaptive-" + key + ".json")),
            table=hashlib.sha256(text.encode()).hexdigest(),
            strategy_nodes=len(proof["conservative"]["upper"] or []),
            adversary_nodes=len(proof["conservative"]["lower"]),
        )
    return scores


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
