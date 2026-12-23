"""All of Darkwing Duck's colors, as the tables that color.asm reads."""
import numpy as np

from darkwing import levels, pictures, screens, sprites
from engine.graphics import SET_TILES, tile_set
from engine.tables import pack, palette_bytes
from tools import WHITE

PALETTES = 8
SCENES = {
    **{level: list(levels.level_palettes(level).values()) for level in levels.LEVELS}, 0xE2: screens.LAST_BOSS, 0xEA: screens.NIGHT,
    0xEF: screens.RESULTS, 0xED: list(pictures.PORTRAIT_PALETTES.values()), 0xE5: list(pictures.TITLE_PALETTES.values()),
    0xE8: screens.TELEVISION, 0xE6: screens.MAP, 0xE3: screens.ENDING, 0xEE: screens.BONUS}       # by the set that is loaded for each
MAP = 0xE6
GRAY_OF_PORTRAITS = 0xEE, 0x11, np.full((8, 8), 2)
HEART_SETS = *(level + 1 for level in levels.LEVELS), 0xE2


def scene_bytes(scene, background):
    objects = sprites.PALETTES | (sprites.ON_MAP if scene == MAP else {})
    shown = background + [background[0]] * (PALETTES - len(background))
    return palette_bytes(shown + [[WHITE, *objects[letter]] for letter in sprites.ORDER])


def tables(rom):
    """The tables as assembler source"""
    rows = levels.palette_numbers() | screens.palette_numbers() | sprites.palette_numbers(rom)
    for tile in screens.THE_END_TILES:
        rows[screens.THE_END][tile] = screens.THE_END_NUMBER
    redrawn = {number: list(levels.heart(rom).items()) for number in HEART_SETS}
    for chosen, tiles, palettes in pictures.recolored(rom):
        for (number, tile), letter in chosen.items():
            rows.setdefault(number, [0] * SET_TILES)[tile] = list(palettes).index(letter)
        for (number, tile), pixels in tiles.items():
            if (pixels != tile_set(rom, number)[tile]).any():
                redrawn.setdefault(number, []).append((tile, pixels))
    redrawn[sprites.PORTRAITS] = list(sprites.portraits(rom).items())
    number, tile, pixels = GRAY_OF_PORTRAITS
    redrawn[number] = [(tile, pixels)]
    scene_of = {number: scene for scene, number in enumerate(SCENES)}
    return pack(rows, redrawn, scene_of, [scene_bytes(*scene) for scene in SCENES.items()], sprites.second_tiles(rom))
