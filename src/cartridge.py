"""The cartridge around the games: the vectors, the loader, and each game's RAM image in ROM.

No game runs from ROM bank 0. Its interrupt vectors jump to slots in cartridge RAM, which every RAM bank that a game maps fills with
that game's handlers."""
from relocate import CARTRIDGE_RAM, HALF, SLOT_BYTES, SLOTS, TRAP
from sm83 import add_labels, assemble_lines, value
from tools import BANK, lines, words

STACK = 0xDFE0
LOADER, LOADER_END = 0x61, 0x100
START = 0x7F00                      # in each game's color bank: code to call before the loader
HIGH_RAM, HIGH_RAM_BYTES = 0xFFF0, 15

# Copies an image to RAM and starts its game. The image: 16 KiB for cartridge RAM; then the address and size of the work RAM part, that
# part, 15 bytes for high RAM, the ROM bank to start with and the address to jump to.
LOADER_CODE = f"""
    ld d,a
    ld sp,${STACK:04x}
    ld a,@menu
    ld [$2000],a
    jp $4000
    launch:
    ld sp,${STACK:04x}
    push af
    srl a
    add a,@colors
    ld [$2000],a
    call ${START:04x}
    pop af
    ld e,a
    xor a
    ldh [$ffff],a
    ld sp,${STACK:04x}
    ld a,$0a
    ld [$0000],a
    ld a,e
    ld [$2000],a
    inc a
    push af
    xor a
    ld [$4000],a
    ld hl,$4000
    call half
    ld a,$01
    ld [$4000],a
    call half
    xor a
    ld [$4000],a
    pop af
    ld [$2000],a
    ld hl,$4000
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    ld d,a
    ld a,[hl+]
    ld c,a
    ld a,[hl+]
    ld b,a
    call copy
    ld de,${HIGH_RAM:04x}
    ld bc,${HIGH_RAM_BYTES:04x}
    call copy
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld a,e
    ld [$2000],a
    ld a,$01
    jp hl
    half:
    ld de,${CARTRIDGE_RAM:04x}
    ld bc,${HALF:04x}
    copy:
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,copy
    ret
"""


# The rst routines of all games. DuckTales uses all but 8; the others have some of the same at other places, and 8 at 0.
RST_CODE = {
    0x00: "add a,a\npop hl\nrst $18\nld e,[hl]\ninc hl\nld d,[hl]\njr $001d",        # a = which address of the table behind the rst
    0x08: "add a,a\nld e,a\nld d,$00\nadd hl,de\njr $0034",                          # a = which address of the table at hl
    0x10: "add a,a\npop hl\npush de\njr $0002",                                    # rst 0, but de is where the routine returns to
    0x18: "add a,l\nld l,a\nret nc\ninc h\nret",
    0x1D: "ld h,d\nld l,e\njp hl",
    0x20: "add a,l\nld l,a\njr nc,$0025\ninc h\nld a,[hl]\nret",
    0x28: "add a,a\nrst $18\nld e,[hl]\ninc hl\nld d,[hl]\nret",
    0x30: "ld a,[de]\nld [hl+],a\ninc de\nret",
    0x34: "ld a,[hl+]\nld h,[hl]\nld l,a\njp hl",
    0x38: "ld a,$01\nld [$2000],a\nldh [$ff93],a\nret",
}
VECTORS = 0x40, 0x48, 0x50, 0x58                # vertical blank, LCD status, timer, serial


def jump(target, labels=None):
    return assemble_lines([f"jp {target}"], 0, labels or {})


def ram_image(game, vblank, status, timer=None):
    """A game's two banks of ROM for the loader. vblank, status, timer: labels of its interrupt handlers."""
    slots = b"".join(jump(name, game.labels) if name else b"\xd9\0\0" for name in (vblank, status, timer))
    for half in game.first, game.second:
        dead = half is game.second and any(start <= HALF + SLOTS and HALF + SLOTS + SLOT_BYTES <= end for start, end, _ in game.plan.data_first)
        if not dead and set(half[SLOTS:SLOTS + SLOT_BYTES]) != {TRAP}:
            raise ValueError("the slots of the interrupt vectors are not free")
        half[SLOTS:SLOTS + SLOT_BYTES] = slots
    low, high = min(game.work_image), max(game.work_image) + 1
    work = bytes(game.work_image.get(at, 0) for at in range(low, high))
    # High RAM ends in the return from an interrupt that no game uses.
    high_ram = (slots + b"\0\xd9").ljust(HIGH_RAM_BYTES, b"\0")
    entry = value(game.from_first(game.plan.start), game.labels)
    return loader_banks(game.first + game.second, low, work, high_ram, game.plan.rom_bank + 1, entry)


def loader_banks(cartridge_ram, low, work, high_ram, bank, entry):
    """What the loader reads, as two banks of ROM. low: the address of `work`, which goes to work RAM. bank: the ROM bank that is
    mapped when the game starts at `entry`."""
    second = words((low, len(work))) + work + high_ram + bytes([bank]) + words([entry])
    return bytes(cartridge_ram), second


def fixed_bank(menu_bank, color_bank_offset, logo):
    """The start of bank 0: the vectors, the loader and the entry. A game's color bank is half its image's bank number and
    color_bank_offset more. logo: what the console checks before it
    starts a cartridge. Returns the bytes and the loader's labels."""
    rom, text = bytearray(b"\xff" * 0x150), LOADER_CODE
    for name, number in (("menu", menu_bank), ("colors", color_bank_offset)):
        text = text.replace(f"@{name}", f"${number:02x}")
    loader, labels = lines(text), {}
    add_labels(loader, LOADER, labels)
    code = assemble_lines(loader, LOADER, labels)
    if LOADER + len(code) > LOADER_END:
        raise ValueError("the loader does not fit")
    rom[LOADER:LOADER + len(code)] = code
    for number, vector in enumerate(VECTORS):
        rom[vector:vector + 3] = jump(f"${CARTRIDGE_RAM + SLOTS + 3 * number:04x}")
    for at, routine in RST_CODE.items():
        data = assemble_lines(lines(routine), at, {})
        rom[at:at + len(data)] = data
    rom[0x100:0x104] = b"\0" + jump(f"${LOADER:04x}")
    rom[0x104:0x134] = logo
    return rom, labels


def write_header(rom, title, color, mapper, rom_size, ram_size):
    from checksum import OFF_GLOBAL_SUM, OFF_HDR_SUM, global_checksum, header_checksum
    rom[0x134:0x143] = title.ljust(15, b"\0")
    rom[0x143] = color
    rom[0x144:0x146] = b"\0\0"
    rom[0x147:0x14A] = bytes([mapper, rom_size, ram_size])
    rom[0x14B] = 1
    rom[OFF_HDR_SUM] = header_checksum(rom)
    rom[OFF_GLOBAL_SUM:OFF_GLOBAL_SUM + 2] = global_checksum(rom).to_bytes(2, "big")
