"""TaleSpin's levels: a palette letter for every tile of every background set, the palettes, and what is redrawn.

A palette lists its colors for tile values 0 to 3, which the game shows from light to dark. Value 0 is the open sky or the dark of a
cave. Palette 3 of each level is wood, for the cargo chests that are drawn into the background."""
import numpy as np

from talespin.art import COLUMNS, ROWS, SET_TILES, room_layout, room_offset, tile_set
from tools import BLACK, WHITE, cell, flood, letters, picture

SKY = "53AEFF"
BANK = 7
COAST, WRECK, STADIUM, CITY, CAVE, ICE_CAVE, MOUNTAINS, IRON_VULTURE = 0x4000, 0x460A, 0x4BBC, 0x4F97, 0x5A53, 0x6575, 0x6C0E, 0x6F71

PALETTES = {
    COAST: {
        "S": [SKY, WHITE, "4030E8", BLACK], "W": ["FFE8B0", "F0A840", "A05800", BLACK], "B": ["FFF0B8", "F8B048", "B06000", BLACK],
        "E": [SKY, "F8B048", "B06000", BLACK], "G": ["F8B048", "B07028", "603808", BLACK], "T": ["A8E858", "28A028", "4030E8", BLACK],
        "V": [WHITE, "70D0F8", "4030E8", BLACK], "X": ["D8E0F0", "98A8C8", "505C90", BLACK]},
    WRECK: {
        "S": [SKY, WHITE, "3868C0", BLACK], "W": ["FFE8B0", "F0A840", "A05800", BLACK], "G": ["F8B048", "B07028", "603808", BLACK],
        "E": [SKY, "F8B048", "B06000", BLACK], "H": [WHITE, "E07850", "A02818", BLACK], "C": [WHITE, "F8C890", "A02818", BLACK],
        "I": [SKY, "D8E0F0", "6070A0", BLACK], "R": [SKY, "E07850", "A02818", BLACK]},
    STADIUM: {
        "S": ["38C8F8", WHITE, "2070D8", BLACK], "G": ["C8F060", "58B818", "206808", BLACK], "D": ["F8C880", "C07830", "704010", BLACK],
        "N": ["38C8F8", "FFF0A0", "A08020", BLACK], "C": ["F8D8A8", "E07848", "583068", BLACK], "F": ["38C8F8", "209828", "005010", BLACK],
        "I": ["38C8F8", "C0C8D8", "606C90", BLACK], "T": ["38C8F8", "48B028", "187018", BLACK]},
    CITY: {
        "S": [SKY, WHITE, "2070D8", BLACK], "I": [SKY, "E0E4F0", "707890", BLACK], "B": [SKY, "F0E8FF", "8070C8", BLACK],
        "R": [SKY, "F0A060", "B04018", BLACK], "T": [SKY, "48B028", "187018", BLACK], "X": [SKY, "3868D8", "2848A8", BLACK],
        "L": [SKY, "C0C8F8", "8890D8", BLACK]},
    CAVE: {
        "S": [BLACK, "5070F8", "2828B0", BLACK], "R": [BLACK, "F0A078", "984020", BLACK], "Q": ["E8F8E0", "90B890", "486050", BLACK],
        "W": [BLACK, "F8D088", "A06028", BLACK], "T": [BLACK, "A0E048", "188028", BLACK], "L": [BLACK, "90A0C0", "485888", BLACK],
        "G": ["FFE8A0", "E8A820", "985800", BLACK], "P": [BLACK, "C0D8B8", "587868", BLACK]},
    ICE_CAVE: {
        "S": ["080830", "2848A8", "4070D0", BLACK], "I": ["080830", "58D8F8", "1870C0", "404860"],
        "M": ["080830", "F0F8FF", "6090D0", "203060"], "Z": ["080830", "F8B048", "B06000", BLACK],
        "N": ["080830", "F0F8FF", "6090D0", "203060"]},
    MOUNTAINS: {
        "S": [SKY, "D0ECFF", "60A0E0", BLACK], "M": [WHITE, "A0C8F0", "4868B8", "182048"], "E": [SKY, WHITE, "4868B8", "182048"],
        "Z": [SKY, "F8B048", "B06000", BLACK], "N": [SKY, "D0ECFF", "2898C8", "104060"]},
    IRON_VULTURE: {
        "S": [SKY, "D0ECFF", "60A0E0", BLACK], "H": [SKY, "C0C8D8", "687890", BLACK], "B": [SKY, "F8B030", "C07018", BLACK]},
}
# The bonus stage uses the ice cave's tiles as clouds.
BONUS_STAGE = PALETTES[ICE_CAVE] | {
    "S": [SKY, WHITE, "3868C0", BLACK], "I": [SKY, WHITE, "70B0F0", "2040A0"], "M": [SKY, WHITE, "70B0F0", "2040A0"],
    "N": [SKY, "A0C8F0", "4868B8", "182048"]}

