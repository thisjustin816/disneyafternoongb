"""DuckTales 2's characters: an object palette letter for every tile of every sprite set, and the tiles that are drawn twice.

Scrooge has an orange beak and orange legs, and a red coat. A tile that needs both colors is drawn twice: the orange part is a second
sprite in front, whose tile is in video bank 1."""
import numpy as np

from engine.graphics import SET_TILES, tile_set
from engine.tables import overlay_tile
from tools import BLACK, WHITE, letters, points

# Colors for tile values 1 to 3. The items and the bridge in the window sets are both background and characters, with one palette
# number for both, so gold is the third palette here as it is there.
PALETTES = {
    "R": [BLACK, "D82000", WHITE], "O": [BLACK, "F89000", WHITE], "Y": [BLACK, "E8B000", "FFF8C0"], "K": [BLACK, "B05800", "FFD8A0"],
    "M": [BLACK, "8088A0", WHITE], "B": [BLACK, "2868F8", WHITE], "P": [BLACK, "F07098", WHITE], "G": [BLACK, "18A000", "F0FFC0"]}
# A scene can use other colors for a letter. In the castle only gems are blue, and their outline and highlight are the two grays of the
# armor on the wall.
IN_SCENE = {4: {"P": [BLACK, "9038C8", WHITE], "B": ["484858", "2868F8", "A0A0B0"]}, 8: {"P": [BLACK, "A8E0FF", WHITE]}}
ORDER = list(PALETTES)

SCROOGE, SCROOGE_MORE, PORTRAIT = 0x80, 0x81, 0xA0
TILES_AT = {SCROOGE: 0x8000, SCROOGE_MORE: 0x8400, PORTRAIT: 0x8400}

# Scrooge's tiles that are orange as a whole
ORANGE_TILES = {SCROOGE: "05 07 0b 14 15 17 1e 39 3b", SCROOGE_MORE: "01 02 0a 10 12 18 21 22 24"}
# The orange pixels in his other tiles
ORANGE_PIXELS = {
    SCROOGE: {
        0x03: "3:0-7", 0x04: "3-4:0-7", 0x06: "1-7:0-7", 0x09: "3:0-7 4:7", 0x0A: "3-4:0-7", 0x0C: "3-7:0-7", 0x0D: "1-7:0-7",
        0x0F: "3:0-7 4:7", 0x10: "3-4:0-7", 0x11: "5-7:0-7", 0x13: "3:0-7 4:7", 0x1B: "3:0-7 4:5-7", 0x1C: "3-4:0-7", 0x1D: "3-7:0-7",
        0x20: "3:0-7 4:7", 0x21: "3-4:0-7", 0x22: "3:0-7 4:6-7", 0x23: "3-4:0-7", 0x24: "3-7:0-7", 0x26: "3:4-7 4:6-7", 0x27: "3-4:0-7",
        0x28: "3-7:0-7", 0x29: "2-7:0-7", 0x2B: "3:0-7 4:6-7", 0x2C: "5:7 7:5-7", 0x2D: "3-7:0-7", 0x2E: "1-7:0-7", 0x31: "3:0-7",
        0x33: "3-7:0-7", 0x34: "3-7:0-7", 0x37: "3:0-7", 0x38: "3-4:0-7", 0x3A: "2-7:0-7", 0x3F: "2:0-7"},
    SCROOGE_MORE: {
        0x00: "2-3:0-7", 0x03: "2-7:0-7", 0x04: "2-7:0-7", 0x08: "6-7:0-7", 0x09: "2:4-7 6-7:0-7", 0x0E: "3:5-7", 0x0F: "2-3:0-7 7:5-7",
        0x19: "2:4-7 6-7:0-7", 0x20: "1:6-7 2:4 3:4 4:5 5:5-7", 0x26: "3:0-7 4:7", 0x27: "3-4:0-7", 0x2A: "3-7:0-7", 0x2B: "3:0-7",
        0x2C: "3-4:0-7"},
}
RED_WITHOUT_COAT = SCROOGE, 0x2C             # it has orange pixels only, but its letter below is red
EYE = {0x0C: "3-7:6"}               # in his portrait the second sprite is his eye
# At most this many red pixels beside the orange turn black: a second sprite can cost another character a piece in a crowded row.
FEW = 6
# Gray shading on his face that becomes white
SHADING = {0x18: "6-7:0-7", 0x19: "6-7:0-7", 0x1B: "0-2:0-7", 0x1C: "0-2:0-7", 0x1F: "5-7:0-7"}

# A suit of armor in the castle stands in the game's second palette, as dim as the ones on the wall, until it wakes up:
# {(set, tile): tile number in the level}
ARMOR = {**{(0x86, tile): tile + 0x66 for tile in range(0x32, 0x40)}, **{(0x87, tile): tile + 0xA6 for tile in range(0x0A)}}
DIM = np.array([0, 0, 1, 3])                # the new value for each tile value, for palette B
# The gem that is worth five times as much is the same picture in the second palette. It is red.
RED_GEM = 0x33, 0x34


