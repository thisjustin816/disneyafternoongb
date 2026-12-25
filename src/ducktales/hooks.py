"""Where DuckTales calls its color code."""

# {address in the ROM: (the bytes there, how many bytes the new instructions take the place of, the instructions)}
HOOKS = {
    0x0264: ("fa25c6", 3, "call toZ_state_starts"),
    # An object from a chest gets the number that is in e: the low byte of the address of the chest's routine in the original.
    0x0C6D: ("573e01", 3, "ld d,a / ld a,[$ca06] / and $fe / add a,a / add a,$3f / ld e,a / ld a,$01"),
    0x1036: ("faa1c1", 3, "call trim"),
    0x32AE: ("1ac9", 2, "jp read_script"),
    0x34E5: ("cdd511", 3, "call toX_hit"),
    0x37E8: ("210098", 3, "jp clear"),
    0x37F7: ("2a1213", 3, "jp copy"),
    0x3826: ("cd8638", 3, "call fill"),
    0x3871: ("af1279", 3, "jp queued"),
    0x388A: ("faa0c1", 3, "jp flush"),
    0x38A7: ("11a3c1", 3, "call enter"),
    0x38D3: ("3e01ea0020", 5, "jp leave"),
    0x3925: ("e1d1c1c9", 4, "pop hl / pop de / pop bc / jp toX_loaded"),
    0x7C42: ("210098", 10, "call toY_fillmap / jp $7c4c"),
    0x7FD6: ("1a22f0a877", 5, "call sprite / nop / nop"),
}
X_KEEPS = 0x37F7,                       # bank X has this routine too, but never copies to a screen map with it


def check(rom):
    """Is this the game that the changes are for?"""
    for at, (old, _, _) in HOOKS.items():
        if rom[at:at + len(old) // 2].hex() != old:
            raise ValueError(f"unexpected code at ${at:04x}")
