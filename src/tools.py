"""What the builders share: tiles, colors, picture regions and assembler data."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))         # the submodule gb-patch-tools

BANK = 0x4000
WHITE, BLACK = "FFFFFF", "000000"


def offset(bank, address):
    """Where a CPU address is in the ROM."""
    return address if address < BANK else bank * BANK + address % BANK


def word(data, at):
    return data[at] | data[at + 1] << 8


def ranges(text):
    """The numbers in a list of hexadecimal numbers and ranges, such as "02 04-0c 6e"."""
    for part in text.split():
        first, _, last = part.partition("-")
        yield from range(int(first, 16), int(last or first, 16) + 1)


def spans(text):
    """The (start, end) pairs of "0000-0150 14af-158c". The end is not in the span."""
    return [tuple(int(part, 16) for part in span.split("-")) for span in text.split()]


def letters(size, default, **tiles):
    """A palette letter for each tile of a set: default, except for the tiles listed under another letter."""
    result = [default] * size
    for letter, text in tiles.items():
        for tile in ranges(text):
            result[tile] = letter
    return result


def grid(text):
    """The letters of a set as they are written, one row of tiles a line."""
    return text.split()


def points(text):
    """Pixels as (y, x): "3:5-6 4-5:7" is columns 5 and 6 of row 3, and column 7 of rows 4 and 5."""
    result = []
    for part in text.split():
        rows, columns = (numbers.split("-") for numbers in part.split(":"))
        result += [(y, x) for y in range(int(rows[0]), int(rows[-1]) + 1) for x in range(int(columns[0]), int(columns[-1]) + 1)]
    return result


def lines(text):
    """Assembler text as the lines that sm83.py takes."""
    return [line.strip() for line in text.strip().split("\n")]


def rgb(color):
    return tuple(int(color[at:at + 2], 16) for at in (0, 2, 4))


def color_word(color):
    red, green, blue = (value >> 3 for value in rgb(color))
    return red | green << 5 | blue << 10


def tinted(palettes, dark):
    """A list of palettes with a dark color in place of black. Outlines and dark parts of the figures, such as Scrooge's hat, are black and would
    disappear in front of a black background."""
    return [[dark if color == BLACK else color for color in palette] for palette in palettes]


def tinted_by_name(palettes, dark):
    return dict(zip(palettes, tinted(palettes.values(), dark)))


def words(values):
    return b"".join(value.to_bytes(2, "little") for value in values)


def distance(first, second):
    """How different two colors look."""
    return sum(weight * (one - two) ** 2 for weight, one, two in zip((3, 4, 2), rgb(first), rgb(second)))


def decode_tiles(data):
    """Tiles as an array of 8x8 pixels from 0 to 3."""
    planes = np.unpackbits(np.frombuffer(data[:len(data) // 16 * 16], np.uint8).reshape(-1, 8, 2)[..., None], axis=3)
    return planes[:, :, 0] + 2 * planes[:, :, 1]


def encode_tile(pixels):
    planes = np.stack([np.asarray(pixels) & 1, np.asarray(pixels) >> 1 & 1], 1).astype(np.uint8)
    return np.packbits(planes, axis=2).tobytes()


def picture(tiles, layout):
    """The pixels of a layout of tile numbers."""
    rows, columns = layout.shape
    return tiles[layout].transpose(0, 2, 1, 3).reshape(rows * 8, columns * 8)


def unpack_runs(data, at):
    """The compression of three of the games: the first byte marks a run, which is a count and the byte to repeat. A count of 0 ends it."""
    mark, at, result = data[at], at + 1, bytearray()
    while True:
        if data[at] != mark:
            result.append(data[at])
            at += 1
        elif count := data[at + 1]:
            result += bytes([data[at + 2]]) * count
            at += 3
        else:
            return bytes(result)


def cell(y, x):
    """The pixels of a tile of a picture."""
    return slice(y * 8, y * 8 + 8), slice(x * 8, x * 8 + 8)


BESIDE = (1, 0), (-1, 0), (0, 1), (0, -1)
AROUND = *BESIDE, (1, 1), (1, -1), (-1, 1), (-1, -1)


def flood(mask, seeds, steps=BESIDE):
    """The parts of the mask that hold one of the seeds, given as (y, x)."""
    found = np.zeros(mask.shape, bool)
    waiting = list(seeds)
    while waiting:
        y, x = waiting.pop()
        if 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1] and mask[y, x] and not found[y, x]:
            found[y, x] = True
            waiting += [(y + down, x + right) for down, right in steps]
    return found


def label(mask, steps=BESIDE):
    """Number the mask's separate parts from 1, in reading order. Returns the numbers and how many there are."""
    numbers = np.zeros(mask.shape, int)
    count = 0
    for y, x in zip(*np.nonzero(mask)):
        if not numbers[y, x]:
            count += 1
            numbers[flood(mask, [(y, x)], steps)] = count
    return numbers, count


def box(x0, y0, x1, y1, shape=(144, 160)):
    """A mask of a rectangle, with both corners in it."""
    mask = np.zeros(shape, bool)
    mask[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = True
    return mask


def db(data, width=32):
    """Bytes as assembler source."""
    return "".join("  db " + ",".join(f"${value:02x}" for value in data[at:at + width]) + "\n" for at in range(0, len(data), width))
