"""The title screen and the four menu pictures, from PNG files with any color for each pixel.

A menu picture gets the eight palettes of four colors that change it least. The title screen changes its palettes on every line: see
hicolor.py."""
import itertools
from pathlib import Path

import numpy as np
from PIL import Image

from engine.tables import palette_bytes
from menu import hicolor
from tools import BANK, cell, distance, encode_tile, words

HERE = Path(__file__).resolve().parent
COLORS = {
    "white": "FFFFFF", "K": "000000", "teal": "21A5A5", "cyan": "5AEFDE", "lime": "94E721", "purple": "8400AD", "pink": "F7529C",
    "yellow": "FFEF00", "mag": "EF39C6", "blue": "2152E7", "bg": "005AF7", "red": "CE3100", "orange": "F78C00", "gold": "FFD600",
    "sky": "52ADFF", "fsh": "0052DE", "sun": "F79C00", "violet": "7B00F7", "lilac": "BD73F7", "peach": "F7CE94"}
APART = {"yellow", "lime"}                      # two letters of the logo: one must not take the other's color
PALETTES, PALETTE_COLORS = 8, 4
ROWS, COLUMNS = 18, 20
# Places in a picture's bank. The attributes come twice, for tiles in video bank 0 and in bank 1.
LAYOUT, PALETTE_DATA = 0x1000, 0x1700
SEARCHES = 6
# The title screen's bank, which menu.asm reads. The second map leaves out the prompt, for the time that it is off.
TITLE = {"TITLE_TILES": 0x0000, "TITLE_MAP": 0x2000, "TITLE_ATTRIBUTES": 0x2240, "TITLE_BLANK": 0x2480, "TITLE_COLORS": 0x26C0}
PROMPT_ROW = 16


# The questions for a game with a save, in the place of the menu's four lines: the lines, and the marked one. menu.asm numbers them in
# this order.
START = "CONTINUE", "NEW GAME", "ERASE SAVE"
SURE = "ERASE SAVE?", "NO", "YES"
QUESTIONS = (START, 0), (START, 1), (START, 2), (SURE, 1), (SURE, 2)
QUESTION_BOX = slice(88, 128), slice(20, 140)
MENU_ROWS = {"DUCKTALES": 12, "TALESPIN": 14, "DARKWING": 15}
MENU_COLUMN, ANSWER_ROW, ANSWER_COLUMN, ARROW_ROW, ARROW_COLUMN = 4, 12, 5, 11, 3       # in tiles; the arrow is in front of the chosen line
CHOSEN, NOT_CHOSEN = "gold", "white"
DRAWN = {
    "B": "........ ######.. ##...##. ##...##. ######.. ##...##. ##...##. ######..",
    "F": "........ #######. ##...... ##...... ######.. ##...... ##...... ##......",
    "H": "........ ##...##. ##...##. ##...##. #######. ##...##. ##...##. ##...##.",
    "O": "........ .#####.. ##...##. ##...##. ##...##. ##...##. ##...##. .#####..",
    "M": "........ ##...##. ###.###. #######. ##.#.##. ##...##. ##...##. ##...##.",
    "V": "........ ##...##. ##...##. ##...##. ##...##. .##.##.. ..###... ...#....",
    "Y": "........ ##..##.. ##..##.. ##..##.. .####... ..##.... ..##.... ..##....",
    "?": "........ .####... ##..##.. ....##.. ...##... ..##.... ........ ..##...."}


def difference(first, second):
    return distance(COLORS[first], COLORS[second]) + (100000 if {first, second} == APART else 0)


def read_picture(name):
    names = {color: key for key, color in COLORS.items()}
    pixels = np.asarray(Image.open(HERE / f"{name}.png").convert("RGB"))
    return np.array([[names["%02X%02X%02X" % tuple(pixel)] for pixel in row] for row in pixels], object)


def letters(picture):
    """The shapes of letters, from the menu in a picture where it has them: {letter: rows of true and false}"""
    ink = np.isin(picture, [CHOSEN, NOT_CHOSEN])
    shapes = {letter: np.array([[pixel == "#" for pixel in row] for row in text.split()]) for letter, text in DRAWN.items()}
    for name, row in MENU_ROWS.items():
        for column, letter in enumerate(name, MENU_COLUMN):
            shapes.setdefault(letter, ink[cell(row, column)])
    return shapes


def question(picture, place, lines, marked):
    """The menu's picture with these lines instead. place: the game's line in the menu, from 1."""
    ink, shapes = np.isin(picture, [CHOSEN, NOT_CHOSEN]), letters(picture)
    arrow, result = ink[cell(ARROW_ROW + place, ARROW_COLUMN)], picture.copy()
    result[QUESTION_BOX] = "K"
    for number, text in enumerate(lines):
        row, color = ANSWER_ROW + number, CHOSEN if number == marked else NOT_CHOSEN
        for column, letter in enumerate(text, ANSWER_COLUMN):
            if letter != " ":
                result[cell(row, column)][shapes[letter]] = color
        if number == marked:
            result[cell(row, ANSWER_COLUMN - 1)][arrow] = color
    return result


def costs(picture):
    """What each possible palette costs in each tile. Returns the palettes, and an array of tiles by palettes."""
    names = sorted(set(picture.ravel()))
    away = np.array([[difference(first, second) for second in names] for first in names], float)
    counts = np.zeros((ROWS * COLUMNS, len(names)))
    for tile in range(ROWS * COLUMNS):
        for color in picture[cell(*divmod(tile, COLUMNS))].ravel():
            counts[tile, names.index(color)] += 1
    choices = list(itertools.combinations(range(len(names)), PALETTE_COLORS))
    return [[names[color] for color in choice] for choice in choices], counts, [away[:, list(choice)].min(1) for choice in choices]


