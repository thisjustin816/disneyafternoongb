"""Darkwing Duck's characters: an object palette letter for every tile of every sprite set, and the tiles that are drawn twice.

Darkwing has a purple coat, white gloves and an orange beak and feet. The Game Boy has the beak and feet in white. Those tiles get a
palette with orange for white. A tile with both beak and glove is drawn twice: the orange part is a second sprite in front, whose tile
is in video bank 1."""
import numpy as np

from darkwing import portraits
from engine.graphics import SET_TILES, tile_set
from engine.tables import overlay_tile
from tools import BLACK, WHITE, letters, points, ranges

# Colors for tile values 1 to 3
PALETTES = {
    "D": [BLACK, "9030FF", WHITE], "O": [BLACK, "F89000", WHITE], "G": [BLACK, "18A000", "F0FFC0"], "K": [BLACK, "B05800", "FFD8A0"],
    "M": [BLACK, "8088A0", WHITE], "B": [BLACK, "2868F8", WHITE], "R": [BLACK, "E02020", WHITE], "N": [BLACK, "9030FF", "F89000"]}
ORDER = list(PALETTES)

DARKWING, DARKWING_MORE, OPENING, PORTRAITS, OPENING_2, OPENING_3 = 0x80, 0x81, 0x82, portraits.SPRITE_SET, 0xAA, 0xAB
TILES_AT = {DARKWING: 0x8000, DARKWING_MORE: 0x8400, OPENING: 0x8800, OPENING_2: 0x8800, OPENING_3: 0x8400}
WHITE_VALUE = 3

ORANGE_TILES = {
    DARKWING: "03 04 06-08 0a-0d 11 12 14-19 1a 1b 1d-1f 21-23 2a 2d-38 3a-3c 3e", DARKWING_MORE: "01-04 09-0c 0e-10 12-16 18 19 1f-23",
    OPENING: "08 09 0b 1f", OPENING_2: "06 15 17 19 0e-13 18 1a-29"}
# The beak in the tiles that are drawn twice
BEAK = {
    (DARKWING, 0x2B): "0-4:0-7", (DARKWING_MORE, 0x00): "0-2:0-7", (DARKWING_MORE, 0x08): "0-2:0-7", (DARKWING_MORE, 0x17): "0-1:0-7",
    (DARKWING_MORE, 0x1E): "0-3:0-7", (OPENING, 0x05): "2:3-7 3:4", (OPENING, 0x1B): "4:4-7 5:3-4", (OPENING, 0x1D): "3:0",
    (OPENING, 0x17): "5-7:0-7", (OPENING_2, 0x0C): "0:0-7", (OPENING_2, 0x0A): "0:5-7", (OPENING_3, 0x01): "1:7",
    (OPENING_3, 0x03): "1:0-2"}

# Tiles that the game also shows in its second palette. Things to pick up blink black before they disappear.
PICKUPS = range(0x07, 0x08), range(0x24, 0x40)
# On the map the sign of the chosen level is gray: {(set, tile): tile number on the map}
SIGN = {**{(0xA1, 0x36 + tile): 0x16 + tile for tile in range(6)}, (0xA3, 0x3C): 0x3C}


def set_letters():
    """{set: the letters of its tiles}"""
    def tiles(default, **others):
        return letters(SET_TILES, default, **others)

    result = {
        0x80: tiles("D"),
        0x81: tiles("D", O="07 2b 2c 2d 38 28 26 2a 27", B="24 25", M="2e 2f 3e 3f 3a-3d", G="32-37", R="30 31 39"),
        0x82: tiles("D", M="22-3d", O="3e 3f"),
        0x83: tiles("K", G="21-26", R="28-2f", B="30-32"),
        0x84: tiles("G", K="1a-3f"),
        0x85: tiles("O", G="04-06", M="38-3d", D="3e 3f"),
        0x86: tiles("B", M="1f-3f"),
        0x87: tiles("M", O="20-2b", R="2c-3f"),
        0x88: tiles("K", R="01 0f-17", M="18 19 32-34"),
        0x89: tiles("K", M="14-17", B="18-3f"),
        0x8A: tiles("G", M="1b-1f 3e 3f", O="20-2f", R="30-37", K="38-3d"),
        0x8B: tiles("K", M="01 05-08 0a 10-17 1a-1f"),
        0x8C: tiles("K", O="3e 3f"),
        0x8D: tiles("K", O="2a-3d", G="3e 3f"),
        0x8E: tiles("M", G="00-05", R="06-11", O="12-1a", K="1b-1d"),
        0x8F: tiles("K", O="0a-2f", M="30-3f"),
        0xA0: tiles("K", R="1c-24", B="30-34 37-3f", O="35 36"),
        0xA1: tiles("B", M="16-19", O="1a-1d"),
        0xA2: tiles("B", O="2d-35", K="36-39", G="3a-3f"),
        0xA3: tiles("G", O="12 13 1e 1f", D="20-3f"),
        0xA4: tiles("K", O="20-25", D="26-30"),
        0xA5: tiles("G"), 0xA6: tiles("O"), 0xA7: tiles("O"), 0xA8: tiles("M", R="0a 0c"), 0xA9: tiles("M"),
        0xAA: tiles("D", M="2a-3f"), 0xAB: tiles("D"),
    }
    for number, text in ORANGE_TILES.items():
        for tile in ranges(text):
            result[number][tile] = "N"
    for tile, letter in portraits.letters().items():
        result[PORTRAITS][tile] = letter
    return result


def second(rom):
    """{(set, tile): mask} of the second sprites"""
    result = {}
    for (number, tile), text in BEAK.items():
        mask = np.zeros((8, 8), bool)
        for point in points(text):
            mask[point] = tile_set(rom, number)[tile][point] == WHITE_VALUE
        result[number, tile] = mask
    return result


def shaded(rom):
    """{(set, tile): (address, pixels)} of the shaded copies in video bank 1"""
    result = {}
    for tile in (tile for group in PICKUPS for tile in group):
        pixels = tile_set(rom, DARKWING_MORE)[tile]
        result[DARKWING_MORE, tile] = TILES_AT[DARKWING_MORE] + 16 * tile, np.where(pixels > 0, 1, 0)
    for (number, tile), place in SIGN.items():
        pixels = tile_set(rom, number)[tile]
        result[number, tile] = 0x8000 + 16 * place, np.where(pixels == 3, 2, pixels)
    return result


def palette_numbers(rom):
    """{set: a byte for each tile}: the palette in bits 0-2 and, if it is drawn twice, bit 7 and the second one's palette in bits
    4-6. Bit 3 and a palette in bits 4-6 if it has a shaded copy."""
    result = {number: [ORDER.index(letter) for letter in row] for number, row in set_letters().items()}
    for number, tile in second(rom):
        result[number][tile] |= 0x80 | ORDER.index("O") << 4
    for number, tile in shaded(rom):
        result[number][tile] |= 0x08 | ORDER.index("M") << 4
    return result


def second_tiles(rom):
    """[(address, pixels)] in video bank 1"""
    return [(TILES_AT[number] + 16 * tile, overlay_tile(mask)) for (number, tile), mask in second(rom).items()]
