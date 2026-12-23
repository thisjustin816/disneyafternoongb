"""DuckTales 2's story pictures: a palette for every tile, and gray areas that get the palette's third color."""

from engine.graphics import Screen, stored_layout
from tools import BLACK, WHITE, cell, label

SKY = "88C8FF"
PALETTES = {
    "X": [WHITE, "585858", "A8A8A8", BLACK], "K": [WHITE, "985820", "F89000", BLACK], "S": [WHITE, "985820", SKY, BLACK],
    "R": [WHITE, "D82000", SKY, BLACK], "O": [WHITE, "F89000", SKY, BLACK], "G": [WHITE, "18A000", SKY, BLACK],
    "B": [WHITE, "2060E0", SKY, BLACK], "M": [WHITE, "707890", "C0C8D8", BLACK], "U": [WHITE, "707890", "D82000", BLACK],
    "V": [WHITE, "707890", "F89000", BLACK]}
STORY = {letter: PALETTES[letter] for letter in "XKSROGBM"}         # the palettes of all pictures but the television
TELEVISION = {letter: PALETTES[letter] for letter in "XUVROGBM"}

DIARY, SHIP = (0xE7, 0xE8, 0xC4, 0xE6), (0xE9, 0xEA, 0xC4, 0xE8)
# Where the layout is, its sets, places (x, y) in gray areas that change, and the letter of each tile
PICTURES = [
    (0x1656C, DIARY, [], "KKKKKKKK KKKKKKSS KKKKKKSS KKKKKKKK KKKKKBBB SSSSSBBB"),
    (0x165D0, DIARY,
     [(8, 3), (9, 9), (1, 18), (3, 40), (9, 45), (12, 26), (16, 26), (21, 26), (16, 29), (30, 35), (32, 36), (52, 37), (54, 37), (25, 23),
      (33, 22), (35, 22), (41, 30), (43, 32), (60, 22), (62, 24), (58, 43), (41, 35), (44, 28)],
     "RRBBBBBB RRRBBBBG OOORRBBG OOOBOOOG RRRBOBOG RRBBBBGG"),
    (0x1659E, DIARY, [(26, 28), (30, 27), (36, 28), (24, 27), (28, 26), (46, 38), (42, 46), (50, 43)],
     "BBBBRRBB BBBRRRBB BBBBSBBB BBOOOOBB BBSSRRRB BBSSRRRB"),
    (0x16602, DIARY,
     [(35, 4), (32, 17), (34, 18), (37, 16), (15, 27), (13, 26), (5, 15), (14, 31), (3, 31), (20, 26), (25, 34), (36, 32), (44, 33),
      (30, 43), (37, 43), (3, 44), (20, 44), (45, 43), (55, 24), (53, 22), (61, 32), (56, 46), (10, 33), (14, 35), (40, 36)],
     "BBBRRBBB BRBBBBGG BBBOOBOO OOBOOGOG RRRRRGGG RRKKKKGG"),
    (0x162E7, SHIP, [(23, 10), (27, 20), (25, 17), (18, 29), (3, 27), (11, 31), (28, 27), (16, 24), (20, 24), (15, 28)],
     "BBBBBBBB BBSSBBBB BSSSBBBB SSSSBBBB BBBBBBBR BBBBKKKK"),
    *((at, SHIP,
       [(27, 26), (25, 24), (22, 28), (30, 30), (37, 26), (24, 30), (33, 29), (38, 25), (30, 40), (36, 38), (28, 45), (42, 42), (26, 40),
        (10, 40), (12, 39), (4, 42), (46, 39), (47, 40), (43, 40), (44, 40), (33, 32), (34, 31)],
       "BBBRRBBB BBBRRRBB BBBBBBBB RROOOOBB BOBRRBBB RRRRRBBB") for at in (0x163AF, 0x16319)),
    (0x163E1, SHIP, [(20, 19), (22, 18), (19, 24), (23, 25), (18, 21), (26, 22), (19, 7), (12, 7), (15, 7)],
     "BBBBBBBB BRRBBBBB BBSSBBBB BBSSBBBB BBBBBBBR BBBBKKKK"),
    (0x1634B, (0xEB, 0xC2, 0xC4, 0xEA), [], "MMMMMMMM MMMMUUMM MMMMVVMM MMMMVVMM MMMMMMMM MMMMMMMM"),
    (0x1637D, (0xEB, 0xEA, 0xC4, 0xE9), [(40, 35), (25, 26), (38, 34), (34, 31), (29, 29), (45, 37), (48, 33), (37, 43), (33, 40), (49, 31)],
     "BBBBBRRR BBBBRRRR BBBBBBBB BBOOOBBB BBBOOOBB BBBBOORR"),
]
GRAY, ACCENT = 2, 1
# The last picture's end is loaded over another set: that set's tiles 2 and 3 are 16 and 17 of the picture's.
OVER = {(0xEA, 2): 16, (0xEA, 3): 17}


def recolored(rom):
    """{(set, tile): letter} and {(set, tile): pixels}. A tile that several pictures share takes its colors from the first."""
    result, tiles = {}, {}
    for at, sets, places, text in PICTURES:
        layout = stored_layout(rom, at)
        if sets[1] == 0xEA and sets[0] == 0xEB:
            for (_, shown), stored in OVER.items():
                layout[layout == 0xC0 + shown] = 0xC0 + stored
        screen = Screen(rom, layout, sets)
        pixels = screen.pixels.copy()
        numbers, _ = label(pixels == GRAY)
        for x, y in places:
            if numbers[y, x]:
                pixels[numbers == numbers[y, x]] = ACCENT
        for y, row in enumerate(text.split()):
            for x, letter in enumerate(row):
                key = screen.key(y, x)
                if key not in result:
                    result[key], tiles[key] = letter, pixels[cell(y, x)]
    return result, tiles
