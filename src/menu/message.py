"""What a Game Boy without color shows."""
from string import ascii_uppercase

from ducktales.art import tile_set
from tools import db

LETTERS = 0x3D                                  # the tile set of DuckTales' title screen
ROWS, COLUMNS = 18, 20
LINES = {6: "THIS GAME IS FOR", 8: "GAME BOY COLOR", 10: "ONLY"}


def ducktales_letters(rom):
    """The shapes of the letters on DuckTales' title screen. They are in columns of two, the even ones above the odd ones."""
    font = tile_set(rom, LETTERS)
    return {letter: font[number // 16 * 16 + number % 16 // 2 + number % 2 * 8] for number, letter in enumerate(ascii_uppercase, 10)}


def tables(shapes):
    """The tiles, one bit a pixel, and the layout as assembler source. shapes: {letter: 8 rows of 8 pixels, true where it is black}"""
    letters = sorted(set("".join(LINES.values())) - {" "})
    tiles = bytes(8)
    for letter in letters:
        tiles += bytes(int("".join("1" if pixel else "0" for pixel in row), 2) for row in shapes[letter])
    layout = bytearray(ROWS * COLUMNS)
    for row, text in LINES.items():
        for column, letter in enumerate(text, (COLUMNS - len(text)) // 2):
            layout[row * COLUMNS + column] = 0 if letter == " " else letters.index(letter) + 1
    return "MSG:\n" + db(tiles, 20) + "MSG_MAP:\n" + db(layout, 20)
