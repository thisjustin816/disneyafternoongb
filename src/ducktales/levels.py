"""DuckTales' levels: a palette letter for every tile of every background set, the palettes, and the Amazon's redrawn plants.

A palette lists its colors for tile values 0 to 3, which the game shows from dark to light. H is the status bar, Z the hearts."""
import numpy as np

from ducktales.art import floors, video_number, video_tiles
from tools import BLACK, WHITE, cell, flood, grid, tinted_by_name

HUD = [BLACK, "585858", "A8A8A8", WHITE]
HEARTS = [BLACK, "585858", "E01800", WHITE]
AMAZON, HIMALAYAS, TRANSYLVANIA, MINES, MOON = LEVELS = 0x38, 0x39, 0x3A, 0x3B, 0x3C        # the background set of each
# What each level and its status bar have in place of black
DARK = {AMAZON: "082820", TRANSYLVANIA: "200840", MINES: "102038", HIMALAYAS: "081048", MOON: "081048"}
PALETTES = {
    AMAZON: {
        "L": ["003000", "007800", "28C000", "0D57FF"], "T": ["381800", "804000", "40A000", "0D57FF"],
        "G": [BLACK, "007000", "48D800", "0D57FF"], "D": [BLACK, "502000", "984800", "D07820"], "S": [BLACK, "484848", "909090", "E8E8E8"],
        "K": [BLACK, "284800", "18A800", "98F030"]},
    TRANSYLVANIA: {
        "P": [BLACK, "284800", "587800", "98B020"], "S": [BLACK, "404040", "787878", "B8B8B8"], "Y": [BLACK, "586800", "A8A000", "F8F0A0"],
        "B": [BLACK, "602800", "A05000", "E09850"], "M": [BLACK, "506068", "98A890", WHITE], "V": [BLACK, "1028B8", "3058F8", WHITE]},
    MINES: {
        "R": [BLACK, "984000", "E88000", "FFC850"], "V": [BLACK, "203C00", "386000", "588800"], "W": [BLACK, "583000", "905820", "C89048"],
        "Y": [BLACK, "804800", "D89000", "FFF080"], "U": [BLACK, "0040B0", "3090F8", "C0F0FF"]},
    HIMALAYAS: {
        "N": [BLACK, "2070E0", "50A8FF", WHITE], "S": [BLACK, "484858", "A0A0B0", WHITE], "I": [BLACK, "0050A8", "38B0E8", "C0F8FF"],
        "O": [BLACK, "804800", "50A8FF", "F0C070"]},
    MOON: {
        "U": [BLACK, "182878", "2048A8", "5080E0"], "P": [BLACK, "0D40D0", "58A0F8", WHITE], "G": [BLACK, "006800", "20A828", "C0F8B0"],
        "S": [BLACK, "484848", "808080", "C0C0C0"], "O": [BLACK, "182878", "E88800", "FFE0A0"], "E": [BLACK, "182878", "D03020", WHITE]},
}
LETTERS = {
    AMAZON: grid("""
        K D K K S S K K
        G G T T S S K K
        L L L L K K L L
        L L L L L L L L
        S S S S L L L L
        S S S S L L L L
        S S S S S S S S
        S S S S S S S S"""),
    TRANSYLVANIA: grid("""
        M P M M S S P P
        S S S S S S P P
        Y Y Y Y B B V P
        Y Y Y Y B B P P
        M M M M Y Y P P
        M M M M Y Y P P
        M M H H H M S S
        M M H H H H S S"""),
    MINES: grid("""
        V V W W R R V V
        W W W W R R V V
        Y Y Y Y H H W W
        Y Y Y Y Y Y W W
        U U H H Y Y V V
        U U H H U U V V
        R R R R U U R R
        R R R R W W V V"""),
    HIMALAYAS: grid("""
        N N N N I I S S
        N N N N I I S S
        S S N N O O S S
        S S N N O O S S
        S S N N N N S S
        S N N N N N S S
        I I I N N N I I
        I I I N N N I I"""),
    MOON: grid("""
        P S U P G G O O
        U U U U P P O O
        G G G G H H O O
        G G G P P P O O
        O O E E P P P P
        O O E E P P P P
        E E E E E E E E
        E E E E E E E E"""),
}
# Every level has the status bar's set beside its own. The hearts and the solid tiles in it, as (row, column):
HEART_TILES = (4, 4), (5, 4)
SHARED_STONE = [(row, column) for row in (6, 7) for column in range(2, 6)]
SOLID_TILES = {AMAZON: {(6, 7): "H", (7, 7): "L"}, TRANSYLVANIA: {(6, 7): "P"}, HIMALAYAS: {(7, 6): "N", (7, 7): "N"}, MOON: {(6, 7): "U"}}


