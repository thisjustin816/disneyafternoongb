"""Tile sets and screens as the shared engine stores them."""
import numpy as np

from tools import BANK, decode_tiles, offset, picture, unpack_runs, word

SET_TILES = 64


def tile_set(rom, number):
    """The tiles of a set, up to 64. Its number holds the bank and its place in the bank's table."""
    bank = ((number >> 4 | number << 4 & 0xFF) >> 1) & 7
    return decode_tiles(unpack_runs(rom, offset(bank, word(rom, bank * BANK + 2 * (number & 31)))))


def stored_layout(rom, at):
    """Tile numbers of a screen or a part of one: its width, its height, then its rows."""
    width, height = rom[at], rom[at + 1]
    return np.frombuffer(rom[at + 2:at + 2 + width * height], np.uint8).reshape(height, width).copy()


class Screen:
    """A layout of background tiles with the sets that were loaded for it. sets: for tiles $80-$bf, $c0-$ff, $00-$3f and $40-$7f."""

    def __init__(self, rom, layout, sets):
        self.layout, self.sets = layout, sets
        tiles = np.zeros((256, 8, 8), np.uint8)
        for first, number in zip((0x80, 0xC0, 0x00, 0x40), sets):
            loaded = tile_set(rom, number)[:SET_TILES]
            tiles[first:first + len(loaded)] = loaded
        self.pixels = picture(tiles, layout).astype(int)

    def key(self, y, x):
        """The set and the number in it of the tile at a place."""
        tile = int(self.layout[y, x])
        return self.sets[(tile >> 6) ^ 2], tile % SET_TILES

    def keys(self):
        rows, columns = self.layout.shape
        return [[self.key(y, x) for x in range(columns)] for y in range(rows)]
