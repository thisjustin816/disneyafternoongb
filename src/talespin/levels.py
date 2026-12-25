"""TaleSpin's levels: a palette letter for every tile of every background set, the palettes, and what is redrawn.

A palette lists its colors for tile values 0 to 3, which the game shows from light to dark. Value 0 is the open sky or the dark of a
cave. Palette 3 of each level is wood, for the cargo chests that are drawn into the background.

The coast flies on into the wreck, the stadium into the city and back, and three levels into a last set of their own, with the screen
on. The tiles that stay the same between two such sets need the same colors at the same place in both lists, or what is still on the
screen changes color."""
import numpy as np

from talespin.art import COLUMNS, ROWS, SET_TILES, pack, packed_size, room_layout, room_offset, tile_set
from tools import BLACK, WHITE, cell, encode_tile, flood, letters, offset, picture

SKY = "53AEFF"
DARK = "081048"                                  # of the caves: the outlines of the planes are black
BANK = 7
COAST, WRECK, STADIUM, CITY, CAVE, ICE_CAVE, MOUNTAINS, IRON_VULTURE = 0x4000, 0x460A, 0x4BBC, 0x4F97, 0x5A53, 0x6575, 0x6C0E, 0x6F71
MACHINE, CROCODILE, TAIL = 0x53FE, 0x6019, 0x74F6   # the ends of the city, the cave and the Iron Vulture

