"""TaleSpin's title in the colors of the NES version. Every pixel gets the name of a color first."""
import numpy as np

from recolor import match_palettes
from talespin.art import SET_TILES, screen, tile_set
from tools import box, label, picture

BANK, SET, SCARF_SET, LAYOUT = 6, 0x6D8D, 0x4725, 0x7938
COLORS = {"sky": "53AEFF", "white": "FFFFFF", "black": "000000", "red": "D03000", "gray": "A8A8B0", "peach": "F8D098", "gold": "F8A000"}
PALETTES = {letter: [COLORS[name] for name in names.split()] for letter, names in {
    "L": "sky white red black", "E": "sky gray red black", "N": "sky gray white black", "F": "white gray red black",
    "P": "white peach red black", "Q": "gray peach red black", "C": "gold gray red black", "V": "sky gray peach black"}.items()}
MATCH_ORDER = "LCEFNPQV"                        # the first of several equally good palettes wins
# The colors of the separate areas of each tile value, by their number in reading order, and the color of all others
AREAS = {
    0: ("sky", {"white": [*range(11, 16), *range(19, 26)]}),
    1: ("peach", {"white": range(1, 9), "red": [9, 12, 14, 16], "gold": [10, 11, 13, 15, 17, 18]}),
    2: ("red", {"gray": [*range(7, 13), *range(14, 19), 20, 22, *range(25, 30), 34, 38, 41, 57, 58], "gold": [13]}),
}
# The ring and the edge of the seat are one area. This is the part of it that is the seat.
RING_AREA, SEAT = 17, box(53, 80, 159, 143)
OUTLINE = 3
SCARF_TILES = 0x63, 0x56, 0x47


def inside(mask, steps):
    """The part of a mask that keeps a neighbor in each direction"""
    result = mask.copy()
    for step in steps:
        result &= np.roll(mask, step, (0, 1))
    return result


def target(rom):
    layout = screen(rom, BANK, LAYOUT)[:18, :20] % SET_TILES
    shade = picture(tile_set(rom, BANK, SET), layout)
    result = np.full(shade.shape, "black", object)
    for value, (other, colors) in AREAS.items():
        numbers, _ = label(shade == value)
        result[numbers > 0] = other
        for color, areas in colors.items():
            result[np.isin(numbers, list(areas))] = color
    result[(numbers == RING_AREA) & SEAT] = "red"
    # The scarf's knot is black in the original. Here it is red with a black outline.
    y, x = np.mgrid[:144, :160]
    knot = box(66, 66, 86, 81) & (y - 66 >= (x - 70) * .45) & (y <= 70 + (x - 62) * .9)
    result[inside(shade == OUTLINE, ((1, 0), (-1, 0), (0, 1), (0, -1))) & knot] = "red"
    return layout, result


def recolored(rom):
    """The letter of each tile, and {(set, tile): pixels}"""
    layout, colors = target(rom)
    in_order = {letter: PALETTES[letter] for letter in MATCH_ORDER}
    chosen, tiles = match_palettes(colors, layout.tolist(), in_order, COLORS)
    original = tile_set(rom, BANK, SET)
    redrawn = {(SET, tile): pixels for tile, pixels in tiles.items() if (pixels != original[tile]).any()}
    y, x = np.mgrid[:8, :8]
    for tile in SCARF_TILES:
        pixels = tile_set(rom, BANK, SCARF_SET)[tile].copy()
        pixels[(pixels == OUTLINE) & (y >= 2) & ((x < 7) | (y >= 5)) & (y + x >= 6)] = 1
        redrawn[SCARF_SET, tile] = pixels
    return [chosen.get(tile, "L") for tile in range(SET_TILES)], redrawn
