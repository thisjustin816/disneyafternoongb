"""DuckTales' characters: an object palette letter for every tile of every sprite set, and Scrooge's tiles that are drawn twice.

Scrooge has an orange beak and orange legs, and a red coat. A tile that needs both colors is drawn twice: the orange part is a second
sprite in front, whose tile is in video bank 1. Scrooge's tiles are numbered as in video memory (see art.py)."""
import numpy as np

from ducktales.art import SCROOGE, SCROOGE_MORE
from engine.tables import overlay_tile
from tools import BLACK, WHITE, grid, points

# Colors for tile values 1 to 3
PALETTES = {
    "R": [BLACK, "D82000", WHITE], "O": [BLACK, "FA9E00", WHITE], "G": [BLACK, "18A000", "F0FFC0"], "K": [BLACK, "B05800", "FFD8A0"],
    "M": [BLACK, "8088A0", WHITE], "B": [BLACK, "2868F8", WHITE], "P": [BLACK, "F07098", WHITE], "Y": [BLACK, "E8B000", "FFF8C0"]}
ORDER = list(PALETTES)
FIRST_SET, LAST_SET = 0x28, 0x3F

LETTERS = {
    0x30: grid("""
        O O O R R O O R
        R R O R R O R O
        O O O R O O O O
        R O O R O O R O
        R R R R R O O O
        R R O R R O R O
        O O O O O O O O
        R O R O O O O O"""),
    0x31: grid("""
        O R R R R O O O
        O O R R R O R R
        O O O O R R R O
        R O O O R O R O
        R O R O R R O O
        O O R O O R O O
        Y Y O O O O O O
        O O O O O O O O"""),
    0x32: grid("""
        K K K K K K G G
        K K K G G G G G
        K K K G G G G G
        G G G G K K G G
        G G K K K K K K
        K K K K K K K K
        K K K K K K K K
        K K K K K K K K"""),
    0x33: grid("""
        R R R R G G K K
        R R R R G G K K
        G G G G G K K K
        K M M M M M K K
        K M M M M M K M
        K M M M M M M M
        M M Y Y M M M M
        Y Y Y Y M M M M"""),
    0x34: grid("""
        R R K K K O O O
        O O O O K K K K
        R R K K K K K K
        M M M M M M M M
        M M M M M M M M
        B B B B B B B B
        B O B B P P M M
        B B B B O P M M"""),
    0x35: grid("""
        B B B B B B B B
        O O B B B B B B
        B B K K K K M M
        K K K Y Y Y M M
        K K K Y Y Y Y Y
        K K K Y Y Y Y Y
        K K B B M M M M
        K K B B M M M M"""),
    0x36: grid("""
        M M M M M K K O
        M M O M M K K K
        M M B B K K K K
        M M B B K K K K
        K K K O K K K K
        O O O O O O O O
        O O O O K K K K
        O O O O K K K K"""),
    0x37: grid("""
        B B B O O O B B
        B B B B B B O O
        O O O O O O B B
        B B B B B B B B
        B B B B B P P P
        B B B O O P P M
        P P P P P P B B
        P P P P P P B B"""),
    0x2A: grid("""
        M M M M M O O O
        M M M O O O O O
        O O O O O O O O
        O O O K K K O O
        K K K M M K K K
        K K K M M M M O
        K K K M M M M M
        M M M M M M M M"""),
    0x2B: grid("""
        R R R R G G G G
        R R R R G G G O
        R R G G G G G O
        M M M M M M M M
        M M M M M M M M
        M M M M M M M M
        M M M M M M M M
        M M M M M M M M"""),
    0x2C: grid("""
        M M Y Y Y Y O O
        M M M K K K K O
        M M M K K K Y Y
        M M M K K K Y Y
        K K K B B Y Y Y
        K K K B B Y Y Y
        K K K K K Y Y Y
        M M M K K K K Y"""),
    0x2D: grid("""
        M M M M M M M M
        M M M M M M M M
        M M M M M M M M
        M K O O B B B O
        M K O O O B B B
        O B B B O B B B
        B B B B B B B B
        B B B B B B B M"""),
    0x29: ["M"] * 64, 0x2F: ["O"] * 56 + ["R"] * 8, 0x3D: ["R"] * 64, 0x3E: ["G"] * 64,
}
# The orange pixels in Scrooge's red tiles
ORANGE = {
    0x70: "3:4-5 4:7", 0x72: "3:4-5 4:5-7", 0x0C: "3:4-5 4:6-7", 0x11: "3:5-6 4:7", 0x14: "3:6-7", 0x1A: "2:6-7 6:7 7:0-7",
    0x1C: "4:0 5:0 6:0-1 7:0-2", 0x1F: "3:4-5 4:6-7", 0x2E: "2:4 3:3 3:5-6 4:4 5:5 6:6 7:7", 0x36: "3:4-5 4:6-7", 0x38: "3:3-4",
    0x3E: "1:0 2:0 3:7", 0x44: "3:5-6 4:7", 0x48: "3-6:0-7", 0x4A: "3:5-6 4:7", 0x4D: "3:5-6 4:7", 0x51: "1:6-7 2:4 3:4 4:5 5:5-7",
    0x56: "3:5-6 4:7", 0x5D: "2:7 3:0 3:7 4:5-6"}
