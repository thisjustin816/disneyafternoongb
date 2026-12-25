"""TaleSpin's characters: an object palette letter for every tile of every sprite set."""
from talespin.art import SET_TILES
from tools import BLACK, letters

# Colors for tile values 1 to 3
IN_LEVELS = {
    "O": ["F8B838", "C85010", BLACK], "G": ["C8D0E0", "6878A0", BLACK], "R": ["F8A890", "D82020", BLACK], "Y": ["F8E878", "D09010", BLACK],
    "N": ["A0E070", "209030", BLACK], "B": ["98C8F8", "2858D0", BLACK], "T": ["F8C890", "A05820", BLACK], "P": ["98D0FF", "D83020", "101058"]}
# The parachute at the end of a game uses a level's sprites, so the first two palettes suit both.
IN_PICTURES = {
    "k": ["F8B860", "C86010", BLACK], "g": ["C0C8D8", "7080A8", BLACK], "z": ["F8C078", "B85818", BLACK], "n": ["E8A868", "984818", BLACK],
    "l": ["F8D880", "B87020", BLACK], "o": ["F8B838", "C85010", BLACK], "r": ["F87858", "C02018", BLACK], "p": IN_LEVELS["P"]}
# The title's scarf flies in the wind: red with a dark inside, and gray where it meets the head.
ON_TITLE = IN_PICTURES | {
    "g": ["800020", "F88060", "D03000"], "n": ["D03000", "A8A8B0", BLACK], "l": ["FFFFFF", "D0ECFF", "A0D8FF"],
    "o": ["F8C040", "D03000", BLACK], "p": ["53AEFF", "A8D8FF", "FFFFFF"]}

LEVEL_SETS = {
    0x42C0: ("G", dict(
        R="00-03 10-13 20-23 53 54 63 64 6d-6f 70-75", Y="04 07 14 17 24 27 30-34 40-44 50-52 60-62 55-57 48-4d 58-5d",
        B="05 06 08 09 0b 15 16 18 19 1b 25 26 28 29")),
    0x490D: ("G", dict(
        R="00-08 10-18 20-28", B="0a 0b 1a 1b 30-32 40-42 50-52 68-6a",
        T="09 19 29-2b 3d 3e 4c-4e 5c-5e 60-62 70-72 35-37 45-47 55-57 38-3a 48-4a 58-5b 63-67 73-77", N="0c-0e 1c-1e 2c-2e", Y="0f 1f 2f 3f 4f 5f 6b-6d 78-7a")),
    0x5068: ("T", dict(
        Y="0d 23", N="0a-0c 1a-1c 2a-2c 3a-3c 33-38 40-44 50-54 6e 6f 7f 7d 7e",
        G="0e 0f 1d-1f 2d-2f 3d-3f 4d-4f 5d-5f 26 27 45-47 55-57 70-75 7a-7c", R="48 49 58 59 68 69 78 79 4a-4c 5a-5c 6a-6c")),
    0x57C3: ("G", dict(
        B="00-03 10-13 49 4a 59 5a", R="04-09 14-19 24-29", T="4b 5b 5c 6b 7b 7c 4c", Y="0a 0b 51 52 60-62 70-72 64-66 74 75")),
    0x5E9E: ("T", dict(
        N="00-05 10-15 20-25 30 31 09-0b 19-1b 29-2b 3a 3b", B="06-08 16-18", G="0f 1f 2f 54-56 64-6a 74-79 7a",
        R="28 3c 4a 57-59 5a 70-72 7d", Y="3f 4b-4f 5b-5f 6b-6f 7b 7c 7e 7f")),
    0x4DC4: ("O", dict(
        R="0d 0e 19 33 34 43 44 35 36 45 46 57 67", G="01 04 07 0f 50-52 60-62 69 1c-1f 2d-2f 5d", B="37 38 47 48",
        Y="39 3a 49 4a 55 56 65 66 6b-6d 5c", T="53 54 63 64", N="29 2a 2b 2c")),
    0x72FC: ("Y", dict(
        O="20 21 30-32 40-42 27 28", G="1c-1f 2d-2f 3b-3f 4b-4f 51-56 61-66", R="33-36 43-46 68", B="37 38 47 48 22 23 24", T="57-59 67 5a-5f")),
}
# Sets that come in with the screen on, at the ends of two levels. color.asm knows them by their address with bit 15 set, because a
# background set in another bank has the address of one of them.
STREAMED = 0x8000
MACHINE_SET, SHIELD_SETS = 0x57C3, (0x4000, 0x4016, 0x4069)
PICTURE_SETS = {
    0x549E: ("g", dict(o="58 59 68 69")), 0x40C9: ("z", dict(k="00-0b 10-1b 20-2b 30-3b 40-4b")),
    0x4725: ("g", dict(n="30-35 40-45 50-52 60-62 37 47 56 63", l="70-72 0c-0f 1c-1f 2c-2f 38-3f 48-4f 58-5f 68-6f 78-7f")),
    0x7DE0: ("o", dict(l="01 02 05-09 15-19")),
}


def palette_numbers():
    """{set: the palette number of each tile}"""
    return {
        number: [list(palettes).index(letter) for letter in letters(SET_TILES, default, **tiles)]
        for sets, palettes in ((LEVEL_SETS, IN_LEVELS), (PICTURE_SETS, IN_PICTURES)) for number, (default, tiles) in sets.items()}


def streamed_palette_numbers():
    shield = [list(IN_LEVELS).index("Y")] * SET_TILES
    return {STREAMED | MACHINE_SET: palette_numbers()[MACHINE_SET]} | {STREAMED | number: shield for number in SHIELD_SETS}