def scrooge(rom):
    """Returns {(set, tile): (letter, mask)} of the second sprites, {(set, tile): pixels} of redrawn tiles, and {set: the tiles that
    are orange without a second sprite}."""
    second, redrawn = {}, {}
    orange = dict(ORANGE_TILES)
    for number, tiles in ORANGE_PIXELS.items():
        original = tile_set(rom, number)
        for tile, text in tiles.items():
            mask = np.zeros((8, 8), bool)
            for y, x in points(text):
                mask[y, x] = original[tile][y, x] == 2
            pixels = original[tile].copy()
            for y, x in points(SHADING.get(tile, "") if number == SCROOGE else ""):
                pixels[y, x] = 0
            red = (pixels == 2) & ~mask
            if red.any() and red.sum() > FEW:
                second[number, tile] = "O", mask
                continue
            if red.any():
                pixels[red] = 1
                redrawn[number, tile] = pixels
            if (number, tile) != RED_WITHOUT_COAT:
                orange[number] += f" {tile:02x}"
    eye = {(PORTRAIT, tile): ("P", mask_of(tile_set(rom, PORTRAIT)[tile], text)) for tile, text in EYE.items()}
    return second | eye, face(rom) | redrawn, orange


def mask_of(tile, text):
    mask = np.zeros((8, 8), bool)
    for y, x in points(text):
        mask[y, x] = tile[y, x] == 2
    return mask


def face(rom):
    """His face without gray shading, and the red band on the hat in his portrait"""
    redrawn = {}
    portrait = tile_set(rom, PORTRAIT)
    for tile in (0x0D, 0x0F):
        pixels = portrait[tile].copy()
        pixels[5:7][pixels[5:7] == 1] = 2
        redrawn[PORTRAIT, tile] = pixels
    for tile, text in SHADING.items():
        pixels = tile_set(rom, SCROOGE)[tile].copy()
        for y, x in points(text):
            if pixels[y, x] == 2:
                pixels[y, x] = 3
        redrawn[SCROOGE, tile] = pixels
    return redrawn


def set_letters(orange):
    """{set: the letters of its tiles}"""
    def tiles(default, **others):
        return letters(SET_TILES, default, **others)

    return {
        0x80: tiles("R", O=orange[SCROOGE], M="2a 2c 35 36"),
        0x81: tiles("R", O=orange[SCROOGE_MORE], M="0b 0c 25 38 3d-3f", K="2e 2f 36", B="30 32-34 3a", Y="31 37 3b 3c", P="35"),
        0x82: tiles("K", G="11-1e 22-24 27-29", B="1f 20", R="21 25 26", O="2a-31", M="32-3f"),
        0x83: tiles("G", K="00-10 2b", B="16 17 1b-1d", M="2e-3b 3e 3f", Y="3c 3d"),
        0x84: tiles("K", M="01 06 08 09 10-1a 1f-25 2f-35", Y="1b-1e 26-2e 36-3d", G="3e 3f"),
        0x85: tiles("B", G="00-02 09-0d", O="03-08 0e-11", Y="12 17 18", K="19-28", M="29-2c"),
        0x86: tiles("M", B="00-10", Y="1d-21"),
        0x87: tiles("O", M="00-09 0e-11", Y="0a-0d", K="14-1d"),
        0x88: tiles("B", R="1e 20", K="1f 21 34 36", O="00-1d"),
        0x89: tiles("B", Y="20-3f"),
        0x8A: tiles("K", Y="00-10"),
        0x8B: tiles("P", K="00-02", Y="03-05 12 13"),
        0x8C: tiles("M", O="01 0b-0e 17 19 1d 1f 27", B="0f 11 1a 1b 1c 1e", P="16 18", R="26 28", K="00 02-09 10 12"),
        0x8D: tiles("M", Y="3d 3e", K="06 08 0a"),
        0x8E: tiles("Y", R="00 01"),
        0x8F: tiles("M"),
        0xA0: tiles("O", K="34-36 1c 1e 1f 21", M="37-3f", R="0d 0f", P="0e"),
        0xC7: tiles("M", Y="24-2f"),
        **{number: tiles("M") for number in (0xA1, 0xC2, 0xC4)},
    }


def shaded(rom):
    """{(set, tile): (address, pixels, letter)} of the shaded copies in video bank 1"""
    result = {(SCROOGE_MORE, tile): (TILES_AT[SCROOGE_MORE] + 16 * tile, tile_set(rom, SCROOGE_MORE)[tile], "R") for tile in RED_GEM}
    for (number, tile), place in ARMOR.items():
        result[number, tile] = 0x8000 + 16 * place, DIM[tile_set(rom, number)[tile]], "B"
    return result


def palette_numbers(second, orange, copies):
    """{set: a byte for each tile}: the palette in bits 0-2 and, if it is drawn twice, bit 7 and the second one's palette in bits
    4-6. Bit 3 and a palette in bits 4-6 if it has a shaded copy."""
    result = {}
    for number, row in set_letters(orange).items():
        result[number] = [ORDER.index(letter) for letter in row]
        for tile in range(SET_TILES):
            if (number, tile) in second:
                result[number][tile] |= 0x80 | ORDER.index(second[number, tile][0]) << 4
    for (number, tile), (_, _, letter) in copies.items():
        result[number][tile] |= 0x08 | ORDER.index(letter) << 4
    return result


def second_tiles(second):
    """[(address, pixels)] in video bank 1"""
    return [(TILES_AT[number] + 16 * tile, overlay_tile(mask)) for (number, tile), (_, mask) in second.items()]
