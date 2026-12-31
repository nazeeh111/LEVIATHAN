"""Upper bound with just one retuned pair on the 628-site survey."""

import json
from fractions import Fraction

from co_design import calculate


def verify(progress=None):
    data = calculate({16: Fraction(-413, 1000)}, (8, 16, 40, 56), progress)
    for name in ("inner_um", "extra", "hits"):
        data[name] = {k[0] + "1": v for k, v in data[name].items()}
    return data


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True, separators=(",", ":")))
