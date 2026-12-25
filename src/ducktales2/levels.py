"""DuckTales 2's levels: a palette letter for every tile of every background set, and each land's palettes.

A palette lists its colors for tile values 0 to 3, which the game shows from dark to light. H is the status bar, Z the hearts and
other red things in it."""
from tools import BLACK, WHITE, grid, ranges, tinted_by_name
from engine.graphics import SET_TILES, tile_set

HUD = [BLACK, "585858", "A8A8A8", WHITE]
HEARTS = [BLACK, "F89000", "E01800", WHITE]

# The lands by their first background set. The second set of each has the next number.
NIAGARA, SHIP, EGYPT, SCOTLAND, CASTLE, LAST_SHIP = LANDS = 0xC0, 0xC8, 0xCB, 0xCD, 0xE0, 0xE2

# What each land and its status bar have in place of black
DARK = {NIAGARA: "081048", SHIP: "081048", EGYPT: "200840", SCOTLAND: "102038", CASTLE: "200840", LAST_SHIP: "081048"}
PALETTES = {
    NIAGARA: {
        "K": [BLACK, "003C78", "53AEFF", WHITE], "W": [BLACK, "7868E0", "C0B8FF", WHITE], "B": [BLACK, "503000", "886000", "C09840"],
        "E": [BLACK, "503000", "53AEFF", WHITE], "G": [BLACK, "206028", "90B890", WHITE], "O": [BLACK, "804000", "F0A030", "FFE8B0"]},
    SHIP: {
        "N": [BLACK, "102878", "3050D8", "A0B0FF"], "T": [BLACK, "702800", "C86000", "FFB050"], "G": [BLACK, "244400", "508010", "A8C850"],
        "S": [BLACK, "484858", "A0A0B0", WHITE], "O": [BLACK, "804000", "F0A030", "FFE8B0"]},
    EGYPT: {
        "K": [BLACK, "582800", "A8D8FF", WHITE], "Y": [BLACK, "3C4800", "A8B000", "E8F060"], "G": [BLACK, "3C4800", "687800", "98A030"],
        "D": [BLACK, "A06000", "F0A830", "FFE8A0"], "O": [BLACK, "804000", "F0A030", "FFE8B0"], "R": [BLACK, "602800", "A86020", "F0B070"]},
    SCOTLAND: {
        "K": [BLACK, "006000", "53AEFF", WHITE], "T": [BLACK, "402800", "785000", "B08840"], "R": [BLACK, "704020", "D09060", "FFE0B8"],
        "G": [BLACK, "005800", "20A800", "A0F040"], "S": [BLACK, "305058", "88B0B8", WHITE], "E": [BLACK, "402800", "53AEFF", WHITE]},
    CASTLE: {
        "K": [BLACK, "202860", "9098C8", WHITE], "W": [BLACK, "482000", "804010", "C08040"], "G": [BLACK, "304010", "708030", "C0C880"],
        "S": [BLACK, "206058", "78C0B0", "E0FFF8"], "O": [BLACK, "804000", "F0A030", "FFE8B0"], "M": [BLACK, "484858", "A0A0B0", WHITE]},
    LAST_SHIP: {
        "K": [BLACK, "202860", "9098C8", WHITE], "W": [BLACK, "401848", "804088", "C890D0"], "G": [BLACK, "303850", "707890", "C0C8E0"],
        "S": [BLACK, "702010", "C85838", "FFC8A0"], "O": [BLACK, "804000", "F0A030", "FFE8B0"], "M": [BLACK, "484858", "A0A0B0", WHITE]},
}
# Scotland has no gold palette. Its skin tones stand in for it.
STAND_IN = {SCOTLAND: {"O": "R"}}
# The breakable blocks that all lands share take palette 4, which is stone in every land that has them.
BLOCKS = {NIAGARA: "G", EGYPT: "Y", SCOTLAND: "S", CASTLE: "M", LAST_SHIP: "M"}

