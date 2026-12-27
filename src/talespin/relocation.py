"""TaleSpin: how its fixed bank moves to RAM. See relocate.py for the method.

Its code all fits in the first half, so the second half holds data only, which the code reads from a copy in work RAM."""
import codemap
from relocate import FIRST, SAME, WORK, Plan
from tools import BANK, lines, ranges, spans, word

# The cartridge also has the game's fixed bank as it was, in the bank `original`. The levels are maps of numbered pages. Near a map's
# edge the game reads the number of a page that does not exist, takes its address from past the end of the table and finds the tiles, and
# what is solid, anywhere in memory. It depends on what that is: many objects go away only when they hit something. So it finds what it
# would find on its own cartridge: the fixed bank, $ff where that cartridge has no RAM, and 0 in work RAM that the game leaves alone.
ZERO_BYTE, FF_BYTE = 0x0038, 0x01B5
# The palette of each sprite tile, one page of work RAM, then of each background tile. The game's lists of objects start at $c14b and
# have no limit. They are known to reach $c434.
COLORS = 0xC600

# Code that nothing in the ROM gives away: it is called through work RAM or by commands that look like data.
ENTRIES = list(ranges("""
    034e 0358 0368 08f7 090f 0921 0971 097d 0986 098c 09bf 0a87 0a93 0a9d 0aa6 0adb 0afc 0b03 0b0d 0b19 0b25 0b2f 0b39 0b45 0b4c
    0b52 0b60 0b9b 0ba4 0bad 0bb5 0bbd 0bc5 0bcd 0bd6 0bdf 0be7 0c01 0c05 0c38 3454 3907 392b 3953 39e2 3a86 3b1d 4047 40a9 4115
    418a 41d7 425a 42eb 4543 4747 475a 4801 4862 4879 48a2 48c3 48d0 4995 49ab 49c3 49db 49f3 4a0b 4a4d 4a5a 4a6a 4a80 4ab0
    4abb 4ad0 4ad8 4ae3 4afc 4afe 4b09 4b48 4b87 4bed 4c00 4c5e 4c7b 4c88 4cb3 4ce6 4cf3 4d40 4dab 4e0b 4f6e 4f93 4fb8 4fdd 5002
    5027 5039 504c 5112 5127 515d 518b 51a6 521e 534b 5362 55cf 55dc 55f1 5683 5fee 60b3 60e6 6104 610f 6128 612f 613c 6143 6162
    6186 618d 61a6 61b4 61c9 61dd 61fd 6204 6240 6247 6271 6284 628b 62a4 62c7 62d7 62e8 62ef 6305 630c 6322 6329 633d 6342 6352
    6359 63a0 63c2 63d6 63db 63e2 6414 6456 6469 648e 64a5 64e2 64f8 6501 6517 6536 6554 6571 6582 6589 65b2 65b9 65c6 65ee 65f5
    661e 6625 663f 6654 6659 666d 6677 667e 6694 669b 66ae 66c2 66ff 670e 672f 6736 674c 6756 675d 676a 6791 67b4 67c1 67c8 67de
    67e7 67f7 67fe 6826 6841 685d 6895 68ab 68cc 68f9 6944 6956 6970 6987 6a16 6a1d 6a29 6a30 6a4e 6a5d 6a8e 6b8b 6b9f 6bab 6bbf
    6bc5 6bd7 6bf6 6c20 6c4d 6cab 6cd6 6d01 6d30 6d6d 6d82 6d9e 6db5 6dd2 6df3 6e0b 6e1d 6e32 6e50 6e61 6e81 6e91 6ea3 6ebb 6ecd
    6edd 6efb 6f0a 6f28 6f42 6f52 6f5b 6f62 6f73 6fbb 6fcd 6fe7 701d 7025 7033 706b 70bf 70c9 70d0 70d7 70f9 713b 713d 7196 719d
    71b3 71c8 71f5 7211 721c 723b 724e 725a 7298 72b2 72f0 72fd 730d 7325 734d 7359 7363 7374 738c 7393 73a6 73b3 73c5 73d8 73e8
    7420 742d 7438 7526 75fa 7628 762f 76ea 76f4 76ff 7709 771e 7736 7787 77a4 77b3 77cd 77da 7828 78a9 7988 7990 7997 79e1 79f5
    7b9b 7ba9 7bc9 7bf9 7cb6 7d0f 7d71 7d85 14000 14003 14365 1436b 14371 143a3 143ad 143c1 143ca 143d1 14400 14409 1441d 1443b
    14445 1452f 14536 14542 1456f"""))