LETTERS = {
    COAST: ("S", dict(
        W="01-0f 10", G="11 12", B="13-22 2f 3f 4f 5f 60-6a 70-7f", T="23-25 33-35 54 55", V="26 27 36 37 3c 43-45", X="46 47 56 57")),
    WRECK: ("R", dict(S="00 60-65 6e 6f", W="01-0f 10", G="11 12", C="1a-1f 2a-2f 3a-3f 4a-4d", I="66-6d", E="70-7f")),
    STADIUM: ("S", dict(
        G="01 02", D="03 04", I="05-16", C="17 18 1a-1f 21-23 43-49 4a-4f 53-55", F="19 20 3d 40-42 50-52 56", T="2c-36", N="57 58")),
    CITY: ("S", dict(I="05-16", B="17-23 43 5b-5d 61 62", T="2c-36", X="52-59", L="4c-51 5e-60 63-69", R="6a-73")),
    CAVE: ("T", dict(S="00 60-6b", R="01-17", Q="1d-24", G="25-2a", L="5d-5f", W="18-1c 46 4b 4d", P="31 32 36-39")),
    ICE_CAVE: ("I", dict(S="00 6a-6d 70-73", M="01 3a-3f 40-44 46-50", N="74-7b")),
    MOUNTAINS: ("S", dict(M="01-25 4a", N="26-28 2b-36")),
    IRON_VULTURE: ("H", dict(S="00", B="34-3b 44-4a 54 55 64-66 4f 0c 0e 5f 6f 7c 74")),
}

# Value 0 is open sky and snow in the mountains, and open sky and the light parts of the Iron Vulture's beak at the end. What the sky
# does not reach takes value 1. For each: its level, and (room, corners from which the sky spreads).
TOP_LEFT, TOP_RIGHT, BOTTOM_LEFT = (0, 0), (0, 159), (143, 0)
MOUNTAIN_ROOMS = 4, [(1, [TOP_LEFT, TOP_RIGHT]), (2, [TOP_LEFT]), (4, [TOP_LEFT]), (6, [TOP_LEFT]), (8, [TOP_LEFT, TOP_RIGHT])]
VULTURE_ROOM = 5, 0, [TOP_LEFT, BOTTOM_LEFT]
SNOW, BEAK = 0x4A, 0x74                         # free tiles
SNOW_TILES = range(0x01, 0x26)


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
    level, room, corners = VULTURE_ROOM
    original = tile_set(rom, BANK, IRON_VULTURE)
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


def palette_numbers(edges):
    """{set: the palette number of each tile}"""
    result = {}
    for number, (default, tiles) in LETTERS.items():
        names = list(PALETTES[number])
        row = letters(SET_TILES, default, **tiles)
        for tile in edges if number == MOUNTAINS else ():
            row[tile] = "E"
        result[number] = [names.index(letter) for letter in row]
    return result


def write_rooms(rom, cells):
    """Give the rooms' cells their tiles, in a copy of the game's ROM."""
    for at, tile in cells.items():
        rom[at] |= tile