PALETTES = {
    COAST: {
        "S": [SKY, WHITE, "4030E8", BLACK], "W": ["FFF0B8", "F8B048", "B06000", BLACK], "G": ["F8B048", "B07028", "603808", BLACK],
        "E": [SKY, "F8B048", "B06000", BLACK], "T": ["A8E858", "28A028", "4030E8", BLACK],
        "V": [WHITE, "70D0F8", "4030E8", BLACK], "X": ["D8E0F0", "98A8C8", "505C90", BLACK]},
    WRECK: {
        "S": [SKY, WHITE, "3868C0", BLACK], "W": ["FFF0B8", "F8B048", "B06000", BLACK], "G": ["F8B048", "B07028", "603808", BLACK],
        "E": [SKY, "F8B048", "B06000", BLACK], "H": [WHITE, "E07850", "A02818", BLACK], "C": [WHITE, "F8C890", "A02818", BLACK],
        "I": [SKY, "D8E0F0", "6070A0", BLACK], "R": [SKY, "E07850", "A02818", BLACK]},
    STADIUM: {
        "S": [SKY, WHITE, "2070D8", BLACK], "I": [SKY, "C0C8D8", "606C90", BLACK], "T": [SKY, "48B028", "187018", BLACK],
        "N": [SKY, "FFF0A0", "A08020", BLACK], "G": ["C8F060", "58B818", "206808", BLACK], "D": ["F8C880", "C07830", "704010", BLACK],
        "C": ["F8D8A8", "E07848", "583068", BLACK], "F": [SKY, "209828", "005010", BLACK]},
    CITY: {
        "S": [SKY, WHITE, "2070D8", BLACK], "I": [SKY, "C0C8D8", "606C90", BLACK], "T": [SKY, "48B028", "187018", BLACK],
        "R": [SKY, "F0A060", "B04018", BLACK], "B": [SKY, "F0E8FF", "8070C8", BLACK], "X": [SKY, "3868D8", "2848A8", BLACK],
        "L": [SKY, "C0C8F8", "8890D8", BLACK]},
    CAVE: {
        "S": [DARK, "5070F8", "2828B0", BLACK], "R": [DARK, "F0A078", "984020", BLACK], "Q": ["E8F8E0", "90B890", "486050", BLACK],
        "W": [DARK, "F8D088", "A06028", BLACK], "T": [DARK, "A0E048", "188028", BLACK], "L": [DARK, "90A0C0", "485888", BLACK],
        "G": ["FFE8A0", "E8A820", "985800", BLACK], "P": [DARK, "C0D8B8", "587868", BLACK]},
    ICE_CAVE: {
        "S": [DARK, "2848A8", "4070D0", BLACK], "I": [DARK, "58D8F8", "1870C0", "404860"],
        "M": [DARK, "F0F8FF", "6090D0", "203060"], "Z": [DARK, "F8B048", "B06000", BLACK],
        "N": [DARK, "F0F8FF", "6090D0", "203060"]},
    MOUNTAINS: {
        "S": [SKY, "D0ECFF", "60A0E0", BLACK], "M": [WHITE, "A0C8F0", "4868B8", "182048"], "E": [SKY, WHITE, "4868B8", "182048"],
        "Z": [SKY, "F8B048", "B06000", BLACK], "N": [SKY, "D0ECFF", "2898C8", "104060"]},
    IRON_VULTURE: {
        "S": [SKY, "D0ECFF", "60A0E0", BLACK], "H": [SKY, "C0C8D8", "687890", BLACK], "B": [SKY, "F8B030", "C07018", BLACK]},
    # A small letter is for the tiles of the same part that do not touch the sky, where value 0 is a highlight.
    MACHINE: {
        "S": [SKY, WHITE, "2070D8", BLACK], "I": [SKY, "C0C8D8", "606C90", BLACK], "i": [WHITE, "C0C8D8", "606C90", BLACK],
        "R": [SKY, "F08868", "C82818", BLACK], "r": ["FFE8D8", "F08868", "C82818", BLACK], "E": [SKY, WHITE, "8890B0", BLACK],
        "Y": [SKY, "F8D038", "C07818", BLACK], "y": ["FFF8C8", "F8D038", "C07818", BLACK]},
    CROCODILE: {
        "S": [DARK, "5070F8", "2828B0", BLACK], "C": [DARK, "98C840", "388028", BLACK], "b": ["F8F0D8", "D0B888", "806848", BLACK],
        "c": ["F0F8B0", "98C840", "388028", BLACK], "T": [DARK, "A0E048", "188028", BLACK], "B": [DARK, "D0B888", "806848", BLACK],
        "G": ["FFE8A0", "E8A820", "985800", BLACK]},
    TAIL: {
        "S": [SKY, "D0ECFF", "60A0E0", BLACK], "H": [SKY, "C0C8D8", "687890", BLACK], "B": [SKY, "F8B030", "C07018", BLACK],
        "h": [WHITE, "C0C8D8", "687890", BLACK], "K": [SKY, WHITE, "687890", BLACK]},
}
# The bonus stage and the ending use the ice cave's tiles as clouds.
BONUS_STAGE = PALETTES[ICE_CAVE] | {
    "S": [SKY, WHITE, "3868C0", BLACK], "I": [SKY, WHITE, "70B0F0", "2040A0"], "M": [SKY, WHITE, "70B0F0", "2040A0"],
    "N": [SKY, "A0C8F0", "4868B8", "182048"]}

