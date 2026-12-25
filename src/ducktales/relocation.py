"""DuckTales: how its fixed bank moves to cartridge RAM.

The game has little enough code that all of it is taken apart into assembler source with a label for each instruction, and laid out
again in three 8 KiB banks of cartridge RAM. All three are mapped at $A000:

  X  is mapped while the game's switchable banks and most of its own code run.
  Y  the interpreter of the figures' scripts, the text and graphics routines, and the color code that belongs to them.
  Z  the scripts themselves, which only one routine reads, and the code that saves the game.

All three begin with the same bytes (common.asm), so code there can change the bank that it runs from. A call from one bank to
another goes through a stub in that part."""
import codemap
from codemap import address
from ducktales.hooks import HOOKS, X_KEEPS, check
from sm83 import CALLS, JUMPS, SHORT_JUMPS, disassemble, is_rst
from tools import BANK, db, ranges, spans, word

# Code that nothing in the ROM gives away: other code reaches it through an address on the stack or in work RAM.
ENTRIES = list(ranges("""
    0b29 1011 1203 2206 7ac6 7af3 7b1a 7b6d 7c30 7c5f 7c87 7ca2 7d01 7d33 7d46 7d84 7dba 7dd0 7dff 7e12 7e6e 7e94 8026 8029 802c 802f
    8032 c02a c02d"""))
TABLE_RSTS = 0x00, 0x10

# "ld bc/de/hl" with an address of the fixed bank. Others in that range load a number, or a script, whose address stays the same.
POINTERS = set(ranges("""
    02a9 031c 0478 067a 06b1 074e 07b9 095e 09ec 0b05 0c69 0efc 1005 1196 1217 1240 139a 13bd 14b9 14cd 151e 154d 1566 159e 1750 1976
    1b07 1c8f 1c98 1caa 1cb3 1db9 1dc2 2061 209b 20b4 20cd 3328 3331 333a 33ea 351a 36c2 379a 38fa 3a3a 3ad5 3aef 3b7e 3bc9 3bfb 3c25
    7c0a 7c14 7cd5 7ce0 7e27 7e68"""))
POINTER_WORDS = {0x7C5B} | set(range(0x3C78, 0x3C9A, 2))        # the same in data

SCRIPTS = 0x2535, 0x31C1
# Where the parts of the fixed bank go. Some routines and numbers go to both banks, to save calls from one to the other.
SPANS = {"X": spans("0150-1a28 372e-375e 3765-37e8 37f7-3800 3929-397a"),
         "Y": spans("1a28-2535 0769-0789 31c1-3737 37e0-3ffe")}
OTHER = {"X": "Y", "Y": "X"}


class Relocation:
    """The assembler source of the fixed bank, and what changes in the banks that stay in ROM."""

    def __init__(self, rom):
        check(rom)
        self.rom = rom
        code = codemap.follow(rom, [*codemap.VECTORS, *ENTRIES], TABLE_RSTS)
        self.length, self.target, self.tables = code.length, code.target, code.tables
        self.table_words = {at: entry for table in code.tables.values() for at, entry in table}
        self.stubs = set()
        self.sections = {bank: self.source(bank) for bank in SPANS}
        self.changes = self.bank_changes()

    def label(self, target, bank, is_code=True):
        """What code of a bank calls the thing at an address of the fixed bank."""
        if any(start <= target < end for start, end in SPANS[bank]):
            return f"{bank}_{target:04x}"
        if not is_code:
            raise ValueError(f"${target:04x} is not in bank {bank}")
        self.stubs.add((OTHER[bank], target))
        return f"to{OTHER[bank]}_{target:04x}"

    def reference(self, at, bank):
        """The instruction or the word of data at an address as assembler source, if it holds an address of the fixed bank."""
        if at in self.table_words or at in POINTER_WORDS:
            target = self.table_words.get(at) or word(self.rom, at)
            return 2, f"dw {self.label(target, bank, at in self.table_words)}" if target < BANK else None
        size = self.length.get(at)
        target = word(self.rom, at + 1) if at in POINTERS else self.target.get(at, (0, BANK))[1]
        if not size or target >= BANK or is_rst(self.rom[at]):
            return size or 1, None
        text = disassemble(self.rom, at, address(at))[1].rsplit("$", 1)[0]
        return size, text + self.label(target, bank, self.rom[at] in CALLS | JUMPS | SHORT_JUMPS)

    def source(self, bank):
        """A bank's part of the game. Each instruction and each byte of data has a label."""
        lines = []
        for at, end in SPANS[bank]:
            while at < end:
                lines.append(f"{bank}_{at:04x}:")
                if at in HOOKS and not (bank == "X" and at in X_KEEPS):
                    length, text = HOOKS[at][1:]
                    lines += text.split(" / ")
                    at += length
                    continue
                size, text = self.reference(at, bank)
                lines.append(text or db(self.rom[at:at + size]).strip())
                at += size
        return "\n".join(lines) + "\n"

    def stub_source(self):
        """Common code that calls a routine of the other bank."""
        return "".join(f"to{bank}_{target:04x}:\n  call set{bank}\n  call {bank}_{target:04x}\n  jp set{OTHER[bank]}\n"
                       for bank, target in sorted(self.stubs))

    def bank_changes(self):
        """{ROM offset: instruction}. The switchable banks run with X mapped."""
        changes = {at: HOOKS[at][2] for at in HOOKS if at >= BANK}
        for at in sorted({*self.length, *POINTER_WORDS}):
            if at >= BANK and (text := self.reference(at, "X")[1]):
                changes[at] = text
        return changes
