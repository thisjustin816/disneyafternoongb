"""Places in Darkwing Duck where one tile stands for two materials, so that no palette suits both."""
LEVEL_CELLS = {
    # The first bonus stage: the wall below the windows uses the tile of the sky.
    0xBBE7 + 4 * 0xBB + 3: (0x10, 0x11), 0xBBE7 + 4 * 0xBC + 2: (0x10, 0x11), 0xBBE7 + 4 * 0xBC + 3: (0x10, 0x11),
    0xBBE7 + 4 * 0xBD + 2: (0x10, 0x11),
    # The ship: the second spike of a pair uses a tile of the barrels.
    0xBFC8: (0x42, 0x26),
}


def write(rom):
    """Change the cells in a copy of the game's ROM."""
    for at, (old, new) in LEVEL_CELLS.items():
        if rom[at] != old:
            raise ValueError(f"${at:05x} holds ${rom[at]:02x}, not ${old:02x}")
        rom[at] = new
