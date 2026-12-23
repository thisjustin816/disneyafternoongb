"""All of TaleSpin's colors, as the tables that color.asm reads."""
from talespin import levels, screens, sprites, title
from talespin.art import SET_TILES
from tools import WHITE, color_word, db, encode_tile, ranges, words

FADE_STEPS = 3
PALETTES = 8
# In place of a scene: text alone, and back to the level
NO_SCENE, TEXT_ALONE, LEVEL_AGAIN = 0xFF, 0xFE, 0xFD
NO_ROW = 0xFF
SPLASH_SET, BONUS_SET = 0x4DC4, 0x72FC          # sprite sets that also have background tiles
WOOD, WOOD_IN_SPLASH = 3, "53 54 63 64"


def faded(color, step):
    """A color word on its way to white"""
    parts = (color >> shift & 31 for shift in (0, 5, 10))
    return sum(part + (31 - part) * step // FADE_STEPS << shift for part, shift in zip(parts, (0, 5, 10)))


def scenes():
    """[(set, background palettes, object palettes)]. The bonus stage follows the ice cave. The text's scene has no set."""
    result = []
    for number, palettes in levels.PALETTES.items():
        result.append((number, palettes, sprites.IN_LEVELS))
        if number == levels.ICE_CAVE:
            result.append((None, levels.BONUS_STAGE, sprites.IN_LEVELS))
    result.append((screens.FONT, screens.PALETTES[screens.FONT], sprites.IN_LEVELS))
    result += [(number, palettes, sprites.IN_PICTURES) for number, palettes in screens.PALETTES.items() if number != screens.FONT]
    return result + [(title.SET, title.PALETTES, sprites.ON_TITLE)]


def scene_bytes(background, objects, step):
    shown = list(background.values())
    shown += [shown[0]] * (PALETTES - len(shown)) + [[WHITE, *colors] for colors in objects.values()]
    return words(faded(color_word(color), step) for palette in shown for color in palette)


def tables(rom):
    """The scene numbers that color.asm names, and the tables, as assembler source"""
    tiles, edges, _ = levels.separated(rom)
    title_letters, title_tiles = title.recolored(rom)
    names = list(title.PALETTES)
    background = levels.palette_numbers(rom, edges) | screens.palette_numbers() | {
        title.SET: [names.index(letter) for letter in title_letters],
        SPLASH_SET: [WOOD if tile in ranges(WOOD_IN_SPLASH) else 0 for tile in range(SET_TILES)], BONUS_SET: [0] * SET_TILES}
    objects = sprites.palette_numbers() | sprites.streamed_palette_numbers()
    shown = scenes()
    scene_of = {number: index for index, (number, _, _) in enumerate(shown)}
    text_scene = scene_of[screens.FONT]
    scene_of |= {screens.FONT: TEXT_ALONE, SPLASH_SET: LEVEL_AGAIN, BONUS_SET: LEVEL_AGAIN}
    redrawn = {}
    for (number, tile), pixels in (tiles | screens.corners(rom) | title_tiles).items():
        redrawn.setdefault(number, []).append((tile, pixels))

    rows = list(dict.fromkeys(bytes(row) for row in [*objects.values(), *background.values()]))
    text = 'SECTION "tables",ROMX[$4400],BANK[1]\nT_SETS:\n'
    for number in sorted(objects.keys() | background.keys()):
        row_numbers = [rows.index(bytes(kind[number])) if number in kind else NO_ROW for kind in (objects, background)]
        # The game's own code has already read the size, the first word, when it calls.
        text += db((number + 2).to_bytes(2, "big") + bytes([*row_numbers, scene_of.get(number, NO_SCENE)]))
        text += f"  dw F{number:x}\n" if number in redrawn else "  dw 0\n"
    text += "  db 0\n"
    for number, changed in redrawn.items():
        text += f"F{number:x}:\n" + "".join(db(bytes([tile]) + encode_tile(pixels)) for tile, pixels in changed) + "  db $ff\n"
    text += "  ds align[8]\nT_ROWS:\n" + "".join(db(row) for row in rows)
    text += "  ds align[8]\nT_PAL:\n"
    if len(shown) % 2:
        shown.append(shown[0])                  # color.asm finds the next step of a fade by the high byte of its address
    text += "".join(db(scene_bytes(colors, sprite_colors, step)) for step in range(FADE_STEPS) for _, colors, sprite_colors in shown)
    constants = {"TEXT": text_scene, "ICE": scene_of[levels.ICE_CAVE], "FADE": len(shown) // 2}
    return "".join(f"DEF {name} EQU {value}\n" for name, value in constants.items()) + text + "T_END:\n"
