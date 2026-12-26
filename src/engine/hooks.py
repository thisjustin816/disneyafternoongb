"""New code for the shared engine: stubs in work RAM that let its two halves and the color code call each other."""
from relocate import SAME, SECOND, WORK
from tools import lines

NOP = ["nop"]
RSTS = {0x00: 0x00, 0x08: 0x10, 0x10: 0x18, 0x18: 0x20, 0x20: 0x28}

# The color code's entries, from color.asm
SET_LOADED, PART_LOADED, SCREEN_ON, FLUSH, THIN, MODE_STARTS, FULL = 0xA000, 0xA003, 0xA006, 0xA009, 0xA00C, 0xA010, 0xA01D


def interpreter_edits(start, call, after_pointer, to_address):
    """What changes in the script interpreter, which runs in the second half.
    start: where it loads the table of handlers. call: its command that calls code. after_pointer: where it has read a pointer to a
    script into a and l. to_address: such a place that keeps the instruction only."""
    edits = {at: [SAME, "call xlt"] for at in after_pointer}
    edits[start] = ["ld de,ops"]
    # "ld h,a / jp hl" and "push hl / ld bc,back / push bc / jp hl" go through godo, which maps the half that holds the code.
    for at, new in ((0, "jp godo"), (1, ""), (5, "ld d,a\npush hl"), (6, "ld bc,back"), (7, ""), (8, ""), (11, "push bc"),
                    (12, "jp godo"), (13, ""), (14, f"jp i_{to_address:04x}")):
        edits[call + at] = lines(new) if new else []
    return edits


def stubs(vblank, clear, free, enter, loop, copy, colors, attributes, tile_colors, cursor):
    """vblank, clear, copy: the game's routines, where they are now. free: the two spans of work RAM that the game does use, for the
    code that clears it: (address, size). enter, loop: the interpreter's entry and its main loop. colors: the page with the palette of
    each sprite tile. attributes, tile_colors, cursor: where high RAM holds a sprite's attributes, those of its group, and the end
    of the sprite list."""
    (first, first_size), (second, second_size) = free
    return {
        # Map the first or the second half. They keep all registers and flags.
        "setX": (WORK, lines("""setX:
            push af
            xor a
            jr s1
            setY:
            push af
            ld a,$01
            s1:
            ldh [SH],a
            ld [$4000],a
            pop af
            ret""")),
        # A pointer to a script, high byte in a: scripts are in the second half or, from the first half, in work RAM.
        "xlt": (SECOND + WORK, lines("""xlt:
            cp $40
            ret nc
            cp $20
            jr nc,.xy
            add a,$b0
            ret
            .xy:
            or $a0
            ret""")),
        "enter": (WORK, lines(f"""enter:
            call setY
            call i_{enter:04x}
            jp setX""")),
        # The interpreter calls code at d:l.
        "godo": (WORK, lines(f"""godo:
            ld a,d
            cp $40
            jr nc,.gx
            cp $20
            jr nc,.gy
            or $a0
            ld d,a
            .gx:
            call setX
            push de
            ret
            .gy:
            or $a0
            ld d,a
            push de
            ret
            back:
            call setY
            pop hl
            jp i_{loop:04x}""")),
        "vblank": (WORK, lines(f"""vblank:
            push af
            ldh a,[SH]
            push af
            xor a
            ldh [SH],a
            ld [$4000],a
            call ${vblank:04x}
            pop af
            ldh [SH],a
            ld [$4000],a
            pop af
            ret""")),
        # The game cleared all of work RAM.
        "clear": (WORK, lines(f"""clear:
            ld hl,${first:04x}
            ld bc,${first_size:04x}
            call ${clear:04x}
            ld hl,${second:04x}
            ld bc,${second_size:04x}
            jp ${clear:04x}""")),
        # Call hl in the color code's bank.
        "far3": (WORK, lines("""far3:
            ldh a,[SH]
            push af
            ld a,$03
            ldh [SH],a
            ld [$4000],a
            call jphl
            pop af
            ldh [SH],a
            ld [$4000],a
            ret
            jphl:
            jp hl""")),
        "h_set": (WORK, lines(f"""h_set:
            ld hl,${SET_LOADED:04x}
            jr hs
            h_part:
            ld hl,${PART_LOADED:04x}
            hs:
            call far3
            ld a,c
            ld hl,${copy:04x}
            ret""")),
        "h_on": (WORK, lines(f"""h_on:
            push hl
            ld hl,${SCREEN_ON:04x}
            call far3
            pop hl
            ldh a,[$ff40]
            or $80
            ret""")),
        "h_flush": (WORK, lines(f"""h_flush:
            ld hl,${FLUSH:04x}
            jp far3""")),
        "h_thin": (WORK, lines(f"""h_thin:
            push bc
            push de
            ld hl,${THIN:04x}
            call far3
            pop de
            pop bc
            ld h,$c0
            ldh a,[${cursor:04x}]
            ret""")),
        # A sprite tile whose table entry has bit 7 is drawn twice: first the same tile number in video bank 1, in the palette in
        # bits 4-6. The list ends at $9f, and when it is full the second sprites make room.
        # The game draws a figure darker with its second palette (attribute bit 4). A table entry with bit 3 has a copy of its tile in
        # those shades in video bank 1, for the palette in bits 4-6.
        "sprite": (WORK, lines(f"""sprite:
            ld a,[de]
            ld [hl],a
            ld c,a
            ld b,${colors >> 8:02x}
            ld a,[bc]
            ld b,a
            ldh a,[${attributes:04x}]
            ld c,a
            ldh a,[${tile_colors:04x}]
            xor c
            and $f0
            ld c,a
            bit 7,b
            jr z,sp1
            ld a,l
            cp $9b
            jr nc,sp1
            res 4,c
            inc l
            ld a,b
            swap a
            and $07
            or $08
            or c
            ld [hl+],a
            push de
            ld d,h
            ld a,l
            sub $04
            ld e,a
            ld a,[de]
            ld [hl+],a
            inc e
            ld a,[de]
            ld [hl+],a
            inc e
            ld a,[de]
            ld [hl],a
            pop de
            sp1:
            inc l
            ld a,b
            bit 3,b
            jr z,sp2
            bit 4,c
            jr z,sp2
            swap a
            and $07
            or $08
            jr sp3
            sp2:
            and $07
            sp3:
            or c
            ld [hl+],a
            ld a,l
            cp $a0
            ret nz
            push de
            ld hl,${FULL:04x}
            call far3
            pop de
            ret""")),
        "h_mode": (WORK, lines(f"""h_mode:
            ld [$c500],a
            ld hl,${MODE_STARTS:04x}
            jp far3""")),
    }


def patches(restart, bank_writes, set_loaded, part_loaded, screen_on, flush, thin, sprite, mode_starts):
    """Where the game calls the new code. restart: its start, which clears work RAM. bank_writes: where the sound code's start writes to
    $0004-$0007, which would switch cartridge RAM off."""
    return {
        restart: ["call clear"] + NOP * 6,
        restart + 12: ["ld bc,$0066"],
        **{bank_writes + at: NOP * 3 for at in (0, 5, 9, 14, 19)},
        set_loaded: ["call h_set", "nop"],
        part_loaded: ["call h_part", "nop"],
        screen_on: ["call h_on", "nop"],
        flush: ["call h_flush"],
        thin: ["call h_thin", "nop"],
        sprite: ["call sprite"] + NOP * 6,
        mode_starts: ["call h_mode"],
    }
