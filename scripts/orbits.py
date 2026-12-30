"""Optional static partition of the expensive census for a shared local cache.

Launch only disjoint parts of a given resolution. Once all finish, the normal
workflow rechecks every record. From source, install the package editable first.
"""

import argparse
from pathlib import Path

from leviathan.census import REPRESENTATIVES, compute


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("--grid", choices=(64, 96), default=96, type=int)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument("--part", type=int, default=0)
    args = p.parse_args()
    if not 0 <= args.part < args.parts <= REPRESENTATIVES:
        p.error("Use a zero-based part index below the number of parts")
    compute(
        args.cache,
        words=range(args.part, REPRESENTATIVES, args.parts),
        grid=args.grid,
        step=0.125 if args.grid == 96 else 0.25,
        progress=lambda text: print(text, flush=True),
    )


if __name__ == "__main__":
    main()
