"""The cartridge around the games: the vectors, the loader, and each game's RAM image in ROM.

DuckTales runs from ROM bank 0. The interrupt vectors jump to three slots in cartridge RAM, which every RAM bank that a game maps
fills with that game's handlers."""
from relocate import CARTRIDGE_RAM, HALF, SLOT_BYTES, SLOTS, TRAP
from sm83 import add_labels, assemble_lines, value
from tools import BANK, lines

STACK = 0xDFE0
LOADER, LOADER_END = 0x61, 0x100
START = 0x7F00                      # in each game's color bank: code to call before the loader (DuckTales: to jump to)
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
    or a
    jr z,ducktales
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
    ducktales:
    ld a,@ducktales
    ld [$2000],a
    jp ${START:04x}
"""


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
    second = (b"".join(number.to_bytes(2, "little") for number in (low, len(work))) + work + high_ram
              + bytes([game.plan.rom_bank + 1]) + entry.to_bytes(2, "little"))
    return bytes(game.first + game.second), second


def write_fixed_bank(rom, menu_bank, ducktales_bank, color_bank_offset):
    """The vectors and the loader, in what DuckTales leaves free of bank 0. A game's color bank is half its image's bank number and
    color_bank_offset more. Returns the loader's labels."""
    text = LOADER_CODE
    for name, number in (("menu", menu_bank), ("ducktales", ducktales_bank), ("colors", color_bank_offset)):
        text = text.replace(f"@{name}", f"${number:02x}")
    loader, labels = lines(text), {}
    add_labels(loader, LOADER, labels)
    code = assemble_lines(loader, LOADER, labels)
    if LOADER + len(code) > LOADER_END:
        raise ValueError("the loader does not fit")
    rom[LOADER:LOADER + len(code)] = code
    for number, vector in enumerate((0x40, 0x48, 0x50)):
        rom[vector:vector + 3] = jump(f"${CARTRIDGE_RAM + SLOTS + 3 * number:04x}")
    # The end of DuckTales' rst 0 moves out of the way of rst 8, which gets the jump table routine that the other games have at rst 0.
    for at, code in ((0x06, "jr $001d"), (0x1D, "ld h,d\nld l,e\njp hl"),
                     (0x08, "add a,a\nld e,a\nld d,$00\nadd hl,de\njr $0034"), (0x34, "ld a,[hl+]\nld h,[hl]\nld l,a\njp hl")):
        data = assemble_lines(lines(code), at, {})
        rom[at:at + len(data)] = data
    rom[0x100:0x104] = b"\0" + jump(f"${LOADER:04x}")
    return labels


def write_header(rom, title, color, mapper, rom_size, ram_size):
    from checksum import OFF_GLOBAL_SUM, OFF_HDR_SUM, global_checksum, header_checksum
    rom[0x134:0x143] = title.ljust(15, b"\0")
    rom[0x143] = color
    rom[0x144:0x146] = b"\0\0"
    rom[0x147:0x14A] = bytes([mapper, rom_size, ram_size])
    rom[0x14B] = 1
    rom[OFF_HDR_SUM] = header_checksum(rom)
    rom[OFF_GLOBAL_SUM:OFF_GLOBAL_SUM + 2] = global_checksum(rom).to_bytes(2, "big")
