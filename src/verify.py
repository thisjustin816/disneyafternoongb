"""Test the saves in SameBoy.

    python3 src/verify.py SAMEBOY ROM ROM ROM ROM

SAMEBOY is a SameBoy 1.0.5 source folder in which `make bootroms build/bin/BootROMs/cgb_boot_fast.bin` has run. For each game, on a
cartridge whose RAM starts out random, the test ends a level, turns the power off, and continues from the save. It also starts a new game
beside the save, erases the save, and checks that a damaged save is not offered. It tests each game in the collection and by itself."""
import argparse
import random
import sys
import tempfile
from collections import namedtuple
from pathlib import Path

import numpy as np

import build
from sameboy import A, CART, DOWN, RAM, START, Machine, compile_core

ORDER = build.PICTURES[1:]
SAVE_BYTES = 256

# save: where the save is in the cartridge's 32 KiB of RAM. playing, chooser: the address and the values that say that a level is being
# played, or chosen. finish: what to write to end the level, with other lives than a new game has. kept: the variables to compare.
Test = namedtuple("Test", "save playing finish kept")
TESTS = {
    "ducktales": Test(0x5D00, (0xC625, {2}), {0xCA1A: 7, 0xC627: 0x80}, [(0xC626, 1), (0xC628, 7), (0xCA1A, 1)]),
    "ducktales2": Test(0x7D00, (0xC0A0, {3}), {0xC920: 5, 0xC912: 7, 0xC0A0: 4, 0xC700: 0}, [(0xC912, 1), (0xC920, 1)]),
    "talespin": Test(0x7F00, (0xCDA5, {0x40}), {0xCDAB: 7, 0xCD63: 1}, [(0xCD67, 1), (0xCDAB, 1)]),
    "darkwing": Test(0x7E00, (0xC0A0, set(range(3, 10))), {0xC909: 3, 0xC905: 7, 0xC0A0: 19, 0xC700: 0}, [(0xC905, 1), (0xC909, 1)]),
}


class Run:
    """A cartridge with these RAM contents, from power-on to a game's start. single: the ROM has only this game, and no menu."""

    def __init__(self, rom, name, cart, single):
        self.test, self.machine = TESTS[name], Machine(rom)
        self.machine.memory(CART)[:] = cart
        if single:
            self.machine.hold(0, 200)
            return
        self.machine.hold(0, 300)
        self.press(START, 30)
        for _ in range(ORDER.index(name)):
            self.press(DOWN)
        self.press(A, 30)

    def press(self, keys, wait=20):
        self.machine.hold(keys, 6)
        self.machine.hold(0, wait)

    def until(self, happened, tries=60):
        """Press Start and A in turn until this is true."""
        for number in range(tries):
            if happened():
                return True
            self.press((START, A)[number % 2], 60)
        return False

    def work_ram(self, address, length=1):
        return bytes(self.machine.memory(RAM)[address - 0xC000:][:length])

    def playing(self):
        address, values = self.test.playing
        return self.work_ram(address)[0] in values

    def saved(self):
        return bytes(self.machine.memory(CART)[self.test.save:][:2]) == b"DA"

    def finish(self):
        for address, value in self.test.finish.items():
            self.machine.memory(RAM)[address - 0xC000] = value

    def kept(self):
        return [self.work_ram(*part) for part in self.test.kept]

    def power_off(self):
        cart = self.machine.memory(CART).copy()
        self.machine.close_machine()
        return cart


def check(rom, name, single):
    """What went wrong with a game's save"""
    run = Run(rom, name, np.frombuffer(random.Random(name).randbytes(0x8000), np.uint8), single)
    if not run.until(run.playing):
        return "no level started"
    run.machine.hold(0, 200)
    if run.saved():
        return "saved before a level was finished"
    run.finish()
    if not run.until(run.saved):
        return "did not save"
    kept, cart = run.kept(), run.power_off()

    run = Run(rom, name, cart, single)
    run.press(A, 100)
    if run.kept() != kept:
        return f"continued with {run.kept()} instead of {kept}"
    run.power_off()

    run = Run(rom, name, cart, single)
    run.press(DOWN)
    run.press(A, 100)
    if run.kept() == kept:
        return "a new game continued from the save"
    if not run.saved():
        return "a new game removed the save"
    run.power_off()

    run = Run(rom, name, cart, single)
    for keys in DOWN, DOWN, A, A:               # Erase save, then No
        run.press(keys)
    if not run.saved():
        return "erased the save after the answer No"
    for keys in A, DOWN, A:                     # Erase save, then Yes
        run.press(keys)
    if run.saved():
        return "did not erase the save"
    changed = np.nonzero(run.power_off() != cart)[0] - TESTS[name].save
    if not single and any((changed < 0) | (changed >= SAVE_BYTES)):         # a game by itself starts after that and uses the RAM
        return "erasing the save changed other data"

    save = TESTS[name].save
    for at in range(4, SAVE_BYTES - 2, 25):
        damaged = cart.copy()
        damaged[save + at] ^= 1
        run = Run(rom, name, damaged, single)
        run.press(A, 100)
        if run.kept() == kept:
            return f"continued from a save with a wrong byte {at}"
        run.power_off()
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sameboy", type=Path)
    parser.add_argument("roms", nargs="+", type=Path, metavar="ROM", help="the four original ROMs, in any order")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        compile_core(args.sameboy, Path(work))
        roms = build.read_roms(args.roms)
        rom = build.build(roms)
        problems = {name: check(rom, name, False) for name in ORDER}
        problems |= {f"{name} by itself": check(build.build_single(name, roms[name]), name, True) for name in ORDER}
    for name, problem in problems.items():
        print(f"{name}: {problem or 'the save works'}")
    return any(problems.values())


if __name__ == "__main__":
    sys.exit(main())
