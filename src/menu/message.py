"""What a Game Boy without color shows, in the letters of DuckTales' title screen."""
from ducktales.art import tile_set
from tools import db

LETTERS = 0x3D                                  # the tile set
ROWS, COLUMNS = 18, 20
LINES = {6: "THIS GAME IS FOR", 8: "GAME BOY COLOR", 10: "ONLY"}


def letter_tile(letter):
    """The digits and letters are in columns of two, the even ones above the odd ones."""
    number = int(letter, 36)
    return number // 16 * 16 + number % 16 // 2 + number % 2 * 8


def tables(rom):
    """The tiles, one bit a pixel, and the layout as assembler source"""
    letters, font = sorted(set("".join(LINES.values())) - {" "}), tile_set(rom, LETTERS)
    tiles = bytes(8)
    for letter in letters:
        tiles += bytes(int("".join("1" if pixel else "0" for pixel in row), 2) for row in font[letter_tile(letter)])
    layout = bytearray(ROWS * COLUMNS)
    for row, text in LINES.items():
        for column, letter in enumerate(text, (COLUMNS - len(text)) // 2):
            layout[row * COLUMNS + column] = 0 if letter == " " else letters.index(letter) + 1
    return "MSG:\n" + db(tiles, 20) + "MSG_MAP:\n" + db(layout, 20)
