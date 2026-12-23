"""Darkwing Duck: how its fixed bank moves to RAM. See relocate.py for the method."""
from codemap import Interpreter
from engine import hooks
from relocate import FIRST, SAME, WORK, Plan
from tools import ranges, spans

ROM_BANK = 0x18
COLORS = 0xDC00                                # the palette of each sprite tile, one page of work RAM

# Code that nothing in the ROM gives away: it is called through work RAM or by commands that look like data.
ENTRIES = list(ranges("""
    023f 0241 068e 0746 07ee 107b 113d 17ed 182f 1bcb 4000 424a 42ba 4361 c000 c003 c2ec c2f0 c2f4 c2f8 c2fc c300 c304 c30e c319
    c324 c330 c33d c349 c355 c37e c38c c398 c3a4 c3b0 c3cb c3d1 c3dd c3ea c3f6 c401 c419 c42b c42e c43b f9ba fab2 fc3f fd26 fd9b
    fdbc fdc4 ff2b 1399e 174d3 1756c 17584 17642 176d8 17f2b 1bafe 1bcf1 1bd9b 1bdbc 1bdc4 1bf2b 1f8cf 1f8da"""))

# Scripts that code starts, not another script or a table.
SCRIPTS = list(ranges("1be7 1d29 1e30 1e94 234b 2351 2357 235d 237f 2388 2391 239a 240c 17056 171b4 17719 1f698"))

# "ld bc/de/hl" with an address of the fixed bank. Others in that range load a number.
POINTERS = set(ranges("""
    0211 02bf 038a 0517 057e 0641 065d 0669 08df 0906 092b 093a 0949 09ad 09c0 0a51 0a65 0a8f 0c64 0d2e 0d50 0d9e 0e20 0e29 0e3c
    0e4f 0ed3 0ffb 1076 11db 17cc 17d0 1f5c 1fdc 2025 2d69 2e44 2fd3 13d10"""))

NOT_CODE = spans("fc72-fc73")

# What follows each command of the script language, by the address of the command's handler. See codemap.Interpreter.
OPERANDS = {at: kinds for kinds, handlers in {
    "": "1035 10bc 10c2 1152 115d 11c9 1268 1271 127a 1294 129d 12a6 12af 12b8 12c1 1301 1309 1311 1319 1392 13c2 13c7 13c9 13cc 13f3",
    "!": "102b 10a3 1121",
    "b": "1038 1140 1149 127d 1283 1289 12dc 12e0 12f5 12fb 1321 1334 133a 1349 134f 13b0 13b9",
    "b!": "107f",
    "bb": "13cf 13d8",
    "bbp": "10f5",
    "bbw": "112c",
    "bp": "103e 10c8 10cd",
    "bwd": "1363 13e3",
    "c": "1067 1070",
    "d": "1375 1395 13a2",
    "p": "108f 10dc 10e6 1118 13fb",
    "p!": "1086 10b1",
    "w": "12ca 12d3 1340",
    "wT!": "1103",
    "wd": "1382",
}.items() for at in ranges(handlers)}


def plan():
    code = hooks.stubs(vblank=0xA195, clear=0xA3F7, free=((0xC000, 0x0B00), (0xDD00, 0x02F0)), enter=0x0FE8, loop=0x0FF8, copy=0xA502,
                       colors=COLORS, attributes=0xFFCE, tile_colors=0xFFA4, cursor=0xFF9A)
    return Plan(
        rom_bank=ROM_BANK,
        rst=hooks.RSTS,
        second_half=0x2000,
        entries=ENTRIES,
        pointers=POINTERS,
        data=NOT_CODE,
        tables=[(0x0209, 2), (0x0877, 27), (0x0AB8, 4), (0x0BEB, 4), (0x0BF3, 28), (0x17DA, 9), (0x4CCB, 69), (0x0DE5, 2), (0x0DE9, 8),
                (0x0A98, 16), (0x0CF0, 7), (0x13D66, 4)],
        interpreter=Interpreter(0x0F52, OPERANDS, lowest_script=0x1B00),
        interpreter_code=(0x0F52, 0x140A),
        interpreter_shared=spans("102b-1035 1168-11a9"),
        interpreter_entry={0x0FE8: "enter"},
        handlers=(0x0F52, 75),
        script_starts=SCRIPTS,
        low_scripts=range(0x1BE7, 0x1F21),
        low_shift=0xB000,
        copied=spans("0f4c-0f52"),
        moved=[(0x0228, 0x0253, "w", WORK), (0x0346, 0x0355, "w", WORK), (0x05C7, 0x05F2, "x", FIRST + WORK)],
        data_first=[(0x2CD1, 0x2D11, ()), (0x2E4F, 0x2E70, ()), (0x1FE9, 0x2011, set(range(0x1FE9, 0x1FF3, 2))),
                    (0x2032, 0x204C, set(range(0x2032, 0x203A, 2)))],
        data_second=spans("11a9-11c9"),
        interpreter_edits={**hooks.interpreter_edits(start=0x0FFB, call=0x106E, after_pointer=(0x1042, 0x1089, 0x1092, 0x1113, 0x111B),
                                                     to_address=0x0FF8),
                           0x1140: [SAME, "add a,base"]},
        moved_edits={0x05D3: ["or base", SAME]},
        free_first=spans("0000-0150 0f52-102b 1035-1168 11a9-140a"),
        work=spans("cb00-cbe7 cf21-dc00"),
        patches=hooks.patches(restart=0x015A, bank_writes=0x07FB, set_loaded=0x0516, part_loaded=0x057D, screen_on=0x02E8, flush=0x01AC,
                              thin=0x181F, sprite=0x43FA, mode_starts=0x0839),
        code=code,
    )