FIRST_LETTERS = {
    0xC0: grid("""
        K K K K K K K K B B K K K K K K
        K K K K E E B B E E B B B B K K
        B B B B B B B B G G K B B B B B
        B B B B B B B B G G W W W W W W"""),
    0xC1: grid("""
        G G G G G G O O G G G K G G G G
        G G G G G G O O G G G G G G G G
        G G G G W W O O K K K K O O O O
        G G K K W W O O H H H H H H Z Z"""),
}
# The letters of a set's dark tiles and of all others
DARK_AND_LIGHT = {0xC8: "GT", 0xC9: "GT", 0xCB: "GY", 0xCC: "GY", 0xCD: "TR", 0xCE: "TS", 0xE0: "WS", 0xE1: "GS", 0xE2: "WS", 0xE3: "GS"}
STATUS_BAR = ["H"] * 6 + ["Z"] * 2                  # the last tiles of each land's second set
# What differs from that, in order: a letter and its tiles, counted from the start of the first set
EXCEPTIONS = {
    SHIP: [("S", "02 04-0c 6e 6f"), ("N", "00 01 03 0d 0e 3a-3f 20-22 30-32"), ("T", "48-4f 58-5f"), ("G", "18 19"),
           ("N", "13 14 2d")],
    EGYPT: [("K", "01 0a 0f 10-13 16 17 1e 1f 20 21 30 31 28 29 38 39 2e 2f"), ("D", "3a-3f"),
            ("R", "04-07 15 18 19 1a 1b 22 23 26 27 32 33 36 37 2a-2d 48-4d 58-5b"), ("O", "4e 4f 5e 5f 64 65 74 75 6c-6f")],
    SCOTLAND: [("K", "01 20 21 24-27 34 35"), ("E", "13 22 23 2c-2f"), ("G", "02-05"), ("S", "10 11 6c-6f")],
    CASTLE: [("K", "01-03 20 21 25 2d 35 4e 4f 3e 3f"), ("M", "0c-0f 13 14 1c-1f 10 11 15 6e 6f 64 65 74 75 68-6d"), ("K", "30-32"),
             ("G", "28-2c 38-3d 26 27 36 37 5e 5f"), ("S", "43 46 47 56 57"), ("O", "04 05 08 09 0a 0b 18 19 1a 1b"),
             ("W", "2e 4c 4d 5c 5d")],
    LAST_SHIP: [("K", "01-05 0a 0b 1a 1b 20 21 25 2d 35 4e 4f"), ("M", "0c-0f 13 14 1c-1f 10 11 15 6e 6f 64 65 74 75 68-6d"),
                ("K", "30-32"), ("G", "28-2c 38-3d 26 27 36 37"), ("S", "46 47 56 57"), ("O", "08 09 18 19 23"),
                ("M", "22 3e 3f 4c 4d 2e 2f")],
}
# The last tiles of a set that replace ship tiles 02-11 in the flooded hold: the hull above the water, then what is under water
SHIP_CHANGED, CHANGED_LETTERS = 0xC3, "SSSTNNNNNNNNNNNN"
# The set with Scotland's flooded floors. Water (K) and stone under water (E) take the palettes that are the sky's outdoors.
FLOODED = 0xCF
FLOODED_LETTERS = grid("""
    K K K K K K K E K K K K E E E E
    E E E E E E K K E E E E E E E E
    E E E E S S S S T T T T S S S S
    E E E E S S S S T T K K S S S S""")
FLOODED_COLORS = {"K": [BLACK, "0858A8", "53AEFF", WHITE], "E": [BLACK, "103860", "3878B0", "88C0F0"]}


def set_letters(rom):
    """{set: the letters of its tiles}"""
    letters = {number: list(row) for number, row in FIRST_LETTERS.items()}
    for number, (dark, light) in DARK_AND_LIGHT.items():
        row = [dark if (tile == 3).sum() < 3 and tile.mean() < 1.3 else light for tile in tile_set(rom, number)]
        letters[number] = row[:56] + STATUS_BAR if number - 1 in LANDS else row
    for land, exceptions in EXCEPTIONS.items():
        for letter, tiles in exceptions:
            for tile in ranges(tiles):
                letters[land + tile // SET_TILES][tile % SET_TILES] = letter
    return letters


def land_palettes(land):
    """The land's palettes in order. Palette 2 is gold, for the pictures in message windows, and 4 has the shared blocks."""
    rest = dict(PALETTES[land])
    gold = STAND_IN.get(land, {}).get("O", "O")
    result = {"H": HUD, "Z": HEARTS, gold: rest.pop(gold)}
    first = next(iter(rest))
    result[first] = rest.pop(first)
    if block := BLOCKS.get(land):
        result[block] = rest.pop(block)
    return tinted_by_name(result | rest, DARK[land])


def flooded_palettes():
    return land_palettes(SCOTLAND) | tinted_by_name(FLOODED_COLORS, DARK[SCOTLAND])


def palette_numbers(rom):
    """{set: the palette number of each tile}"""
    letters, result = set_letters(rom), {}
    for land in LANDS:
        names = list(land_palettes(land))
        for number in (land, land + 1):
            result[number] = [names.index(STAND_IN.get(land, {}).get(letter, letter)) for letter in letters[number]]
    names = list(land_palettes(SHIP))
    result[SHIP_CHANGED] = [0] * (SET_TILES - len(CHANGED_LETTERS)) + [names.index(letter) for letter in CHANGED_LETTERS]
    names = list(flooded_palettes())
    result[FLOODED] = [names.index(letter) for letter in FLOODED_LETTERS]
    return result
