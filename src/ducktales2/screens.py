"""DuckTales 2's title and map in the colors of the NES version. Every pixel gets the name of a color first."""
import numpy as np

from engine.graphics import Screen, stored_layout
from recolor import match_palettes, parts
from tools import box, cell

COLORS = {
    "sky": "0D57FF", "navy": "2400B8", "white": "FFFFFF", "peach": "FFCB9B", "gold": "FA9E00", "red": "D02800", "black": "000000",
    "eye": "A8E0FF", "sea": "9085FF", "foam": "E8E8FF", "sand": "FA9E00", "green": "00A000", "leaf": "43F611", "cream": "FFD59A",
    "light": "FFF4D8", "gray 1": "A8A8A8", "gray 2": "606060",
    "night": "081048"}
LIGHT, MIDDLE, DARK, OUTLINE = range(4)         # tile values
LETTERS = 0xC4                                  # the set with the letters keeps the colors of its scene


def palettes(**names):
    return {letter: [COLORS[name] for name in text.split(", ")] for letter, text in names.items()}


TITLE_PALETTES = palettes(
    T="sky, peach, navy, white", B="sky, white, navy, black", R="sky, gold, red, black", O="sky, peach, gold, black",
    W="sky, white, peach, black", H="sky, white, red, black", K="sky, white, gold, black", E="gold, white, eye, black")
MAP_PALETTES = palettes(
    X="night, gray 2, gray 1, white", F="white, gray 1, gray 2, black", A="foam, sand, sea, black", G="leaf, sand, green, black",
    D="light, sand, cream, black", I="sand, cream, sea, black")

TITLE_LAYOUT, TITLE_SETS = 0x14EF7, (0xC6, 0xC7, LETTERS, 0xC5)
PRESS_START = 11, 4, "10 12 05 13 13 00 13 14 01 12 14"      # row, column, tiles
STRIPES = "navy sky black white white black sky navy".split()
HOLES = (51, 25), (52, 42), (57, 56)            # pixels in the holes of the letters

MAP_LAYOUT, MAP_SETS = 0x16A95, (0xE5, LETTERS, LETTERS, 0xE4)
LAND, LAND_MORE = 0xE4, 0xE5
WINDOW = ["9c 9d 9d 9f", "9e 40 40 b1", "9e 40 40 b1", "a0 b0 b0 a1"]          # the frames around the two faces, from row 14
FIRE = {0x71: 0x74, 0x72: 0x75, 0x73: 0x76, 0x81: 0x84, 0x82: 0x85, 0x83: 0x86}    # the second picture of an animation


def title(rom):
    layout = stored_layout(rom, TITLE_LAYOUT)
    row, column, text = PRESS_START
    layout[row, column:column + len(text.split())] = [int(tile, 16) for tile in text.split()]
    screen = Screen(rom, layout, TITLE_SETS)
    shade = screen.pixels
    target = np.full(shade.shape, "black", object)

    def paint(area, color, *shades):
        target[area & np.isin(shade, shades) if shades else area] = color

    def row_box(row, left=0, right=159):
        return box(left, row * 8, right, row * 8 + 7)

    everywhere = box(0, 0, 159, 143)
    numbers, found = parts(shade == LIGHT)
    background = np.isin(numbers, [number for number, size, _, _, top, bottom in found if top >= 14 and bottom <= 120 and size > 1500])
    paint(everywhere, "white", LIGHT)
    paint(everywhere, "gold", MIDDLE)
    paint(everywhere, "red", DARK)
    # The letters
    paint(box(50, 40, 63, 66), "peach", LIGHT)
    paint(box(90, 24, 103, 40) | box(88, 40, 103, 62), "peach", MIDDLE)
    paint(box(139, 31, 159, 62), "peach", LIGHT)
    paint(box(139, 31, 159, 62), "gold", DARK)
    for hole in HOLES:
        paint(numbers == numbers[hole], "sky")
    # Scrooge's hat, brow, face and beak
    paint(box(15, 13, 41, 23) | box(15, 27, 40, 31), "white", MIDDLE)
    paint(box(15, 13, 41, 23) | box(15, 27, 40, 31) | box(16, 31, 18, 34), "black", DARK)
    paint(box(25, 24, 36, 26), "red", MIDDLE, DARK)
    paint(box(17, 31, 42, 44), "white", MIDDLE)
    paint(box(20, 36, 26, 41), "white", DARK)
    paint(box(28, 33, 36, 44) | box(37, 32, 41, 40), "eye", MIDDLE)
    paint(box(36, 41, 40, 44), "black", DARK)
    paint(box(42, 38, 47, 41), "white", MIDDLE)
    paint(box(26, 45, 48, 53) | box(24, 41, 27, 46) | box(43, 43, 48, 44), "gold", LIGHT, MIDDLE)
    paint(box(25, 41, 27, 41), "gold", DARK)
    paint(box(117, 45, 125, 54), "black", LIGHT)
    disney = box(104, 16, 152, 31) & ~box(104, 28, 105, 31)
    paint(disney | row_box(11, 32, 119), "sky", LIGHT)
    paint(background, "sky")
    chest = box(110, 86, 159, 112)
    paint(chest & ~background, "peach", LIGHT)
    paint(chest, "gold", MIDDLE, DARK)
    # The stripes above and below
    paint(row_box(0) | row_box(17), "sky", LIGHT)
    paint(row_box(0) | row_box(16) | row_box(17), "navy", MIDDLE)
    paint(row_box(16), "black", DARK)
    for row in (1, 15):
        for line, color in enumerate(STRIPES):
            paint(box(0, row * 8 + line, 159, row * 8 + line) & ~box(28, 13, 34, 15), color)
    paint(box(104, 16, 152, 32) & ~box(104, 28, 105, 32), "peach", OUTLINE)
    paint(row_box(11, 32, 119), "white", OUTLINE)
    return screen, target