def improve(chosen, order, cost):
    """Change one palette at a time as long as that helps. cost[i]: the costs for palette i. Returns the cost."""
    lowest = np.min([cost[i][:, palette] for i, palette in enumerate(chosen)], 0).sum()
    while True:
        better = False
        for i in order():
            others = np.min([cost[j][:, chosen[j]] for j in range(len(cost)) if j != i], 0)
            totals = np.minimum(cost[i], others[:, None]).sum(0)
            best = int(totals.argmin())
            if totals[best] < lowest - 1e-6:
                chosen[i], lowest, better = best, totals[best], True
        if not better:
            return lowest


def find_palettes(picture):
    palettes, counts, away = costs(picture)
    counts, times = np.unique(counts, axis=0, return_counts=True)
    cost = np.stack([counts @ one * times for one in away], 1)
    random, best = np.random.RandomState(0), None
    for search in range(SEARCHES):
        chosen = [int(cost.sum(0).argmin())]
        while len(chosen) < PALETTES:
            totals = np.minimum(cost, cost[:, chosen].min(1, keepdims=True)).sum(0) + random.rand(len(palettes)) * (1 if search else 0)
            chosen.append(int(totals.argmin()))
        result = improve(chosen, lambda: range(PALETTES), [cost] * PALETTES)
        if best is None or result < best[0]:
            best = result, chosen
    return [palettes[choice] for choice in best[1]]


def fit(picture, palettes):
    """The palette number of each tile, and the pixels as places in the palettes"""
    numbers, values = np.zeros((ROWS, COLUMNS), int), np.zeros(picture.shape, int)
    for row, column in np.ndindex(ROWS, COLUMNS):
        pixels, options = picture[cell(row, column)], []
        for number, palette in enumerate(palettes):
            nearest = {color: min(range(PALETTE_COLORS), key=lambda i: difference(palette[i], color)) for color in set(pixels.ravel())}
            cost = sum(int((pixels == color).sum()) * difference(palette[i], color) for color, i in nearest.items())
            options.append((cost, number, nearest))
        _, numbers[row, column], nearest = min(options, key=lambda option: option[:2])
        values[cell(row, column)] = np.vectorize(nearest.get)(pixels)
    return numbers, values


def bank(picture):
    """A menu picture as a ROM bank: tiles, layout, attributes, palettes."""
    palettes = find_palettes(picture)
    numbers, values = fit(picture, palettes)
    tiles, layout, attributes = {}, np.zeros((ROWS, 32), np.uint8), np.zeros((ROWS, 32), np.uint8)
    attributes[:, :COLUMNS] = numbers
    for row, column in np.ndindex(ROWS, COLUMNS):
        layout[row, column] = tiles.setdefault(encode_tile(values[cell(row, column)]), len(tiles))
    data = b"".join(tiles).ljust(LAYOUT, b"\0") + layout.tobytes() + attributes.tobytes() + (attributes | 8).tobytes()
    shown = [[COLORS[color] for color in palette] for palette in palettes]
    return (data.ljust(PALETTE_DATA, b"\0") + palette_bytes(shown)).ljust(BANK, b"\xff")


def title_bank():
    """The title screen as a ROM bank, laid out as in TITLE."""
    pixels = np.asarray(Image.open(HERE / "title.png").convert("RGB")).astype(int)
    rows = [[tuple(int(part) for part in color) for color in row] for row in (pixels * 31 + 127) // 255]
    blank = [row[:] for row in rows]
    for line in range(8 * PROMPT_ROW, 8 * PROMPT_ROW + 8):
        blank[line] = [rows[line][0]] * len(rows[line])         # the prompt stands on one color
    shown, numbers, colors = hicolor.build(rows)

    def tile(source, row, column):
        palette = numbers[row][column]
        return encode_tile([[min(range(PALETTE_COLORS), key=lambda i: hicolor.distance(shown[line, palette][i], color))
                             for color in source[line][8 * column:8 * column + 8]] for line in range(8 * row, 8 * row + 8)])

    # The prompt's row comes first, so that both its versions are in video bank 0 and can share their attributes.
    order = [PROMPT_ROW] + [row for row in range(ROWS) if row != PROMPT_ROW]
    tiles, maps, attributes = {}, np.zeros((2, ROWS, 32), np.uint8), np.zeros((ROWS, 32), np.uint8)
    for row, column in itertools.product(order, range(COLUMNS)):
        for version, source in enumerate((rows, blank)):
            number = tiles.setdefault(tile(source, row, column), len(tiles))
            maps[version, row, column] = number % 256
        attributes[row, column] = numbers[row][column] | number // 256 << 3
    parts = {"TITLE_TILES": b"".join(tiles), "TITLE_MAP": maps[0].tobytes(), "TITLE_ATTRIBUTES": attributes.tobytes(),
             "TITLE_BLANK": maps[1].tobytes(), "TITLE_COLORS": words(red | green << 5 | blue << 10 for four in colors for red, green, blue in four)}
    result = bytearray(b"\xff" * BANK)
    for name, data in parts.items():
        result[TITLE[name]:TITLE[name] + len(data)] = data
    return bytes(result)
