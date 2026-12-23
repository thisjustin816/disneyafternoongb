"""Darkwing Duck's characters: an object palette letter for every tile of every sprite set, and the tiles that are drawn twice.

Darkwing has a purple coat, white gloves and an orange beak and feet. The Game Boy has the beak and feet in white. Those tiles get a
palette with orange for white. A tile with both beak and glove is drawn twice: the orange part is a second sprite in front, whose tile
is in video bank 1."""
import numpy as np

from engine.graphics import SET_TILES, tile_set
from engine.tables import overlay_tile
from tools import BLACK, WHITE, letters, points, ranges

# Colors for tile values 1 to 3
PALETTES = {
    "D": [BLACK, "9030FF", WHITE], "O": [BLACK, "F89000", WHITE], "G": [BLACK, "18A000", "F0FFC0"], "K": [BLACK, "B05800", "FFD8A0"],
    "M": [BLACK, "8088A0", WHITE], "B": [BLACK, "2868F8", WHITE], "R": [BLACK, "E02020", WHITE], "N": [BLACK, "9030FF", "F89000"]}
# On the map two portraits need three colors each.
ON_MAP = {"R": ["D01850", "F89000", WHITE], "N": ["8A28FF", "F89000", WHITE]}
ORDER = list(PALETTES)

DARKWING, DARKWING_MORE, OPENING, PORTRAITS, OPENING_2, OPENING_3 = 0x80, 0x81, 0x82, 0xA3, 0xAA, 0xAB
TILES_AT = {DARKWING: 0x8000, DARKWING_MORE: 0x8400, OPENING: 0x8800, OPENING_2: 0x8800}
WHITE_VALUE = 3

ORANGE_TILES = {
    DARKWING: "03 04 06-08 0a-0d 11 12 14-19 1a 1b 1d-1f 21-23 2a 2d-38 3a-3c 3e", DARKWING_MORE: "01-04 09-0c 0e-10 12-16 18 19 1f-23",
    OPENING: "08 09 0b 1f", OPENING_2: "06 15 17 19 0e-13 18 1a-29"}
# The beak in the tiles that are drawn twice
BEAK = {
    (DARKWING, 0x2B): "0-4:0-7", (DARKWING_MORE, 0x00): "0-2:0-7", (DARKWING_MORE, 0x08): "0-2:0-7", (DARKWING_MORE, 0x17): "0-1:0-7",
    (DARKWING_MORE, 0x1E): "0-3:0-7", (OPENING, 0x05): "2:3-7 3:4", (OPENING, 0x1B): "4:4-7 5:3-4", (OPENING, 0x1D): "3:0",
    (OPENING, 0x17): "5-7:0-7", (OPENING_2, 0x0C): "0:0-7", (OPENING_2, 0x0A): "0:5-7"}

# Both portraits: the tiles by row, and the new value for each old one. The beak of the second one is orange where it was not dark.
PORTRAIT_TILES = {"R": [[0x27, 0x29, 0x2B], [0x2C, 0x2E, 0x30], [0x2D, 0x2F, 0x31]], "N": [[0x20, 0x22, 0x24], [0x21, 0x23, 0x25], [0x26, 0x28, 0x2A]]}
PORTRAIT_VALUES = {"R": [1, 0, 2, 3], "N": [1, 0, 1, 3]}
PORTRAIT_BEAK = "10:8-14 11:6-14 12:10-13"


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
        0x88: tiles("K", R="01 10-17", M="18 19 32-34"),
        0x89: tiles("K", M="14-17", B="18-3f"),
        0x8A: tiles("G", M="1b-1f 3e 3f", O="20-2f", R="30-37", K="38-3d"),
        0x8B: tiles("K", M="01 05-08 0a 10-17 1a-1f"),
        0x8C: tiles("K", O="3e 3f"),
        0x8D: tiles("K", O="20-3d", G="3e 3f"),
        0x8E: tiles("M", G="00-05", R="06-11", O="12-1a", K="1b-1d"),
        0x8F: tiles("K", O="0a-2f", M="30-3f"),
        0xA0: tiles("K", R="1c-24", B="30-34 37-3f", O="35 36"),
        0xA1: tiles("B", M="16-19", O="1a-1f"),
        0xA2: tiles("B", O="2d-35", K="36-39", G="3a-3f"),
        0xA3: tiles("G", O="12 13 1e 1f", D="20-3f"),
        0xA4: tiles("K", O="20-25", D="26-30"),
        0xA5: tiles("G"), 0xA6: tiles("O"), 0xA7: tiles("O"), 0xA8: tiles("M", R="0a 0c"), 0xA9: tiles("M"),
        0xAA: tiles("D", M="2a-3f"), 0xAB: tiles("D"),
    }
    for number, text in ORANGE_TILES.items():
        for tile in ranges(text):
            result[number][tile] = "N"
    for letter, rows in PORTRAIT_TILES.items():
        for tile in sum(rows, []):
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


def palette_numbers(rom):
    """{set: a byte for each tile}: the palette in bits 0-2 and, if it is drawn twice, bit 7 and the second one's palette in bits 4-6"""
    result = {number: [ORDER.index(letter) for letter in row] for number, row in set_letters().items()}
    for number, tile in second(rom):
        result[number][tile] |= 0x80 | ORDER.index("O") << 4
    return result


def second_tiles(rom):
    """[(address, pixels)] in video bank 1"""
    return [(TILES_AT[number] + 16 * tile, overlay_tile(mask)) for (number, tile), mask in second(rom).items()]


def portraits(rom):
    """{tile: pixels} of the two portraits on the map. The background's gray showed through both. Each now has black behind it and three
    colors of its own. More sprites would not fit: the map already uses all 40."""
    tiles, result = tile_set(rom, PORTRAITS), {}
    for letter, rows in PORTRAIT_TILES.items():
        old = np.block([[tiles[tile] for tile in row] for row in rows])
        pixels = np.array(PORTRAIT_VALUES[letter])[old]
        if letter == "N":
            for point in points(PORTRAIT_BEAK):
                if old[point] > 1:
                    pixels[point] = 2
        for y, row in enumerate(rows):
            for x, tile in enumerate(row):
                result[tile] = pixels[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
    return result
