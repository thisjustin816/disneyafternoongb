"""TaleSpin's pictures and menus: palettes and a palette letter for every tile. The first palette is the one for text."""
from talespin.art import SET_TILES, tile_set
from tools import BLACK, WHITE, letters, points

TEXT = [WHITE, "A0A8C0", "586080", BLACK]
# The frame around each picture: gold on bricks
FRAME = {"W": TEXT, "B": ["F8D098", "F0A020", "A05000", BLACK], "F": [WHITE, "F8D8A0", "F0A020", BLACK]}
FRAME_TILES = dict(W="00", B="02 03", F="01 04-0a")
FUR, PURPLE, METAL = [WHITE, "F8C078", "B85818", BLACK], [WHITE, "F080F0", "A820B8", BLACK], [WHITE, "C0D0E8", "6078A0", BLACK]

FONT, BALOO, BALOO_2, BUILDING, TREASURE, SHOP = 0x549E, 0x61B0, 0x655E, 0x59E4, 0x5DB2, 0x6872
BANK = 6
PALETTES = {
    FONT: {
        "W": TEXT, "R": [WHITE, "F8A0A0", "E02020", BLACK], "T": [WHITE, "F0B060", "A05818", BLACK], "Y": [WHITE, "F8E070", "D09818", BLACK],
        "O": [WHITE, "F8B038", "D05010", BLACK], "J": [WHITE, "90B8F8", "2858D8", BLACK]},
    BALOO: FRAME | {"Z": FUR, "P": PURPLE, "M": [WHITE, "F8B040", "A05000", BLACK], "Y": [WHITE, "F8E090", "D89830", BLACK]},
    BALOO_2: FRAME | {"Z": FUR, "P": PURPLE, "M": METAL},
    BUILDING: FRAME | {
        "Z": [WHITE, "F8B860", "C86010", BLACK], "U": [WHITE, "A0B0E8", "4858A8", BLACK], "X": [WHITE, "A0B0E8", "C86010", BLACK]},
    TREASURE: FRAME | {
        "G": [WHITE, "C0C8D8", "7080A8", BLACK], "N": [WHITE, "E8A868", "984818", BLACK], "Y": ["FFF4A0", "E8B838", "906000", BLACK],
        "V": [WHITE, "60C868", "207838", BLACK], "R": [WHITE, "F87858", "C02018", BLACK]},
    SHOP: FRAME | {
        "Z": [WHITE, "F8D880", "B87020", BLACK], "M": METAL, "O": [WHITE, "F8B038", "D05010", BLACK], "U": [WHITE, "98C8F8", "3860C0", BLACK]},
}
LETTERS = {
    FONT: ("W", dict(R="5a-5d", T="3c 3d 4c 4d", Y="3e 3f 4e 4f", O="58 59 68 69", J="30-3a 40-4a 50-57 60-67")),
    BALOO: ("Z", dict(
        P="0c 0d 1b-1e 2b-2e 3b-3e 6e 6f 14 18-1a", M="1f 2f 3f 4b-4d 5b-5d 6b-6d 15-17", Y="68-6a 78-7a 4e 4f 5e 5f 12 13")),
    BALOO_2: ("Z", dict(P="4c 5b 5c 5d 6b-6e 7b-7d 16-19", M="1e 1f 2e 2f 3f 15")),
    BUILDING: ("U", dict(Z="22 32 33 42 52 47-49 57-59 68 69 6b-6d 15-18", X="79")),
    TREASURE: ("Y", dict(
        G="45-48 55-58 65-68 75-78 4b-4e 0f 1f", N="71-74 0b-0e 1b-1e 61 62 63 64", R="25-28 35-38", V="2b-2e 3b-3e")),
    SHOP: ("M", dict(
        W="70 71 72 73 75 76", Z="30-34 44 54 64 74 17 45 55 56 65 66", U="10-13 20-23 3d-3f 4d-4f 5d-5f",
        O="37-39 47-49 57-59 4a-4c 5a-5c 6a-6f 68 69 77-7f")),
}
# Bits of brick in the corners of the frame would take the frame's gold.
CORNERS = {0x01: "0:0-1 1:0", 0x06: "6:7 7:6-7", 0x09: "0:4-7 1:5-7 2:6-7 3:7"}


def palette_numbers():
    """{set: the palette number of each tile}"""
    result = {}
    for number, (default, tiles) in LETTERS.items():
        row = letters(SET_TILES, default, **tiles)
        if number != FONT:
            frame = letters(SET_TILES, "", **FRAME_TILES)
            row = [framed or letter for framed, letter in zip(frame, row)]
        names = list(PALETTES[number])
        result[number] = [names.index(letter) for letter in row]
    return result


def corners(rom):
    """{(set, tile): pixels} of the frame's corners"""
    result = {}
    for number in LETTERS:
        for tile, text in CORNERS.items() if number != FONT else ():
            pixels = tile_set(rom, BANK, number)[tile].copy()
            for point in points(text):
                pixels[point] = 3
            result[number, tile] = pixels
    return result