LETTERS = {
    COAST: ("S", dict(
        W="01-0f 10 13-1e 20-22 2f 3f 4f 5f 60-6a 74-77 7c-7f", G="11 12", E="1f 28 70-73 78-7b", T="23-25 33-35 54 55",
        V="26 27 36 37 3c 43-45", X="46 47 56 57")),
    WRECK: ("R", dict(
        S="00 60-65 6e 6f", W="01-0f 10 74-77 7c-7f", G="11 12", C="1b-1e 2a-2e 3b-3d 42 4b-4d", I="66-6d", E="70-73 78-7b",
        H="15 20-22 25 26 30-32 35 36 40 41 46")),
    STADIUM: ("S", dict(
        G="01 02", D="03 04", I="05-16", C="17 18 1a-1f 21-23 43-49 4a-4f 53-55", F="19 20 3d 40-42 50-52 56", T="2c-36", N="57 58")),
    CITY: ("S", dict(I="05-16", B="17-23 43 5b-5d 61 62", T="2c-36", X="52-59", L="4c-51 5e-60 63-69", R="6a-73")),
    CAVE: ("T", dict(S="00 60-6b", R="01-17", Q="1d-24", G="25-2a", L="5d-5f", W="18-1c 46 4b 4d", P="31 32 36-39")),
    ICE_CAVE: ("I", dict(S="00 6a-6d 70-73", M="01 3a-3f 40-44 46-50", N="74-7b")),
    MOUNTAINS: ("S", dict(M="01-25 4a", N="26-28 2b-36")),
    IRON_VULTURE: ("H", dict(S="00", B="34-3b 44-4a 54 55 64-66 4f 0c 0e 5f 6f 7c 74")),
    MACHINE: ("R", dict(
        S="00 7b-7f", I="01-0a 11-16 22 24-26 34-36 44 45 7a 1f 2f 3f 5f 6f 5e 6e 5c 5d 64-6d 2b 2c 77-79",
        E="20 21 23 27 30 31 33 37", Y="32 40-43 50-53 57 60-63 70-73")),
    CROCODILE: ("C", dict(S="00", B="2d-30 3b 3c 42-44 46-4a 51-53", G="25-2a", T="4d-50 54-7f")),
    TAIL: ("H", dict(S="00", B="05-0c 11 14-1c 24-26 29 2a 2e 36 46 74", K="38-3a 48-4a")),
}

# Value 0 is open sky and snow in the mountains, and open sky and the light parts of the Iron Vulture's beak at the end. What the sky
# does not reach takes value 1. For each: its level, and (room, corners from which the sky spreads).
TOP_LEFT, TOP_RIGHT, BOTTOM_LEFT, BOTTOM_RIGHT = (0, 0), (0, 159), (143, 0), (143, 159)
MOUNTAIN_ROOMS = 4, [(1, [TOP_LEFT, TOP_RIGHT]), (2, [TOP_LEFT]), (4, [TOP_LEFT]), (6, [TOP_LEFT]), (8, [TOP_LEFT, TOP_RIGHT])]
VULTURE_ROOMS = 5, [(0, [TOP_LEFT, BOTTOM_LEFT]), (1, [TOP_LEFT, TOP_RIGHT, BOTTOM_LEFT, BOTTOM_RIGHT])]
SNOW, BEAK = 0x4A, 0x74                         # free tiles
SNOW_TILES = range(0x01, 0x26)
# The wreck's funnels and bow touch the sky and have highlights. The rooms that show them:
WRECK_ROOMS = 0, [(10, [TOP_LEFT, TOP_RIGHT]), (11, [TOP_LEFT, TOP_RIGHT])]
# The last sets: the set that was there before, its level, the room that shows all of the new one, and where its sky spreads from.
BELOW_RAILS = [(40, 0), (40, 159)]
LAST_SETS = {
    MACHINE: (CITY, 1, 19, [TOP_LEFT, TOP_RIGHT, *BELOW_RAILS]), CROCODILE: (CAVE, 2, 18, [TOP_LEFT, TOP_RIGHT]),
    TAIL: (IRON_VULTURE, 5, 2, [TOP_LEFT, TOP_RIGHT, BOTTOM_LEFT, BOTTOM_RIGHT])}
INSIDE = {"R": "r", "E": "i", "I": "i", "Y": "y", "C": "c", "B": "b", "H": "h"}


