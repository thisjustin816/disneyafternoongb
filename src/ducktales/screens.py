"""DuckTales' screens outside the levels: palettes, the palette number of each tile, and the title in the colors of the NES version."""
import numpy as np

from ducktales.art import queued_layout, tile_number, video_number, video_tiles
from ducktales.levels import HEARTS, HUD, PALETTES, AMAZON
from tools import BLACK, WHITE, cell, flood, points, ranges

SKY, RED, GOLD, EYE = "0D57FF", "D83000", "FA9E00", "A8E0FF"
STONE = PALETTES[AMAZON]["S"]
TEXT = [WHITE, "A8A8A8", "585858", BLACK]

# Each screen: its palettes, and (palette, tiles) for all tiles that do not have palette 0
TITLE = [
    [SKY, GOLD, RED, WHITE], [SKY, GOLD, RED, BLACK], [SKY, WHITE, RED, BLACK], [SKY, WHITE, EYE, BLACK], [WHITE, GOLD, RED, BLACK],
    [WHITE, GOLD, EYE, BLACK], [SKY, WHITE, GOLD, BLACK], [SKY, GOLD, RED, "90F010"]]
SCREENS = [
    (TITLE, [(1, "80-fc"), (2, "92 93 a2 a3 c1"), (3, "81-83 91 a0 a1 a4 b0-b4"), (4, "c2"), (5, "c3"), (6, "c4")]),
    ([HUD, [BLACK, "0840B8", "58A8FF", WHITE], STONE], [(1, "00-07 10-17 20-27 30-37"), (2, "32-34")]),
    ([HUD, STONE, [BLACK, "703000", "C07020", WHITE], [BLACK, "B06000", "F8C020", WHITE]],
     [(1, "04 05 14 15"), (2, "c8-cb d8-db e8-eb f8-ff cf df ef ec-ee"), (3, "db eb cc-ce dc-de")]),
    ([["F0E0B0", WHITE, "908050", BLACK]], []),
    ([TEXT, [WHITE, EYE, GOLD, BLACK], [WHITE, EYE, RED, BLACK], [WHITE, WHITE, RED, BLACK]],
     [(1, "86-8b 8d 8e 96-9b"), (2, "8c 8f 9c-9f ac-af fc-ff"), (3, "81-83 91-93 a0-a4 b0")]),
]
TITLE_SPRITES = [[WHITE, WHITE, GOLD, WHITE]] * 2 + [[WHITE, WHITE, EYE, BLACK]] * 6

LAYOUT, EMPTY, LOGO_ROWS = 0x0A198, 0x6E, 11
SETS = None, None, 0x3E, 0x3F, 0x29, 0x3D
TITLE_SETS = 0x3E, 0x3F
SHOWN = {"sky": SKY, "white": WHITE, "red": RED, "gold": GOLD, "eye": EYE, "black": BLACK}
# Pixels of the sky that show through the letters
HOLES = (40, 51), (41, 33), (51, 28), (39, 52), (36, 119), (40, 118), (38, 129), (43, 132), (45, 126), (45, 82), (45, 65)
SPACE = 0xFD                                    # in the text below
HAT = set(ranges("81-83 91-93 a0-a4"))
FACE = set(ranges("b0-b4 c1-c4"))
# The portrait of the ending: its beak is all gold, and there is no gold on the cheek. (tile, new value, pixels)
PORTRAIT = [
    (0x86, 1, "6:7 7:6-7"), (0x87, 1, "5:0-1"), (0x96, 1, "0:6"), (0x97, 3, "7:7"), (0x98, 1, "0:5 0:7 3:5"), (0x98, 2, "6:6-7 7:4-5"),
    (0x99, 0, "0:5 1:3"), (0x99, 2, "2:5-7 3:5-6 4:1-2 4:5-6 5:0 5:3"), (0x8E, 0, "1:6-7 2:7 3:7 4:7"), (0x8E, 2, "0:1-3 5:5-6")]


def palette_numbers(rules):
    row = [0] * 256
    for number, tiles in rules:
        for tile in ranges(tiles):
            row[tile] = number
    return row


def title_color(tile, value, sky, y, x):
    """The color of a pixel of the logo. value: 0 light to 3 black. x is the column in the tile."""
    if value == 0:
        return "sky" if sky else "white" if tile in HAT or tile in FACE else "gold"
    if value == 3:
        return "black"
    if tile in HAT:
        band = tile in (0x92, 0x93, 0xA2, 0xA3) and x + 8 * (tile & 15) < 30 and (tile != 0xA3 or y < 3)
        return "red" if band else "white"
    if tile in FACE:
        return {
            0xB0: lambda: "red" if value == 1 else "gold", 0xB1: lambda: "white" if value == 1 else "eye",
            0xB2: lambda: "white" if value == 1 else "eye", 0xB3: lambda: "eye", 0xB4: lambda: "eye" if x < 3 else "white",
            0xC1: lambda: "red" if value == 1 and y >= 4 and x != 4 else "white", 0xC2: lambda: "gold" if value == 2 else "red",
            0xC3: lambda: "eye" if y < 3 else "gold", 0xC4: lambda: "white" if y < 2 else "black" if y == 7 else "gold"}[tile]()
    return "red" if value == 1 else "gold"


def redrawn(rom):
    """{tile: pixels} of the title's logo and the ending's portrait, numbered as in video memory"""
    tiles = video_tiles(rom, SETS)
    layout = queued_layout(rom, LAYOUT, EMPTY)[:LOGO_ROWS]
    shown = tiles[video_number(layout)].transpose(0, 2, 1, 3).reshape(LOGO_ROWS * 8, 160)
    bottom, right = shown.shape
    edge = [(y, x) for y in range(bottom) for x in (0, right - 1)] + [(0, x) for x in range(right)]
    sky = flood(shown == 0, edge + list(HOLES))
    numbers, result = palette_numbers(SCREENS[0][1]), {}
    for (row, column), tile in np.ndenumerate(layout):
        tile = int(tile)
        if tile < 0x80 or tile == SPACE or tile in result:
            continue
        palette = TITLE[numbers[tile]]
        pixels = np.zeros((8, 8), int)
        for (y, x), value in np.ndenumerate(shown[cell(row, column)]):
            pixels[y, x] = palette.index(SHOWN[title_color(tile, value, sky[cell(row, column)][y, x], y, x)])
        result[tile] = pixels
    for tile, new, text in PORTRAIT:
        pixels = result.setdefault(tile, tiles[tile].astype(int))
        for point in points(text):
            if pixels[point] in (1, 2):
                pixels[point] = new
    return result
