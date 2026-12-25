"""Darkwing Duck's title, the portrait of the opening and the television in the colors of the NES version. Every pixel
gets the name of a color first."""
import numpy as np

from darkwing.screens import PORTRAIT_BARS
from engine.graphics import Screen, stored_layout
from recolor import match_palettes
from tools import box, flood

COLORS = {
    "black": "000000", "red": "C82C00", "salmon": "FF7858", "orange": "FA9E00", "purple": "8A14FF", "lilac": "C860FF", "peach": "FFCB9B",
    "white": "FFFFFF", "pink": "FF60FF", "green": "28F080", "indigo": "5000B0", "blue": "001CB0", "gray 2": "606060", "gray 1": "A8A8A8",
    "violet": "8A14FF", "rose": "FFC6C3", "brown": "9D5400", "steel": "606880", "silver": "B0B8C8", "comb": "D82018", "blade": "A0B0C8",
    "dim": "585858"}
DARK, MIDDLE, BRIGHT, LIGHT = range(4)          # tile values


def palettes(**names):
    return {letter: [COLORS[name] for name in text.split(", ")] for letter, text in names.items()}


TITLE_PALETTES = palettes(
    S="black, red, salmon, orange", L="black, purple, lilac, peach", O="black, purple, orange, peach", W="black, salmon, orange, white",
    D="black, purple, orange, white", P="black, purple, pink, salmon", Q="black, purple, pink, orange", G="black, purple, green, orange")
PORTRAIT_PALETTES = palettes(
    H="black, blue, gray 2, gray 1", D="black, purple, orange, white", G="black, purple, green, white", I="black, indigo, purple, white")
# T is for the text and R for the comb of the villain who talks in the ending. His picture keeps its tiles.
TELEVISION_PALETTES = palettes(
    T="black, dim, gray 1, white", F="black, orange, rose, white", W="black, violet, orange, rose", R="black, comb, blade, white",
    G="black, steel, silver, white", B="black, orange, silver, white", S="black, brown, orange, white")

TITLE_SETS, TITLE_LAYOUT, SKY_TILE = (0xAA, 0xE3, 0xE4, 0xE5), 0x1FCDA, 0x01
PORTRAIT_SETS, BAR_TILE = (PORTRAIT_BARS, 0xE9, 0xEC, 0xED), 0x02
PORTRAIT_PARTS = {(4, 6): 0x1FC40, (4, 2): 0x1FCB0}         # (row, column): where the layout is
TELEVISION_SETS, TELEVISION_LAYOUT = (0xE9, 0xC2, 0xE8, 0xE7), 0x1721E
# The first and last column of the beak on the television, from row 50
BEAK_TOP, BEAK_LEFT, BEAK_RIGHT = 50, "84 83 82 82 80 80 80 80 80 80 80 80 80 80", "86 87 88 89 89 89 89 88 88 87 86 87 87 85"
# Tiles that must not take the nearest palette
WANTED = {
    (0xE5, 0x31): "S", (0xE5, 0x27): "Q", (0xE5, 0x36): "P", **{(0xE5, tile): "L" for tile in range(0x1A, 0x25)}, (0xE3, 0x20): "L",
    (0xE3, 0x21): "L", (0xE3, 0x22): "O", (0xE8, 0x37): "B", (0xE8, 0x1F): "B"}
# The first and last column of Darkwing on the title, from row 74
FIGURE_TOP = 74
FIGURE_LEFT = """18 17 17 7 6 6 7 8 11 14 13 12 13 15 17 18 18 18 15 14 13 12 11 10 9 9 10 11 12 14 14 14 16 17 17 17 16 16 15 15 14 9 8 8 8 9"""
FIGURE_RIGHT = """57 57 57 57 57 57 57 57 57 57 57 57 57 57 57 57 57 57 50 53 53 57 56 56 56 52 50 49 48 47 46 46 46 45 45 44 43 41 38 36 34 32 32 32
    31 17"""


def title(rom):
    layout = np.full((18, 20), SKY_TILE, np.uint8)
    stored = stored_layout(rom, TITLE_LAYOUT)
    layout[:len(stored)] = stored
    screen = Screen(rom, layout, TITLE_SETS)
    shade = screen.pixels
    target = np.array(["black", "red", "salmon", "orange"], object)[shade]

    def paint(area, color, *shades):
        target[area & np.isin(shade, shades) if shades else area] = color

    figure = np.zeros(shade.shape, bool)
    for y, (left, right) in enumerate(zip(FIGURE_LEFT.split(), FIGURE_RIGHT.split()), FIGURE_TOP):
        figure[y, int(left):int(right) + 1] = True

    def dress(x0, y0, x1, y1, color, *shades):
        paint(figure & box(x0, y0, x1, y1), color, *shades)

    dress(0, 74, 57, 119, "white", LIGHT)
    dress(0, 74, 57, 119, "purple", BRIGHT, MIDDLE)
    # The hat
    dress(0, 74, 57, 83, "pink", LIGHT, BRIGHT)
    dress(26, 82, 57, 87, "pink", LIGHT)
    dress(30, 82, 57, 87, "pink", BRIGHT)
    # The beak and the cheek
    dress(20, 86, 31, 91, "orange", LIGHT, BRIGHT)
    dress(26, 86, 31, 87, "black", MIDDLE)
    dress(12, 84, 20, 91, "white", BRIGHT)
    # The scarf
    dress(17, 91, 27, 97, "green", BRIGHT)
    dress(19, 92, 27, 97, "green", LIGHT)
    dress(17, 94, 18, 97, "purple", BRIGHT)
    # The coat with its buttons, and what is below it
    dress(15, 98, 30, 108, "black", MIDDLE)
    dress(20, 99, 28, 106, "orange", LIGHT)
    dress(17, 109, 29, 113, "white", BRIGHT)
    dress(20, 110, 25, 113, "purple", BRIGHT)
    dress(0, 113, 33, 119, "orange", LIGHT, BRIGHT)
    dress(0, 112, 33, 119, "black", MIDDLE)
    dress(32, 95, 57, 111, "pink", LIGHT)
    paint(box(18, 118, 25, 118), "red", MIDDLE)
    # The logo
    logo = box(39, 42, 156, 78) & ~(box(104, 42, 158, 54) | box(150, 72, 158, 78)) & ~box(58, 42, 103, 53)
    logo &= ~flood((shade == LIGHT) & box(145, 60, 159, 143), [(70, 158)])
    paint(logo, "peach", LIGHT)
    paint(logo, "orange", BRIGHT)
    paint(logo, "black", MIDDLE)
    paint(logo & box(0, 67, 159, 74), "lilac", BRIGHT)
    paint(logo & box(0, 62, 159, 74), "purple", MIDDLE)
    target[box(144, 72, 151, 79) & (target == "lilac")] = "purple"
    target[box(96, 79, 143, 79) & (target == "orange")] = "black"
    target[box(40, 96, 55, 111) & (target == "red")] = "black"
    outside = flood((shade != DARK) & box(94, 79, 159, 143), [(82, 158), (79, 150), (79, 96), (90, 96)])
    paint(box(96, 79, 147, 95) & ~outside, "white", MIDDLE, BRIGHT, LIGHT)
    return screen, target


