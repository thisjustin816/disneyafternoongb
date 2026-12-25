"""DuckTales' tile sets, floors and the title's layout, as the ROM stores them.

A set has 64 tiles in eight rows of eight. Six sets share video memory: a tile's number there is its row times 16, plus its column, plus
8 for every second set, plus $80 for sets 2 and 3. Sets 0 to 3 are at $8000, 4 and 5 at $9000."""
import numpy as np

from tools import BANK, decode_tiles, offset, unpack_runs, word

SET_BYTES = 0x400
SCROOGE, SCROOGE_MORE = 0x30, 0x31              # in slots 0 and 1 of every level
LEVEL_HEADERS, BLOCKS = 0x4000, (3, 0x4030)
SPRITE_SETS_OF, FLOORS_OF = 8, 12               # places in a level's header of the addresses of these lists
FLOOR_SCREEN = 80                               # blocks of 2x2 tiles, in ten columns
BACKGROUND = 0x100                              # where slots 4 and 5 start in the array of tiles


def tile_set(rom, number):
    bank = number >> 4 & 3
    data = unpack_runs(rom, offset(bank, word(rom, offset(bank, BANK + 2 * (number & 15)))))
    return decode_tiles(data.ljust(SET_BYTES, b"\0")[:SET_BYTES])


def tile_number(slot, tile):
    """Where a set's tile is in video memory, counted in tiles from $8000."""
    return (0, 8, 0x80, 0x88, BACKGROUND, BACKGROUND + 8)[slot] + tile // 8 * 16 + tile % 8


def video_tiles(rom, sets):
    """The 384 tiles of video memory with these six sets. None: nothing there."""
    tiles = np.zeros((0x180, 8, 8), np.uint8)
    for slot, number in enumerate(sets):
        if number is not None:
            for tile, pixels in enumerate(tile_set(rom, number)):
                tiles[tile_number(slot, tile)] = pixels
    return tiles


def floors(rom, level):
    """[(sets, tile numbers)] of each floor of a level"""
    header = LEVEL_HEADERS + 16 * level
    sets_at, list_at = word(rom, header + SPRITE_SETS_OF), word(rom, header + FLOORS_OF)
    blocks = unpack_runs(rom, offset(*BLOCKS))
    result, at = [], list_at
    while at < word(rom, list_at) and BANK <= (floor := word(rom, at)) < 2 * BANK:
        number = len(result)
        numbers = unpack_runs(rom, floor)
        screens = len(numbers) // FLOOR_SCREEN
        layout = np.zeros((16, 20 * screens), int)
        for place, block in enumerate(numbers[:screens * FLOOR_SCREEN]):
            screen, cell = divmod(place, FLOOR_SCREEN)
            y, x = cell // 10 * 2, screen * 20 + cell % 10 * 2
            for part, tile in enumerate(blocks[block * 4:block * 4 + 4]):
                layout[y + part // 2, x + part % 2] = tile
        sets = [SCROOGE, SCROOGE_MORE, *rom[sets_at + 2 + 2 * number:sets_at + 4 + 2 * number], *rom[sets_at:sets_at + 2]]
        result.append((sets, layout))
        at += 2
    return result


def video_number(tile):
    """A background tile number as an index of video_tiles."""
    tile = np.asarray(tile, int)
    return np.where(tile < 0x80, tile + BACKGROUND, tile)


def queued_layout(rom, at, empty):
    """A screen that is stored as pieces: the address in the map, the count, the tiles. A zero ends it."""
    layout = np.full((18, 32), empty)
    while rom[at]:
        cell, count = (rom[at] << 8 | rom[at + 1]) - 0x9800, rom[at + 2]
        layout.reshape(-1)[cell:cell + count] = list(rom[at + 3:at + 3 + count])
        at += 3 + count
    return layout[:, :20]
