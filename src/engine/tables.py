"""The color tables that color.asm reads, as assembler source."""
import numpy as np

from tools import color_word, db, encode_tile, words

OVERLAY_COLOR = 2


def palette_bytes(palettes):
    return words(color_word(color) for palette in palettes for color in palette)


def pack(rows, redrawn, scene_of, scenes, overlays, copies, behind=()):
    """rows: {set: the palette numbers of its 64 tiles}. redrawn: {set: [(tile, pixels)]}. scene_of: {set: the scene that it is
    loaded for}. scenes: the bytes of the palettes. overlays: [(address, pixels)] of the tiles for second sprites. copies: the same for shaded copies.
    behind: the pixels of the tiles behind the portraits."""
    names, redrawn_sets = sorted(rows), sorted(redrawn)
    row_of, redrawn_of, scene_index = [0xFF] * 256, [0] * 256, [0xFF] * 256
    for number, name in enumerate(names):
        row_of[name] = number
    for number, name in enumerate(redrawn_sets, 1):
        redrawn_of[name] = number
    for name, scene in scene_of.items():
        scene_index[name] = scene
    text = 'SECTION "tables",ROMX[$4400],BANK[1]\nT_IDX:\n' + db(row_of) + db(redrawn_of) + db(scene_index)
    text += "T_ROWS:\n" + "".join(db(rows[name]) for name in names)
    text += "  ds align[8]\nT_FIXES:\n" + "".join(f"  dw F{name:02X}\n" for name in redrawn_sets)
    for name in redrawn_sets:
        text += f"F{name:02X}:\n" + "".join(db(bytes([tile]) + encode_tile(pixels)) for tile, pixels in redrawn[name]) + "  db $ff\n"
    text += "  ds align[8]\nT_PAL:\n" + "".join(db(scene) for scene in scenes)
    # Second sprites use the third color only, so one of the two bit planes is enough.
    text += "T_OV:\n" + "".join(db(address.to_bytes(2, "big") + encode_tile(pixels)[1::2]) for address, pixels in overlays)
    text += "  db 0\nT_COPIES:\n" + "".join(db(address.to_bytes(2, "big") + encode_tile(pixels)) for address, pixels in copies)
    return text + "  db 0\nT_BEHIND:\n" + "".join(db(encode_tile(pixels)) for pixels in behind) + "T_END:\n"


def overlay_tile(mask):
    return np.where(mask, OVERLAY_COLOR, 0)