def separated(rom):
    """Returns {(set, tile): pixels}, the mountain tiles that touch the sky, and {place in the ROM: tile} for the rooms' empty cells
    that are not sky."""
    tiles, edges, cells = {}, set(), {}
    level, rooms = MOUNTAIN_ROOMS
    original = tile_set(rom, BANK, MOUNTAINS)
    for room, corners in rooms:
        at = room_offset(rom, level, room)
        layout = room_layout(rom, at)
        sky = flood(picture(original, layout) <= 1, corners)
        for (y, x), tile in np.ndenumerate(layout):
            open_part = sky[cell(y, x)]
            if tile == 0 and not open_part.any():
                cells[at + COLUMNS * y + x] = SNOW
            elif tile in SNOW_TILES and open_part.any():
                edges.add(int(tile))
                tiles.setdefault((MOUNTAINS, int(tile)), np.where((original[tile] == 0) & ~open_part, 1, original[tile]))
    tiles[MOUNTAINS, SNOW] = np.zeros((8, 8), int)
    level, rooms = VULTURE_ROOMS
    original = tile_set(rom, BANK, IRON_VULTURE)
    for room, corners in rooms:
        at = room_offset(rom, level, room)
        layout = room_layout(rom, at)
        sky = flood(picture(original, layout) == 0, corners)
        for (y, x), tile in np.ndenumerate(layout):
            closed = (original[tile] == 0) & ~sky[cell(y, x)]
            if tile == 0:
                if not sky[cell(y, x)].any():
                    cells[at + COLUMNS * y + x] = BEAK
            elif closed.any():
                tiles.setdefault((IRON_VULTURE, int(tile)), np.where(closed, 1, original[tile]))
    tiles[IRON_VULTURE, BEAK] = np.ones((8, 8), int)
    return tiles, edges, cells


def wreck(rom):
    """The wreck's tiles, where value 0 is the sky alone in each tile that touches it."""
    tiles = tile_set(rom, BANK, WRECK)
    result = tiles.copy()
    level, rooms = WRECK_ROOMS
    for room, corners in rooms:
        layout = room_layout(rom, room_offset(rom, level, room))
        sky = flood(picture(tiles, layout) == 0, corners)
        for (y, x), tile in np.ndenumerate(layout):
            open_part = sky[cell(y, x)]
            if open_part.any():
                result[tile] = np.where((tiles[tile] == 0) & ~open_part, 1, tiles[tile])
    return result


def last_set(rom, number):
    """The tiles of a last set, where value 0 is the sky alone in each tile that touches it, and the set's palette letters."""
    before, level, room, corners = LAST_SETS[number]
    tiles = tile_set(rom, BANK, number)
    shared = {tile for tile in range(SET_TILES) if (tiles[tile] == tile_set(rom, BANK, before)[tile]).all()}
    default, listed = LETTERS[number]
    row = letters(SET_TILES, default, **listed)
    layout = room_layout(rom, room_offset(rom, level, room))
    sky = flood(picture(tiles, layout) == 0, corners)
    result = tiles.copy()
    for (y, x), tile in np.ndenumerate(layout):
        open_part = sky[cell(y, x)]
        if tile in shared:
            continue
        if open_part.any():
            result[tile] = np.where((tiles[tile] == 0) & ~open_part, 1, tiles[tile])
        elif INSIDE.get(row[tile]) in PALETTES[number]:
            row[tile] = INSIDE[row[tile]]
    for (changed, tile), pixels in separated(rom)[0].items():
        if changed == before and tile in shared:
            result[tile] = pixels
    return result, row


def palette_numbers(rom, edges):
    """{set: the palette number of each tile}"""
    result = {}
    for number, (default, tiles) in LETTERS.items():
        names = list(PALETTES[number])
        row = last_set(rom, number)[1] if number in LAST_SETS else letters(SET_TILES, default, **tiles)
        for tile in edges if number == MOUNTAINS else ():
            row[tile] = "E"
        result[number] = [names.index(letter) for letter in row]
    return result


def write_rooms(rom, original):
    """Give the rooms' cells their tiles, and the wreck and the last sets their pixels, in a copy of the game's ROM.

    These sets come in a few tiles a frame, so color.asm has no moment at which to redraw them."""
    for at, tile in separated(original)[2].items():
        rom[at] |= tile
    for number, tiles in ((WRECK, wreck(original)), *((number, last_set(original, number)[0]) for number in LAST_SETS)):
        at = offset(BANK, number)
        size, room = packed_size(original, at)
        packed = pack(b"".join(encode_tile(tile) for tile in tiles)[:size])
        assert len(packed) <= room, f"set {number:x} takes {len(packed)} bytes, and has {room}"
        rom[at + 2:at + 2 + len(packed)] = packed