def level_palettes(level):
    return tinted_by_name({"H": HUD, "Z": HEARTS, **PALETTES[level]}, DARK[level])


def palette_numbers(level):
    """The palette number of each of the 128 background tiles"""
    names = list(level_palettes(level))
    letters = {(row, 8 + column): "H" for row in range(8) for column in range(8)}
    letters |= {(row, column): letter for row, line in enumerate(chunks(LETTERS[level])) for column, letter in enumerate(line)}
    for (row, column), letter in [(place, "Z") for place in HEART_TILES] + [(place, "S") for place in SHARED_STONE if "S" in names]:
        letters[row, 8 + column] = letter
    for (row, column), letter in SOLID_TILES.get(level, {}).items():
        letters[row, 8 + column] = letter
    return [names.index(letters[row, column]) for row in range(8) for column in range(16)]


def chunks(letters):
    return [letters[at:at + 8] for at in range(0, 64, 8)]


# In the Amazon the lightest shade was both the sky and the light on the leaves. It becomes sky only; the greens move down by one.
SKY = 3
OPEN_SKY = 0x7F                                 # the tile of the open sky
LEAVES = 0x26, 0x27, 0x36, 0x37, 0x44, 0x45, 0x46, 0x47, 0x54, 0x55, 0x56, 0x57
WITHOUT_SKY = 0x45, 0x46
TRUNKS = 0x12, 0x13
STUMPS = {0x20: range(8), 0x21: (), 0x22: (), 0x23: range(7, -1, -1)}       # the columns from the side with the sky


def amazon(rom):
    """{tile: pixels} of the plants. A light pixel is sky if the open sky reaches it in most places where the tile is."""
    plants = [*LEAVES, *TRUNKS, *STUMPS]
    reached, places = {tile: np.zeros((8, 8), int) for tile in plants}, dict.fromkeys(plants, 0)
    tiles = video_tiles(rom, floors(rom, 0)[0][0])
    for sets, layout in floors(rom, 0):
        shown = video_tiles(rom, sets)[video_number(layout)]
        pixels = shown.transpose(0, 2, 1, 3).reshape(layout.shape[0] * 8, layout.shape[1] * 8)
        sky = flood(pixels == SKY, [(y * 8, x * 8) for y, x in np.argwhere(layout == OPEN_SKY)] + borders(layout))
        for y, x in np.argwhere(np.isin(layout, plants)):
            reached[layout[y, x]] += sky[cell(y, x)] & (layout[y, x] != OPEN_SKY)
            places[layout[y, x]] += 1
    result = {}
    for tile in plants:
        if not places[tile]:
            continue
        pixels = tiles[video_number(tile)].astype(int)
        light = pixels == SKY
        lit = light & (reached[tile] * 2 <= places[tile])
        if tile in WITHOUT_SKY:
            lit = light
        if tile in STUMPS:
            sky = np.zeros((8, 8), bool)
            for y in range(8):
                for x in STUMPS[tile]:
                    if not light[y, x]:
                        break
                    sky[y, x] = True
            lit = light & ~sky
        if tile in LEAVES:
            result[tile] = np.where(light, np.where(lit, 2, SKY), np.maximum(pixels, 1) - 1)
        else:
            result[tile] = np.where(lit, 2, pixels)
    return result


def borders(layout):
    """The pixels around each tile of open sky"""
    return [(y * 8 + down, x * 8 + right) for y, x in np.argwhere(layout == OPEN_SKY) for down in range(8) for right in range(8)]