# Orange tiles with a handful of red pixels. Those turn black, because a second sprite can cost another character a piece in a
# crowded row. The text is the orange part.
FEW_RED = {
    0x46: "7:3-5", 0x05: "3-4:0-7", 0x45: "3-4:0-7", 0x4E: "3-4:0-7", 0x55: "3-7:0-7", 0x21: "3-7:0-7", 0x25: "3-7:0-7", 0x1D: "5-7:0-7"}
# Red pixels at the edge of a beak that turn black, and the rows of his face when he loses his balance: its gray turns white.
TO_BLACK = {0x08: "6-7:0-7", 0x12: "6-7:0-7", 0x26: "0:0-7", 0x52: "7:0-7", 0x5E: "0:0-7"}
TO_WHITE = {0x60: 8, 0x62: 8, 0x63: 8, 0x72: 2, 0x73: 1}
RED_GEM = 0x6F, 0x7F         # the big gem: in the game's second palette it is worth more, and red
OUTLINE, COLORED, LIGHT = 1, 2, 3               # tile values


def second_tiles(tiles):
    """{tile: pixels} of the second sprites"""
    result = {}
    for tile, text in ORANGE.items():
        mask = np.zeros((8, 8), bool)
        for point in points(text):
            mask[point] = tiles[tile][point] == COLORED
        result[tile] = overlay_tile(mask)
    return result


def redrawn(tiles):
    """{tile: pixels} of the tiles that change"""
    result = {}
    for tile, text in FEW_RED.items():
        pixels, orange = tiles[tile].copy(), np.zeros((8, 8), bool)
        for point in points(text):
            orange[point] = True
        pixels[(pixels == COLORED) & ~orange] = OUTLINE
        result[tile] = pixels
    for tile, text in TO_BLACK.items():
        pixels = tiles[tile].copy()
        for point in points(text):
            if pixels[point] == COLORED:
                pixels[point] = OUTLINE
        result[tile] = pixels
    for tile, rows in TO_WHITE.items():
        pixels = tiles[tile].copy()
        pixels[:rows][pixels[:rows] == COLORED] = LIGHT
        result[tile] = pixels
    return result


def set_of(tile):
    """Which of his sets a tile of Scrooge is in"""
    return SCROOGE_MORE if tile & 8 else SCROOGE


def palette_numbers(number):
    """A byte for each tile of a set: the palette, bit 7 if it is drawn twice, and bit 3 if it is red in the game's second palette"""
    row = [ORDER.index(letter) for letter in LETTERS.get(number, ["R"] * 64)]
    for tile in ORANGE:
        if set_of(tile) == number:
            row[tile // 16 * 8 + tile % 8] |= 0x80
    for tile in RED_GEM:
        if set_of(tile) == number:
            row[tile // 16 * 8 + tile % 8] |= 0x08
    return row