def portrait(rom):
    layout = np.full((18, 20), BAR_TILE, np.uint8)
    layout[4:14] = 0
    for (y, x), at in PORTRAIT_PARTS.items():
        part = stored_layout(rom, at)
        layout[y:y + len(part), x:x + len(part[0])] = part
    screen = Screen(rom, layout, PORTRAIT_SETS)
    shade = screen.pixels
    target = np.array(["black", "black", "white", "white"], object)[shade]
    face = box(0, 32, 159, 111)

    def paint(area, color, *shades):
        target[area & np.isin(shade, shades) if shades else area] = color

    hat = flood((shade != DARK) & box(0, 32, 159, 71), [(50, 78)]) | box(62, 32, 159, 55) | box(92, 42, 159, 66) & (shade == MIDDLE)
    hat |= box(0, 0, 61, 71) | box(0, 0, 91, 59)
    paint(hat, "gray 1", LIGHT, BRIGHT)
    paint(hat, "gray 2", MIDDLE)
    # The mask, the beak and the scarf
    paint(box(58, 62, 92, 79) & ~hat | box(66, 66, 84, 71), "purple", MIDDLE)
    paint(box(34, 77, 84, 103), "orange", BRIGHT)
    paint(box(61, 78, 72, 87), "orange", LIGHT)
    paint(box(46, 70, 60, 83), "white", BRIGHT)
    paint((box(61, 103, 90, 111) | box(82, 87, 90, 111) | box(77, 99, 90, 111)) & face, "green", LIGHT, BRIGHT)
    # The coat and the eyes
    coat = box(88, 105, 93, 111) | box(89, 98, 93, 104) | box(56, 104, 60, 111) | box(20, 104, 40, 111)
    paint(coat, "purple", LIGHT, BRIGHT)
    paint(box(0, 100, 58, 111) | box(92, 100, 159, 111), "indigo", MIDDLE)
    paint(box(84, 62, 112, 80), "white", LIGHT, BRIGHT)
    target[box(62, 64, 71, 71) & (target == "purple")] = "black"
    target[box(104, 64, 111, 71) & (target == "gray 2")] = "black"
    paint(~face, "blue")
    return screen, target


def television(rom):
    layout = np.zeros((18, 20), np.uint8)
    stored = stored_layout(rom, TELEVISION_LAYOUT)
    layout[:len(stored)] = stored
    screen = Screen(rom, layout, TELEVISION_SETS)
    shade = screen.pixels
    target = np.array(["black", "steel", "silver", "white"], object)[shade]

    def paint(area, color, *shades):
        target[area & np.isin(shade, shades) if shades else area] = color

    # The set, its feet and the wall behind it
    glass, front = box(48, 16, 111, 79), box(32, 0, 127, 95)
    paint(front & ~glass, "orange", MIDDLE)
    paint(front & ~glass, "rose", BRIGHT)
    paint(~front, "violet", MIDDLE)
    paint(~front, "rose", BRIGHT)
    paint(box(0, 97, 159, 97), "orange", BRIGHT)
    # The beak with its mouth, and the suit with its tie
    for y, (left, right) in enumerate(zip(BEAK_LEFT.split(), BEAK_RIGHT.split()), BEAK_TOP):
        paint(box(int(left), y, int(right), y), "orange", MIDDLE, BRIGHT)
    paint(box(80, 57, 88, 60), "black", MIDDLE)
    suit = box(48, 72, 111, 79) | box(64, 64, 71, 71)
    paint(suit, "brown", BRIGHT)
    paint(suit, "black", MIDDLE)
    paint(box(83, 72, 88, 79), "orange", MIDDLE)
    return screen, target


def recolored(rom):
    """[({(set, tile): letter}, {(set, tile): pixels}, palettes)] of the pictures"""
    result = []
    for picture, palettes in ((title, TITLE_PALETTES), (portrait, PORTRAIT_PALETTES), (television, TELEVISION_PALETTES)):
        screen, target = picture(rom)
        chosen, tiles = match_palettes(target, screen.keys(), palettes, COLORS, WANTED)
        result.append((chosen, tiles, palettes))
    return result
