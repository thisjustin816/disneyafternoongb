"""All of DuckTales 2's colors, as the tables that color.asm reads."""
from ducktales2 import levels, pictures, screens, sprites
from engine.graphics import SET_TILES, tile_set
from engine.tables import pack, palette_bytes
from tools import BLACK, WHITE, letters, ranges, rgb

LETTERS, SHOP_LETTERS = 0xC4, 0xC2
WINDOW_FACES, WINDOW_ITEMS, WINDOW_FACES_2, WINDOW_FACES_3 = 0xA1, 0xEC, 0xEE, 0xEF
LANDSCAPES = 0xE4, 0xE5                         # the sets with the pictures of the world
SHOP_ITEMS = 0xEB

TEXT = {"H": [WHITE, "A8A8A8", "585858", BLACK], "Z": levels.HEARTS}
SHOP = {
    "X": TEXT["H"], "P": [WHITE, "FFA8C0", "E03060", BLACK], "M": [WHITE, "A8C0D8", "587088", BLACK],
    "B": [WHITE, "78B0FF", "1848E0", BLACK], "K": [WHITE, "F0B060", "985820", BLACK]}
SHOP_TILES = letters(SET_TILES, "X", K="06 07 16 17", P="0a 0b 1a 1b", M="0c 0d 1c 1d", B="0e 0f 1e 1f")
SCENES = [
    *(levels.land_palettes(land) for land in levels.LANDS), TEXT, screens.TITLE_PALETTES, screens.MAP_PALETTES, SHOP, pictures.STORY,
    pictures.TELEVISION, levels.flooded_palettes()]
TEXT_SCENE, TITLE, MAP, SHOP_SCENE, STORY, TELEVISION, FLOODED = range(len(levels.LANDS), len(SCENES))
OUTSIDE_LEVELS = 0x80                           # in a level these sets don't change the scene
SCENE_OF = {
    **{land: number for number, land in enumerate(levels.LANDS)}, LETTERS: TEXT_SCENE | OUTSIDE_LEVELS, 0xC5: TITLE, 0xE4: MAP,
    SHOP_ITEMS: SHOP_SCENE | OUTSIDE_LEVELS, 0xE6: STORY, 0xE8: STORY, 0xE9: STORY, 0xEA: TELEVISION, levels.FLOODED: FLOODED}
BRIGHTNESS = 4                                  # the steps of a fade to white
PALETTES = 8
GOLD = 2                                        # this palette is gold in every land


def faded(color, step):
    return "".join(f"{value + (255 - value) * step // (BRIGHTNESS - 1):02X}" for value in rgb(color))


def page(palettes):
    """Eight palettes at each brightness"""
    return b"".join(palette_bytes([[faded(color, step) for color in palette] for palette in palettes]) for step in range(BRIGHTNESS))


def background_page(palettes):
    shown = list(palettes.values())
    return page(shown + [shown[0]] * (PALETTES - len(shown)))


def sprite_page(scene):
    objects = sprites.PALETTES | sprites.IN_SCENE.get(scene, {})
    return page([[WHITE, *objects[letter]] for letter in sprites.ORDER])


def fill(row, text, number):
    for tile in ranges(text):
        row[tile] = number


def window_rows():
    """The sets of the message windows, the shop and the status bar"""
    rows = {number: [0] * SET_TILES for number in (SHOP_LETTERS, LETTERS, WINDOW_FACES, WINDOW_ITEMS, WINDOW_FACES_2, WINDOW_FACES_3)}
    for number in (WINDOW_FACES, WINDOW_ITEMS, WINDOW_FACES_2, WINDOW_FACES_3):
        fill(rows[number], "3e 3f", 1)
    fill(rows[WINDOW_FACES], "00-32", GOLD)
    fill(rows[WINDOW_FACES_2], "00-37", GOLD)
    fill(rows[WINDOW_FACES_3], "00-37", GOLD)
    fill(rows[WINDOW_ITEMS], "06 07 0e 0f 16 17 1e 1f", GOLD)
    fill(rows[WINDOW_ITEMS], "0a 0b 1a 1b", 1)
    fill(rows[SHOP_LETTERS], "00-1b 20-23 28-2b 2e 2f", GOLD)
    fill(rows[SHOP_LETTERS], "1c-1f 24-27", 4)
    return rows


def tables(rom):
    """The tables as assembler source"""
    rows = levels.palette_numbers(rom) | window_rows()
    redrawn = {}

    def add(chosen, tiles, scene):
        for (number, tile), letter in chosen.items():
            rows.setdefault(number, [0] * SET_TILES)[tile] = scene.index(letter)
        for (number, tile), pixels in tiles.items():
            if (pixels != tile_set(rom, number)[tile]).any():
                redrawn.setdefault(number, []).append((tile, pixels))

    # The island that rises from the sea and the second picture of the falls are not on the map that recolored gets.
    for number in LANDSCAPES:
        rows[number] = [list(screens.MAP_PALETTES).index("A")] * SET_TILES
    letters_of, pixels_of = pictures.recolored(rom)
    for used, scene in ((pictures.STORY, pictures.STORY), ("UV", pictures.TELEVISION)):
        add({key: letter for key, letter in letters_of.items() if letter in used}, {}, list(scene))
    add({}, pixels_of, [])
    for screen, palettes in ((screens.title, screens.TITLE_PALETTES), (screens.world_map, screens.MAP_PALETTES)):
        add(*screens.recolored(*screen(rom), palettes), list(palettes))
    for tile, letter in enumerate(SHOP_TILES):
        if letter != "X":
            rows.setdefault(SHOP_ITEMS, [0] * SET_TILES)[tile] = list(SHOP).index(letter)
    # Sets that replace a part of a level's own
    rows[LETTERS][0x1C:0x20] = rows[levels.SCOTLAND + 1][0x28:0x2C]
    second, face, orange = sprites.scrooge(rom)
    copies = sprites.shaded(rom)
    rows = sprites.palette_numbers(second, orange, copies) | rows
    add({}, face, [])
    sprite_pages = [sprite_page(number) for number in range(len(SCENES))]
    distinct = list(dict.fromkeys(sprite_pages))      # most scenes have the same sprite colors
    text = pack(rows, redrawn, SCENE_OF, [*map(background_page, SCENES), *distinct], sprites.second_tiles(second),
                [(address, pixels) for address, pixels, _ in copies.values()])
    numbers = ", ".join(f"HIGH(T_PAL)+{len(SCENES) + distinct.index(colors)}" for colors in sprite_pages)
    return f"{text}SPRITE_PAGES: db {numbers}\n"