# "ld bc/de/hl" with an address of the fixed bank. Others in that range load a number.
POINTERS = set(ranges("""
    01a2 01b0 0449 05eb 0958 09ba 3cb2 3cf9 3d3b 3de9 3df4 3e5b 3e6b 3ec6 3ed1 3f8b 4007 4010 4019 4078 4081 4093 40dc 40e5
    4153 415c 41ac 41b5 41c7 41f9 4202 4211 4293 42a5 45fb 4635 4a8a 4a93 4a9c 4aa5 4ac3 4af1 4b0d 4be5 4bf8 4e04 4e35 4e41 4e51
    4e62 4e6e 4e7a 4e86 4e96 50b1 50c4 50d6 50e8 50f9 510a 5148 74bb 7576 7685"""))

NOT_CODE = spans("""
    0020-0028 0030-0040 11c3-11d0 11de-11eb 450b-4535 4b6f-4b71 4c6d-4c6e 52fb-5312 534d-534e 53fd-5414 630b-630c 6328-6329 6375-6376
    63fe-63ff 6524-6526 65d5-65d6 6641-6642 669a-669b 66b7-66b8 6786-6788 680a-680b 6a97-6a98 6ce5-6ce6 6ced-6cee 6ea4-6ea6
    6ecf-6ed0 6efc-6efe 6f7e-6f7f 714d-7154 7161-7168 71b9-71bb 73af-73b0 73b2-73b3 75d0-75d7 75de-75e5 764a-765b 7665-767a
    76a1-76c0""")

# What follows each command of the script language. See codemap.follow_commands.
OPERANDS = ["p!", "b", "b", "b", "bb", "ww", "www", "wb", "b", "b", "rwb", "rwb", "rwb", "rwb", "rw", "rw", "rw", "g", "c", "o", "dbc", "db",
            "b", "bc", "wwwww", "wq", "wq", "h", "h", "r!"]
SCRIPT_TABLES = (0x36FD, 215), (0x4D2B, 10), (0x683E, 12)
SCRIPTS = list(ranges("""24a5 24bc 24cd 24e2 24f7 2511 252f 2555 2570 259c 25bd 25de 2600 261a 262b 2635 263f 2649 2664 267f 2684 26cb
    26de 26e5 26f4 2703 2712 3322 33e9 33f3"""))

# The levels: a record of 11 bytes, then 14 bytes for each part. (address, parts)
LEVELS = (0x13E7, 3), (0x141C, 4), (0x145F, 4), (0x14A2, 4), (0x14E5, 2), (0x150C, 1), (0x13CE, 1)
RECORD, PART = 11, 14

# The game copies few bytes with an rst that DuckTales has other uses for. Calls of these take its place: {name: bytes}.
COPIES = {"cp10": 10, "cp11": 11, "cp9": 9, "cp159": 0x9F, "cp57": 0x39, "cp5": 5, "cp4": 4, "cp8": 8, "cp7": 7}

# "ldh a,[state]", "rst $08" and jumps to code that does that
STATE_JUMPS = [bytes.fromhex(code) for code in ("f092cf", "c38674", "c38d74", "c39774")]


def state_tables(rom):
    """The tables of handlers, one for each state of an object: {address: its handlers}. Code loads one into hl and goes to rst $08."""
    tables = {}
    for at in range(0x4000, 0x7FF8):
        table, after = word(rom, at + 1), rom[at + 3:at + 6]
        if rom[at] != 0x21 or not 0x4000 <= table < 0x8000 or not (after[0] == 0xCF or after in STATE_JUMPS):
            continue
        handlers, end = [], 0x8000
        while table + 2 * len(handlers) < end and 0x4000 <= word(rom, table + 2 * len(handlers)) < 0x8000:
            handlers.append(word(rom, table + 2 * len(handlers)))
            if handlers[-1] > table:
                end = min(end, handlers[-1])
        tables[table] = handlers
    return tables


