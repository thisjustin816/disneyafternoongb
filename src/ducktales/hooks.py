"""Where DuckTales calls its color code (color.asm). The game keeps its own banks and its code in ROM."""
from sm83 import assemble_lines

# (address in the ROM, the three bytes there, the instruction that takes their place)
HOOKS = [
    (0x37E8, "210098", "jp clear"), (0x37F7, "2a1213", "jp copy"), (0x3826, "cd8638", "call fill"), (0x388A, "faa0c1", "jp flush"),
    (0x7C42, "210098", "jp fillmap"), (0x38A7, "11a3c1", "call enter"), (0x38D3, "3e01ea", "jp leave"), (0x3925, "e1d1c1", "jp loaded"),
    (0x7FD6, "1a22f0", "call sprite"), (0x3871, "af1279", "jp queued"), (0x1036, "faa1c1", "call trim"),
    (0x0264, "fa25c6", "call state_starts")]
SPRITE_REST = 0x7FD9, "a877"                    # behind the call of sprite, which does this too


def write(rom, labels):
    for at, old, new in HOOKS:
        replace(rom, at, old, assemble_lines([new], 0, labels))
    at, old = SPRITE_REST
    replace(rom, at, old, bytes(2))


def replace(rom, at, old, new):
    if rom[at:at + len(new)].hex() != old:
        raise ValueError(f"unexpected code at ${at:04x}")
    rom[at:at + len(new)] = new
