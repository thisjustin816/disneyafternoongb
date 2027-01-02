"""Remake the converter page's patch after any change to the collection.

    python3 src/converter.py ROM ROM ROM ROM [--check]

With --check it changes nothing, and fails if the page's patch does not make the ROM that src/build.py makes."""
import argparse
import sys
from pathlib import Path

from build import HERE, build, collection, read_roms
from bps import make_bps

DOCS = HERE.parent / "docs"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roms", nargs=4, type=Path, metavar="ROM", help="the four original ROMs, in any order")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    about = collection()
    roms = read_roms(args.roms)
    if len(roms) != len(about["games"]):
        parser.error("Use one copy of each of the four games.")
    patch = make_bps(b"".join(roms[game["id"]] for game in about["games"]), build(roms))
    path = DOCS / about["patch"]
    if not args.check:
        path.write_bytes(patch)
        print(f"{path}: {len(patch)} bytes")
    elif not path.exists() or path.read_bytes() != patch:
        sys.exit(f"{path} is out of date. Run converter.py without --check.")


if __name__ == "__main__":
    main()