def plan(rom, rom_bank, original):
    script_words = {at + 2 * number for at, length in SCRIPT_TABLES for number in range(length)}
    pointers = codemap.follow_commands(rom, [*(word(rom, at) for at in script_words), *SCRIPTS], OPERANDS)
    level_words = [at + RECORD + PART * part + field for at, parts in LEVELS for part in range(parts) for field in (2, 4)]
    level_words += [at + 7 for at, _ in LEVELS]
    states = state_tables(rom)
    tables = [(at, at + 2 * len(handlers)) for at, handlers in states.items()]
    entries = [at for at in ENTRIES if not any(start <= at < end for start, end in tables)]
    entries += [handler for handlers in states.values() for handler in handlers]
    return Plan(
        rom_bank=rom_bank, rst={0x08: 0x08}, second_half=0x4000, entries=entries, pointers=POINTERS, data=NOT_CODE + tables,
        tables=[(0x13C0, 7), (0x3663, 77), (0x0A3A, 30), *SCRIPT_TABLES, *((at, 1) for at in level_words)],
        script_words=script_words,
        script_pointers={at: found for at, found in pointers.items() if found[0] in "cphod" and 0x40 <= found[1] < 0x4000},
        mirrored=(0x3400, 0x4000, 0x9C00),
        data_first=[(start, end, ()) for start, end in spans("23ad-24a5 1cd2-2029 2029-21f4 21f4-2296 2296-23ad")],
        moved=[(0x0231, 0x0248, "w", WORK), (0x02C7, 0x02CE, "x", FIRST + WORK), (0x0A2D, 0x0A3A, "x", WORK)],
        moved_edits=MOVED_EDITS, replaced=REPLACED, patches=PATCHES, code=code(original - rom_bank),
        free_first=spans("0000-0150 1cd2-2000"), work=spans("c800-cd00 dc04-dd00"),
        # The game jumps to $dc01 at its start.
        work_bytes={0xDC01: 0xC3, 0xDC02: 0x01, 0xDC03: 0x40})


MOVED_EDITS = {
    0x02CA: ["push af", "add a,base", SAME, "pop af"],
    # Read a byte of a script at de, which is in the second half if it is not in ROM.
    0x0A34: lines("""cp $a0
        jr c,.rom
        ld a,$01
        ldh [SH],a
        ld [$4000],a
        ld a,[de]
        push af
        xor a
        ldh [SH],a
        ld [$4000],a
        pop af
        jr .got
        .rom:
        ld a,[de]
        .got:"""),
}

REPLACED = {
    0x01A8: (0x01AB, ["call cp10"]), 0x01B6: (0x01B9, ["call cp11"]), 0x0200: (0x0203, ["call cp9"]), 0x0426: (0x0429, ["call cp159"]),
    0x044F: (0x0452, ["call cp57"]), 0x070A: (0x070E, ["call cp32", "nop"]), 0x077A: (0x077D, ["call cp5"]),
    0x0790: (0x0794, ["call cp0", "nop"]), 0x0B15: (0x0B18, ["call cp4"]), 0x0B21: (0x0B24, ["call cp8"]),
    0x0B2B: (0x0B2E, ["call cp4"]), 0x0B35: (0x0B38, ["call cp4"]), 0x0B41: (0x0B44, ["call cp7"]), 0x0C05: (0x0C09, ["jp an3", "nop"]),
    0x4256: (0x4259, ["call an1"]), 0x4605: (0x4609, ["call cp11", "nop"]), 0x4990: (0x4993, ["jp an2"]),
    0x0C99: (0x0CA7, ["ld a,[$cd5b]", "ld e,a", "ld a,[$cd5c]", "ld d,a", "ld a,[$cd9c]", "call page_de"]),
    0x0E9A: (0x0E9D, ["call page_hl"]), 0x1040: (0x1043, ["call page_de"]), 0x114F: (0x1152, ["call page_table"]),
    0x5D59: (0x5D5D, ["call cp8b", "nop"]), 0x74C2: (0x74C5, ["call cp4"]), 0x768C: (0x768F, ["call cp4"]),
}

PATCHES = {
    0x060E: ["jp putc"],
    0x1282: ["call h_start"],
    0x13BB: ["jp h_done"],
    0x0853: ["call h_set"],
    0x120B: ["call h_stream"],
    0x03F7: ["call h_on"],
    0x0D61: ["call sprite"] + ["nop"] * 5,
}


def call_color(entry):
    """Call the color code, which is in cartridge RAM bank 3."""
    return f"""ldh a,[SH]
        push af
        ld a,$03
        ldh [SH],a
        ld [$4000],a
        call ${entry:04x}
        pop af
        ldh [SH],a
        ld [$4000],a"""


FIRST_HALF = """xor a
        ldh [SH],a
        ld [$4000],a"""


