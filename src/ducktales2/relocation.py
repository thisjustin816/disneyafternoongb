"""DuckTales 2: how its fixed bank moves to RAM. See relocate.py for the method."""
from codemap import Interpreter
from engine import hooks
from relocate import FIRST, SAME, WORK, Plan
from tools import ranges, spans

ROM_BANK = 0x10
COLORS = 0xCB00                                # the palette of each sprite tile, one page of work RAM

# Code that nothing in the ROM gives away: it is called through work RAM or by commands that look like data.
ENTRIES = list(ranges("""
    080f 130f 1346 1353 135d 1367 1371 137b 1385 15d7 168e 4ba1 4ba7 4bc0 4bc6 4bcc 4eb2 c000 c003 c34c c350 c354 c358 c35c c360
    c364 c36e c379 c384 c390 c39d c3a9 c3b5 c3de c3ec c3f8 c404 c410 c42b c431 c43d c44a c456 c46b c476 c48e c4a0 c4a3 c4b0 f402
    13a77 13baa 13be7 13bfb 13c1d 13c25 13c54 14846 14852 1485a 14865 148c5 1507d 150fe 15dc4 15e60 15e7a 15ea2 15ee4 15eec
    15f15 15f3e 15f4b 15f58 15f65 15f72 15f7f 15f85 15f93 15fa0 161d1 161fd 16205 16215 16267 16283 1629a 162b1 162c6 16634
    1ba0c"""))

# Scripts that code starts, not another script or a table.
SCRIPTS = list(ranges("219d 21e1 25b5 25bb 25ce 25fd 2610 2623 2636 2649 2ccc 2e75 3563 14761 147fe 14a1c 14dad 16468 16c01"))

# "ld bc/de/hl" with an address of the fixed bank. Others in that range load a number.
POINTERS = set(ranges("""
    02fb 03ca 05a4 060d 06d3 06ee 072f 0748 0754 0a4c 0a59 0adf 0bbf 0c26 0d72 0e17 0e26 0e34 0f08 11ed 129f 12e4 12e8 155c 15d2
    1cf6 1d96 1daa 2517 254c 256e 25a9 28b8 2d5e 2da4 2dda 2dfa 2edd 2f01 2f3e 2f58 2f68 2fa0 3191 31a5 354e 355b 35b2 35c5 35de
    35f1 39e0 3a80 3b4f 3c79 3de0 4557 fddc fdf2 fdfd ff20 13c79 17245"""))

NOT_CODE = spans("c216-c23b 15f4d-15f4e 15f76-15f77 1624e-1624f")

# What follows each command of the script language, by the address of the command's handler. See codemap.Interpreter.
OPERANDS = {at: kinds for kinds, handlers in {
    "": "1591 1618 161e 169a 16a5 16f1 16fa 171a 1723 172c 1735 173e 1747 1787 178f 1797 179f 1814 1898",
    "!": "158c 15ff",
    "b": "1594 1691 1703 1709 170f 1762 1766 177b 1781 17b0 181a 1823",
    "b!": "15db",
    "bb": "1874 187d",
    "bbp": "1651",
    "bbw": "167d",
    "bbwd": "17f3",
    "bp": "159a 1624 1629",
    "bw": "184a 1857",
    "bwd": "17c4 1864 1888",
    "c": "15c3 15cc",
    "d": "17d6 1807",
    "dw": "182c 183b",
    "p": "15eb 1638 1642 1674 18a0",
    "p!": "15e2 160d",
    "w": "1750 1759 17a7 18af",
    "wT!": "165f",
    "wd": "17e3",
}.items() for at in ranges(handlers)}


def plan():
    code = hooks.stubs(vblank=0xA18A, clear=0xA437, free=((0xC000, 0x0B00), (0xD500, 0x0AF0)), enter=0x1545, loop=0x1559, copy=0xA585,
                       colors=COLORS, attributes=0xFFD1, tile_colors=0xFFAA, cursor=0xFFA0)
    return Plan(
        rom_bank=ROM_BANK,
        rst=hooks.RSTS,
        second_half=0x1FE5,
        entries=ENTRIES,
        pointers=POINTERS,
        data=NOT_CODE,
        tables=[(0x094A, 16), (0x0FF5, 3), (0x1017, 3), (0x101D, 7), (0x1047, 5), (0x1065, 7), (0x1207, 6), (0x1213, 15), (0x12F2, 14),
                (0x5D4E, 128), (0x2FBC, 7), (0x3020, 7), (0x454A, 5), (0x4570, 5)],
        interpreter=Interpreter(0x14AF, OPERANDS, lowest_script=0x2000),
        interpreter_code=(0x14AF, 0x18CA),
        interpreter_shared=spans("158c-1591 16b0-16f1"),
        interpreter_entry={0x1545: "enter"},
        handlers=(0x14AF, 75),
        script_starts=SCRIPTS,
        low_scripts=range(0x1F87, 0x1FA0),
        low_shift=0xB000,
        copied=spans("14a9-14af 1fa0-1fb1"),
        moved=[(0x0246, 0x029D, "w", WORK), (0x0382, 0x0391, "w", WORK), (0x0656, 0x0681, "x", FIRST + WORK),
               (0x108F, 0x109B, "x", FIRST + WORK)],
        data_first=[(0x2E3E, 0x2E44, ()), (0x3B68, 0x3B70, ()),
                    (0x2FAE, 0x3060, {*range(0x2FBC, 0x2FCA, 2), *range(0x3020, 0x302E, 2)})],
        interpreter_edits=hooks.interpreter_edits(start=0x155C, call=0x15CA, after_pointer=(0x159E, 0x15E5, 0x15EE, 0x166F, 0x1677),
                                                  to_address=0x1559),
        moved_edits={0x0662: ["or base", SAME], 0x1095: ["add a,base", SAME]},
        free_first=spans("0000-0150 14af-158c 1591-16b0 16f1-18ca"),
        work=spans("cc00-cf87 cfa0-d500"),
        patches=hooks.patches(restart=0x015A, bank_writes=0x08C1, set_loaded=0x05A3, part_loaded=0x060C, screen_on=0x0324, flush=0x01A1,
                              thin=0x1336, sprite=0x4F3C, mode_starts=0x08FF),
        code=code,
    )
