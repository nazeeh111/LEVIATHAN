"""The two-pair optimum with perfect information. Check the cost of losing it."""

import json
from fractions import Fraction as F

from certify import check
from co_design import calculate, outcomes


def verify():
    result = calculate({11: F(-133, 1000), 35: F(133, 1000)}, (0, 8, 16, 24, 40, 56))
    choices = outcomes(result, 0)
    check(choices[128] == ["B2"] and choices[384] == ["untreated"], "lost the obstruction")
    for section in ("inner_um", "extra", "hits"):
        result[section] = {k[0] + "133": v for k, v in result[section].items()}
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