def code(original):
    """original: the number of the bank with the fixed bank as it was, counted like the game's own banks"""
    either = FIRST + WORK
    result = {
        "an3": (either, ["an3:", "call $aa7c", "jp $ae2e"]),
        "copy": (either, lines("""copy:
            ld a,[hl+]
            ld [de],a
            inc de
            dec c
            jr nz,copy
            ret""")),
        "an1": (either, ["an1:", "ldh [$ff96],a", "jp $ae2e"]),
        "an2": (either, ["an2:", "ld h,[hl]", "ld l,a", "jp $ae2e"]),
    }
    result |= {name: (either, [f"{name}:", f"ld c,${count:02x}", "jp copy"]) for name, count in COPIES.items()}
    result |= {
        "cp8b": (either, ["cp8b:", "ld bc,$0008", "jp copy"]),
        "cp32": (either, ["cp32:", "ld bc,$0020", "jp copy"]),
        "cp0": (either, ["cp0:", "ld de,$c107", "jp copy"]),
        # Map bank a and leave hl at the byte it stands for on the original cartridge.
        "page_hl": (either, lines(f"""page_hl:
            push af
            ld a,h
            cp $40
            jr c,.fixed
            cp $a0
            jr c,.there
            cp $c0
            jr c,.no_ram
            cp ${COLORS >> 8:02x}
            jr c,.there
            sub $cd
            cp $03
            jr c,.there
            ld hl,${BANK + ZERO_BYTE:04x}
            jr .copy
            .no_ram:
            ld hl,${BANK + FF_BYTE:04x}
            jr .copy
            .fixed:
            set 6,h
            .copy:
            pop af
            ld a,${original:02x}
            jp x_02c7
            .there:
            pop af
            jp x_02c7""")),
        "page_de": (either, lines("""page_de:
            push hl
            ld h,d
            ld l,e
            call page_hl
            ld d,h
            ld e,l
            pop hl
            ret""")),
        "page_table": (either, lines(f"""page_table:
            ld a,${original:02x}
            call x_02c7
            ld hl,${BANK + 0x1176:04x}
            ret""")),
        "vblank": (WORK, lines(f"""vblank:
            push af
            push bc
            push de
            push hl
            {call_color(FLUSH)}
            pop hl
            pop de
            pop bc
            ldh a,[SH]
            push af
            {FIRST_HALF}
            call $a1d4
            pop af
            ldh [SH],a
            ld [$4000],a
            pop af
            ret""")),
        "timer": (WORK, lines(f"""timer:
            push af
            ldh a,[SH]
            push af
            {FIRST_HALF}
            call $a248
            pop af
            ldh [SH],a
            ld [$4000],a
            pop af
            ret""")),
        # Write tile a to hl, and its palette if hl is in a map.
        "putc": (WORK, lines(f"""putc:
            ld b,a
            .l:
            ldh a,[$41]
            and $02
            jr nz,.l
            ld [hl],b
            ldh a,[$41]
            and $02
            jr nz,.l
            ld a,h
            cp $98
            jr nc,.map
            xor a
            ret
            .map:
            push de
            ld d,${(COLORS >> 8) + 1:02x}
            ld e,b
            ld a,[de]
            ld e,a
            ld a,$01
            ldh [$4f],a
            .m:
            ldh a,[$41]
            and $02
            jr nz,.m
            ld [hl],e
            ldh a,[$41]
            and $02
            jr nz,.m
            xor a
            ldh [$4f],a
            pop de
            ret""")),
        "h_set": (WORK, lines(f"""h_set:
            push hl
            push de
            push bc
            call $a85b
            pop bc
            pop de
            pop hl
            {call_color(SET_LOADED)}
            ret""")),
        # In flight the next part's set comes in a few tiles a frame. hl = where it starts plus 2, bc = its size in bytes.
        # The game keeps where it goes at $ff9f.
        "h_stream": (WORK, lines(f"""h_stream:
            ld a,l
            ldh [$9d],a
            push hl
            push bc
            ldh a,[$9f]
            ld e,a
            ldh a,[$a0]
            ld d,a
            {call_color(SET_STREAMED)}
            pop bc
            pop hl
            ret""")),
        "h_on": (WORK, lines(f"""h_on:
            push hl
            push de
            push bc
            {call_color(SCREEN_ON)}
            pop bc
            pop de
            pop hl
            ld a,[hl]
            ldh [$40],a
            ret""")),
        # Palette 7 follows the second object shade register: the title's text blinks with it.
        "sprite": (WORK, lines(f"""sprite:
            ld a,[$c0ff]
            xor [hl]
            inc hl
            and $f0
            ld b,a
            push hl
            ld hl,$c105
            ld l,[hl]
            ld h,${COLORS >> 8:02x}
            bit 4,b
            jr z,.n
            ld a,l
            cp $8e
            jr z,.n
            ld a,$07
            jr .j
            .n:
            ld a,[hl]
            .j:
            or b
            pop hl
            ld [$c106],a
            ret""")),
        # A save skips the title.
        "h_start": (WORK, lines(f"""h_start:
            {call_color(GAME_STARTS)}
            dec b
            jr z,.on
            jp $dbac
            .on:
            pop hl
            jp $b28b""")),
        "h_done": (WORK, lines(f"""h_done:
            {call_color(LEVEL_DONE)}
            ret""")),
    }
    return result


# The color code's entries, from color.asm
SET_LOADED, SCREEN_ON, FLUSH, GAME_STARTS, LEVEL_DONE, SET_STREAMED = range(0xA000, 0xA012, 3)