def world_map(rom):
    stored = stored_layout(rom, MAP_LAYOUT)
    layout = np.zeros((18, 20), np.uint8)
    layout[:len(stored)] = np.vectorize(lambda tile: FIRE.get(tile, tile))(stored)
    for row, text in enumerate(WINDOW, 14):
        layout[row, :4] = layout[row, 16:] = [int(tile, 16) for tile in text.split()]
    screen = Screen(rom, layout, MAP_SETS)
    shade = screen.pixels
    target = np.array(["white", "gray 1", "gray 2", "black"], object)[shade]
    for y in range(18):
        for x in range(20):
            number, tile = screen.key(y, x)
            here, colors = shade[cell(y, x)], target[cell(y, x)]
            if number == LETTERS:
                colors[here == LIGHT], colors[here == OUTLINE] = "black", "white"
                continue
            if not (3 <= y <= 12 and 1 <= x <= 18) or number == LAND and tile in (0x08, 0x09, 0x18, 0x19, 0x28, 0x29):
                continue
            colors[here == LIGHT], colors[here == MIDDLE], colors[here == DARK] = "foam", "sand", "sea"
            map_tile(number, tile, here, colors)
    numbers, found = parts(shade == DARK)
    pyramid = numbers[79, 22]
    sea = np.isin(numbers, [number for number, size, *_ in found if size > 400 and number != pyramid])
    not_sea = (shade == DARK) & ~sea
    for y, x in (9, 16), (9, 17), (10, 16), (10, 17), (11, 16), (11, 17), (9, 10), (9, 11), (10, 10), (10, 11), (3, 14):
        target[cell(y, x)][not_sea[cell(y, x)]] = "sand"
    volcano = box(75, 71, 92, 81)
    target[volcano & (shade <= MIDDLE)] = "cream"
    target[volcano & not_sea] = "sand"
    target[(numbers == pyramid) & box(16, 72, 31, 87)] = "sand"
    target[box(16, 84, 31, 87) & (shade == MIDDLE)] = "cream"
    return screen, target


def map_tile(number, tile, shade, colors):
    """The forest, the pyramid and the shores"""
    if (number, tile) in ((LAND, 0x12), (LAND, 0x13), (LAND, 0x22)):
        colors[shade == DARK] = "green"
        numbers, found = parts(shade == MIDDLE)
        colors[np.isin(numbers, [part for part, size, *_ in found if tile == 0x12 or size < 6])] = "leaf"
    elif number == LAND and tile in (0x14, 0x15, 0x20, 0x21, 0x23, 0x24, 0x25) or (number, tile) == (LAND_MORE, 0x18):
        colors[shade == DARK], colors[shade == LIGHT] = "cream", "light"
    elif (number, tile) == (LAND_MORE, 0x1B):
        colors[shade == DARK] = "green"
    elif number == LAND_MORE and tile in (0x00, 0x15, 0x16) or (number, tile) == (LAND, 0x30):
        colors[shade == DARK] = "cream"
    elif number == LAND_MORE and 0x07 <= tile <= 0x0B:
        colors[shade == LIGHT], colors[shade == MIDDLE] = "sea", "cream"


def recolored(screen, target, palettes):
    """{(set, tile): letter} and {(set, tile): pixels}, without the letters of the texts"""
    chosen, tiles = match_palettes(target, screen.keys(), palettes, COLORS)
    return ({key: letter for key, letter in chosen.items() if key[0] != LETTERS}, {key: tile for key, tile in tiles.items() if key[0] != LETTERS})
