"""Darkwing Duck's map: the portraits of Launchpad and Darkwing in the colors of the NES version.

Each is 24 by 24 pixels, nine sprites, and Launchpad has two more sets of four that move his beak. Sprites have three colors, and the
portraits need more. The background behind them has the rest: 18 tiles of their own in video bank 1. The map already uses all 40
sprites, so a second layer of sprites would not fit."""
import numpy as np

from engine.graphics import tile_set
from tools import BLACK, WHITE

SPRITE_SET = 0xA3
COLORS = {
    "black": BLACK, "white": WHITE, "red": "D21269", "orange": "FA9E00", "brown": "9D5400", "blue": "53AEFF", "purple": "8A14FF", "gray": "A8A8A8"}
# The tiles by row. All pictures of a portrait share its background, and what they show there cannot move.
LAUNCHPAD = (
    ((0x27, 0x29, 0x2B), (0x2C, 0x2E, 0x30), (0x2D, 0x2F, 0x31)), ((0x27, 0x29, 0x2B), (0x2C, 0x32, 0x34), (0x2D, 0x33, 0x35)),
    ((0x27, 0x29, 0x2B), (0x2C, 0x36, 0x38), (0x2D, 0x37, 0x39)))
DARKWING = (((0x20, 0x22, 0x24), (0x21, 0x23, 0x25), (0x26, 0x28, 0x2A)),)
# Sprite palettes: colors 1 to 3. Background palettes: a tile value of 0 is the last color, 3 the first.
ON_MAP = {"R": ("brown", "orange", "white"), "N": ("purple", "orange", "white")}
BEHIND = ("black", "red", "blue", "white"), ("black", "gray", "blue", "white")
VALUE_OF_COLOR = 3, 1, 2, 0

MODE = 2                                        # the map, in the game's own numbers of its screens
FIRST_PALETTE = 6
TILES = 0x69                                    # $69-$71 for Launchpad, $72-$7a for Darkwing
ATTRIBUTE = 0x08 | FIRST_PALETTE
# Where the map's layout has its rows of three tiles behind the portraits, and the tile that is there
LAYOUT, ROW_BYTES, PLACES, PLAIN_TILE = 0x17CB1, 20, (0, 17), 0x68

DARK, LINE, MIDDLE, LIGHT = range(4)            # tile values
ROW, COLUMN = np.mgrid[:24, :24]


def paint_launchpad(shade):
    color = np.array(["red", "black", "orange", "white"], object)[shade]
    face = (ROW >= 10) & (COLUMN >= 8) & (COLUMN < 20) | (ROW >= 15) & (COLUMN >= 6) & (COLUMN < 20)
    color[(shade == DARK) & face] = "brown"
    color[8, 13], color[8, 15], color[11, 20] = "black", "brown", "orange"
    for place in ((6, 11), (7, 10), (15, 3), (15, 4)):
        color[place] = "white"
    for place in ((7, 12), (7, 13), (8, 11), (8, 12), (9, 12)):
        color[place] = "blue"
    return color


def paint_darkwing(shade):
    color = np.array(["purple", "black", "orange", "white"], object)[shade]
    hat, cheek = ROW < 8, (ROW <= 11) & (COLUMN >= 17)
    color[(shade == MIDDLE) & (hat | cheek)] = "gray"
    color[(shade == LIGHT) & (ROW >= 10) & (ROW <= 12) & (COLUMN < 17)] = "orange"
    color[(shade == MIDDLE) & (ROW >= 13) & (ROW <= 15) & (COLUMN < 15)] = "blue"
    color[9, 7], color[10, 9], color[13, 18] = "white", "orange", "blue"
    return color


def tiles_of(pixels):
    return pixels.reshape(3, 8, 3, 8).swapaxes(1, 2)


def letters():
    """{sprite tile: letter of its palette}"""
    return {tile: letter for letter, poses in (("R", LAUNCHPAD), ("N", DARKWING)) for pose in poses for row in pose for tile in row}


def redrawn(rom):
    """({sprite tile: pixels}, [pixels of each background tile])"""
    tiles, sprites, behind = tile_set(rom, SPRITE_SET), {}, []
    for number, (letter, poses, paint) in enumerate((("R", LAUNCHPAD, paint_launchpad), ("N", DARKWING, paint_darkwing))):
        background = np.full((24, 24), None, object)
        for pose in poses:
            target = paint(np.block([[tiles[tile] for tile in row] for row in pose]))
            in_front = np.isin(target, ON_MAP[letter])
            if ((background != None) & (background != target) & ~in_front).any():  # noqa: E711
                raise ValueError("the pictures of a portrait need different backgrounds")
            background = np.where(in_front, background, target)
            values = np.vectorize((*ON_MAP[letter], None).index)(np.where(in_front, target, None))
            for row, parts in zip(pose, tiles_of((values + 1) % 4)):
                sprites.update(zip(row, parts))
        background[background == None] = "black"  # noqa: E711
        values = np.array(VALUE_OF_COLOR)[np.vectorize(BEHIND[number].index)(background)]
        behind += list(tiles_of(values).reshape(9, 8, 8))
    return sprites, behind


def write_layout(banks):
    """Give each place behind the portraits its own tile. banks: the game's ROM"""
    for number, left in enumerate(PLACES):
        for row in range(3):
            at = LAYOUT + row * ROW_BYTES + left
            if banks[at:at + 3] != bytes([PLAIN_TILE] * 3):
                raise ValueError(f"${at:05x} is not behind a portrait")
            first = TILES + 9 * number + 3 * row
            banks[at:at + 3] = bytes(range(first, first + 3))
