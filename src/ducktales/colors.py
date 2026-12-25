"""All of DuckTales' colors, as the tables that color.asm reads."""
from ducktales import levels, screens, sprites
from ducktales.art import BACKGROUND, floors, video_tiles
from tools import WHITE, db, encode_tile
from engine.tables import palette_bytes

PALETTES = 8


def scenes():
    """[(the palette numbers of tiles $00-$ff, background palettes, object palettes)]: five screens, then the levels by their set"""
    objects = [[WHITE, *colors] for colors in sprites.PALETTES.values()]
    result = [(screens.palette_numbers(rules), palettes, objects) for palettes, rules in screens.SCREENS]
    result[0] = (*result[0][:2], screens.TITLE_SPRITES)
    result += [(levels.palette_numbers(level) + [0] * 128, list(levels.level_palettes(level).values()), objects) for level in levels.LEVELS]
    return [(numbers, palettes + [palettes[0]] * (PALETTES - len(palettes)), objects) for numbers, palettes, objects in result]


def redrawn_tiles(rom):
    """{set: [(address, pixels)]}. Bit 0 of an address stands for video bank 1."""
    def address(tile, bank=0):
        return 0x8000 + tile * 16 + bank

    result = {levels.AMAZON: [(address(BACKGROUND + tile), pixels) for tile, pixels in levels.amazon(rom).items()], 0x3E: [], 0x3F: []}
    for tile, pixels in screens.redrawn(rom).items():
        result[screens.TITLE_SETS[tile >> 3 & 1]].append((address(tile), pixels))
    scrooge = video_tiles(rom, floors(rom, 0)[0][0])
    for tiles, bank in ((sprites.second_tiles(scrooge), 1), (sprites.redrawn(scrooge), 0)):
        for tile, pixels in tiles.items():
            result.setdefault(sprites.set_of(tile), []).append((address(tile, bank), pixels))
    return result


def tables(rom):
    """The tables as assembler source"""
    shown, redrawn = scenes(), redrawn_tiles(rom)
    text = 'SECTION "tables",ROMX,ALIGN[8],BANK[1]\nT_BG:\n' + "".join(db(numbers) for numbers, _, _ in shown)
    text += "T_PAL:\n" + "".join(db(palette_bytes(palettes + objects)) for _, palettes, objects in shown)
    text += "T_OBJ:\n" + "".join(db(sprites.palette_numbers(number)) for number in range(sprites.FIRST_SET, sprites.LAST_SET + 1))
    text += "T_FIXES:\n" + "".join(f"  db ${number:02x}\n  dw F{number:02x}\n" for number in redrawn) + "  db 0\n"
    for number, tiles in redrawn.items():
        text += f"F{number:02x}:\n" + "".join(db(at.to_bytes(2, "little") + encode_tile(pixels)) for at, pixels in tiles) + "  dw 0\n"
    return text + "T_END:\n"
