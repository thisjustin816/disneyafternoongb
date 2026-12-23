"""TaleSpin's tile sets, rooms and full screens, as the ROM stores them."""
import numpy as np

from tools import decode_tiles, offset, word

SET_TILES = 128
ROOM_BYTES, ROWS, COLUMNS = 0x168, 18, 20
LEVELS = 0x13E7, 0x141C, 0x145F, 0x14A2, 0x14E5, 0x150C, 0x13CE         # where each level's header is


def unpack(rom, at, count):
    """The compression of tile sets and screens. A set bit in the first byte of eight stands for a byte, a clear one for the byte before
    the last one."""
    result, last, before = bytearray(), 0, 0
    while len(result) < count:
        bits, at = rom[at], at + 1
        for bit in range(7, -1, -1):
            if bits >> bit & 1:
                value, at = rom[at], at + 1
            else:
                value = before
            result.append(value)
            last, before = value, last
    return bytes(result[:count])


def tile_set(rom, bank, address):
    """The 128 tiles of a set. Its first word is its size in bytes."""
    at = offset(bank, address)
    stored = decode_tiles(unpack(rom, at + 2, word(rom, at) // 8 * 8))[:SET_TILES]
    tiles = np.zeros((SET_TILES, 8, 8), int)
    tiles[:len(stored)] = stored
    return tiles


def screen(rom, bank, address):
    """The tile numbers of a full screen: width, height, a byte, whether it is packed, a byte, the numbers."""
    at = offset(bank, address)
    width, height, packed = rom[at], rom[at + 1], rom[at + 3]
    numbers = unpack(rom, at + 5, width * height) if packed else rom[at + 5:at + 5 + width * height]
    return np.frombuffer(numbers, np.uint8).reshape(height, width)


def room_offset(rom, level, room):
    header = LEVELS[level]
    return offset(rom[header + 4], word(rom, header + 2)) + ROOM_BYTES * room


def room_layout(rom, at):
    """A room's tile numbers in the level's set. Bit 7 has another use."""
    return np.frombuffer(rom[at:at + ROWS * COLUMNS], np.uint8).reshape(ROWS, COLUMNS) & 0x7F
