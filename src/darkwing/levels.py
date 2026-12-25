"""Darkwing Duck's levels: a palette letter for every tile of every background set, and each level's palettes.

A palette lists its colors for tile values 0 to 3, which the game shows from dark to light. H is the status bar, Z the hearts."""
import numpy as np

from engine.graphics import SET_TILES, tile_set
from tools import BLACK, WHITE, flood, letters, tinted_by_name

HUD = [BLACK, "585858", "A8A8A8", WHITE]
HEARTS = [BLACK, "980018", "F02838", WHITE]
NAVY = "0828A8"

# The levels by their first background set. The second set of each has the next number.
BRIDGE, CITY, SEWER, FOREST, DOCKS, TOWER, SHIP = LEVELS = 0xC0, 0xC3, 0xC6, 0xE0, 0xCA, 0xC8, 0xCC

# What each level and its status bar have in place of black
DARK = {BRIDGE: "081048", CITY: "200840", SEWER: "082820", FOREST: "081048", DOCKS: "081048", TOWER: "200840", SHIP: "081048"}
PALETTES = {
    BRIDGE: {
        "S": [BLACK, NAVY, "7098FF", WHITE], "O": [BLACK, "804000", "F89000", "FFE8B0"], "I": [BLACK, "4070D8", "88B8F8", "D0F0FF"],
        "B": [BLACK, "703010", "B87840", "F8D098"], "C": [BLACK, NAVY, "B08040", "FFE8A0"], "R": [BLACK, NAVY, "E83020", WHITE]},
    CITY: {
        "S": [BLACK, "2870C8", "58B0FF", WHITE], "W": [BLACK, "902010", "C86040", "FFC8A0"], "T": [BLACK, "902010", "F0A050", "FFE8C0"],
        "C": [BLACK, "585868", "A8A8B8", WHITE], "L": [BLACK, "006878", "58B0FF", "E0FFFF"]},
    SEWER: {
        "W": [BLACK, "005830", "30A8A0", "C0FFE0"], "C": [BLACK, "3870A0", "B8B0A8", WHITE], "P": [BLACK, "486000", "A0B020", "F0F0A0"],
        "O": [BLACK, "A05020", "F0A868", "FFE8C8"], "A": [BLACK, "2050B8", "60A8F8", WHITE], "Y": [BLACK, "005830", "F8B000", "FFF0A0"]},
    FOREST: {
        "F": [BLACK, "085818", "30A020", "B0E860"], "B": [BLACK, "582800", "A86830", "F0C080"], "R": [BLACK, "684828", "B08858", "F0D8A8"],
        "A": [BLACK, "2050C0", "60A8F8", WHITE], "Q": [BLACK, "B05000", "F8B000", "FFF0A0"], "G": [BLACK, "286800", "58B820", "E0F880"]},
    DOCKS: {
        "S": [BLACK, "2858C8", "58B0FF", WHITE], "V": [BLACK, "8020A8", "58B0FF", WHITE], "M": [BLACK, "585868", "A8A8B0", WHITE],
        "A": [BLACK, "1858E0", "60A8F8", WHITE], "W": [BLACK, "702090", "9868C0", "FFF0A0"], "R": [BLACK, "A83000", "F08030", "FFE0B0"]},
    TOWER: {
        "S": [BLACK, NAVY, "7098FF", WHITE], "R": [BLACK, NAVY, "E04030", "FFC0A0"], "M": [BLACK, "606068", "B0B0B0", WHITE],
        "O": [BLACK, "804000", "E89840", "FFE8B8"], "T": [BLACK, "386878", "80B0C0", WHITE], "Y": [BLACK, NAVY, "F8A800", "FFF0A0"]},
    SHIP: {
        "S": [BLACK, "1830A0", "7098FF", WHITE], "W": [BLACK, "1830A0", "98A8C8", WHITE], "C": [BLACK, "005070", "0890B0", "E0FFFF"],
        "O": [BLACK, "A04810", "F0A050", "FFF0D0"], "R": [BLACK, "1830A0", "D88040", "FFE0B0"], "M": [BLACK, "505868", "98A0B0", WHITE]},
}
LETTERS = {
    BRIDGE: ("S", dict(
        O="40 50 02-0a 12-1a 41-43 51-53 48-4b 4e 4f 58-5b 5e 5f", I="01 0b-0d 1b-1d 20-22 30-32 2e 2f 3e 3f",
        B="24 25 75 34 2b 35 29 2a 0e 0f 1e 1f", C="78-7b 10", R="4c 4d 5c 5d")),
    CITY: ("W", dict(
        S="11 3b 54 20 68 69 78 79 32 33 66 67 3c 3d 2e 2f 3e 3f", T="08-0a 18-1a 60-64 70-74 1c 4a 4b 5a 5b 26 27 36 37",
        C="02-07 12-17 23 0b-0f 1b 1d 1e 1f 01 45 46 55 56 47 57 48 49 58 59", L="31 40-43 50-53 21 22 7a 6b 6a 7b")),
    SEWER: ("W", dict(
        C="01-07 11-17 20-22 30 31 23 2e 2f 3e 3f 40 50", P="08-0a 18-1a 67 77", O="0b-0d 1b-1d 48 49 58 59 41-43 51-53 64 65 74 75 24 34",
        A="0e 0f 1e 1f 29 2b 38 39 4c 4d", Y="26 27 36 37")),
    FOREST: ("F", dict(
        B="04-07 14-17 24 4c-4f 5c-5f 66-6b 76 77 7a 7b", R="28-2b 38-3b 48-4b 58-5b 19 1a 1b", G="08-0b 18-1b 2c 2d 3c 3d",
        A="0c 0d 1c 1d 22 23 32 33", Q="46 47 56 57")),
    DOCKS: ("W", dict(
        S="11 28 68 69 78 79", V="04-07 14-17",
        M="44 45 54 55 38 39 3c 3d 01-03 12 13 08-0d 18-1d 2e 2f 3e 3f 40 50 60-63 70-73 42 43 52 53 41 51",
        A="0e 0f 1e 1f 20 30 4c 10 21-23 31", R="29 2a 3a 3b 46 47 56 57 6a 6b 7a 7b 26 27 36 37 66 67 76 77")),
    TOWER: ("R", dict(
        S="00 11 34 2a 3a 3b 35 10", M="01 0d 1d 20-23 30-33 42 43 41 51-53 2d-2f 3d-3f", O="08-0a 18-1a 78-7b",
        T="02-07 12-17 44 47 54 57 0b 0c 1b 1c 64 65 74 75", Y="26 27 36 37 4c-4f 5c-5f 1e 1f 40 50 60 70")),
    SHIP: ("S", dict(
        W="01-07 12-17 0c 0d 1c 1d 26-2d 30-34 20 21", C="11 3c-3f 3a 39 38 44-46 54-56 22-25 37 3b",
        O="40-43 50-53 48-4b 58-5b 6a 6b 7a 7b 47 57", R="68 69 78 79", M="4c-4f 5c-5f 60-62 66 67 70-72 75-77")),
}
HEART_TILES = "6c-6f 7c-7f"                     # in every level
HEART = 0x2C, 0x2D, 0x3C, 0x3D                  # the full heart, in the second set of each level


def level_palettes(level):
    return tinted_by_name({"H": HUD, "Z": HEARTS, **PALETTES[level]}, DARK[level])


def palette_numbers():
    """{set: the palette number of each tile}"""
    result = {}
    for level, (default, tiles) in LETTERS.items():
        names = list(level_palettes(level))
        row = [names.index(letter) for letter in letters(2 * SET_TILES, default, **tiles, Z=HEART_TILES)]
        result[level], result[level + 1] = row[:SET_TILES], row[SET_TILES:]
    return result


def heart(rom):
    """{tile: pixels} of the full heart: red inside and a white rim"""
    tiles = tile_set(rom, BRIDGE + 1)
    first, second, third, fourth = (tiles[tile] for tile in HEART)
    pixels = np.block([[first, second], [third, fourth]])
    pixels[flood(pixels == 3, [(8, 8)])] = 2
    for shine in (4, 3), (4, 4), (5, 3):
        pixels[shine] = 3
    return dict(zip(HEART, (pixels[:8, :8], pixels[:8, 8:], pixels[8:, :8], pixels[8:, 8:])))
