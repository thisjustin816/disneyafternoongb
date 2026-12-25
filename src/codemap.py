"""Find a game's code: follow it from known entries, and follow the scripts that the game's interpreter runs.

The entries, script starts and pointers that nothing in the ROM gives away are listed in each game's relocation.py. They come from
playing the originals in an emulator that records what the processor does, and from reading what that play did not reach."""
from collections import deque
from dataclasses import dataclass, field

from sm83 import CALLS, ENDS, JUMPS, SHORT_JUMPS, disassemble, is_rst, signed
from tools import BANK, offset, word

VECTORS = 0x40, 0x48, 0x50, 0x58, 0x60, 0x100


def address(at):
    """The CPU address of a ROM offset."""
    return at if at < BANK else BANK + at % BANK


@dataclass
class Code:
    """Everything here is by ROM offset."""
    length: dict = field(default_factory=dict)      # of each instruction
    target: dict = field(default_factory=dict)      # (opcode, address) of each call, jump and rst
    tables: dict = field(default_factory=dict)      # [(offset, address)] of the jump table after an rst


def follow(rom, entries, table_rsts=(), data=(), lengths=()):
    """The code that runs from the entries. table_rsts: each rst whose caller is followed by a table of addresses to jump to.
    lengths: how many entries a table has, by its address, where that does not follow from the first routine's address.
    data: spans that are not code, although something seems to lead there."""
    code = Code()
    known_data = {at for start, end in data for at in range(start, end)}
    waiting = deque(((entry // BANK or 1), address(entry)) for entry in entries)
    while waiting:
        bank, pc = waiting.popleft()
        while pc < 2 * BANK and (at := offset(bank, pc)) not in code.length and at not in known_data:
            opcode = rom[at]
            size, text = disassemble(rom, at, pc)
            if text.startswith("db"):
                break
            code.length[at] = size
            target = None
            if opcode in CALLS or opcode in JUMPS:
                target = word(rom, at + 1)
            elif opcode in SHORT_JUMPS:
                target = pc + 2 + signed(rom[at + 1])
            elif is_rst(opcode):
                target = opcode & 0x38
            if target is not None:
                code.target[at] = opcode, target
                if target < BANK or pc >= BANK and target < 2 * BANK:
                    waiting.append((bank, target))
            if is_rst(opcode) and target in table_rsts:
                code.tables[at] = table = jump_table(rom, bank, pc, dict(lengths).get(at + 1, 128))
                waiting += [(bank, entry) for _, entry in table if entry < BANK or pc >= BANK]
                break
            if opcode in ENDS:
                break
            pc += size
    return code


def jump_table(rom, bank, pc, length):
    """The table after an rst ends where the first routine it points at begins."""
    entries, at, end = [], pc + 1, 2 * BANK
    while at < end and len(entries) < length:
        entry = word(rom, offset(bank, at))
        if not 0x40 <= entry < 2 * BANK:
            break
        if (entry < BANK) == (pc < BANK) and entry > pc:
            end = min(end, entry)
        entries.append((offset(bank, at), entry))
        at += 2
    return entries


@dataclass
class Scripts:
    length: dict = field(default_factory=dict)      # of each command
    pointers: dict = field(default_factory=dict)    # operand's offset: (kind, address)


class Interpreter:
    """The commands of the script language that DuckTales 2 and Darkwing Duck share.

    handlers: the address of their table. operands: what follows a command, by the address of its handler. A letter each: b a byte, w a word, p a script, c code, d data,
    T a table of scripts. A final ! means that the script does not go on."""

    def __init__(self, handlers, operands, lowest_script):
        self.handlers, self.operands, self.lowest_script = handlers, operands, lowest_script

    def commands(self, rom):
        found = []
        while (handler := word(rom, self.handlers + 2 * len(found))) in self.operands:
            found.append(self.operands[handler])
        return found

    def follow(self, rom, starts):
        commands, scripts, waiting = self.commands(rom), Scripts(), list(starts)
        while waiting:
            at = waiting.pop()
            bank = at // BANK
            while at not in scripts.length:
                number = rom[at] & 0x7F
                if number >= len(commands):
                    break
                operands, end = commands[number], at + 1
                for kind in operands.rstrip("!"):
                    if kind == "b":
                        end += 1
                    elif kind == "T":
                        end = self.script_table(rom, at, end, scripts, waiting)
                    else:
                        target = word(rom, end)
                        scripts.pointers[end] = kind, target
                        if kind == "p" and (target < BANK or bank and target < 2 * BANK):
                            waiting.append(offset(bank, target))
                        end += 2
                scripts.length[at] = end - at
                if operands.endswith("!"):
                    break
                at = end
        return scripts

    def script_table(self, rom, start, at, scripts, waiting):
        first = at
        limit = len(rom)
        while at < limit and at < first + 128 and self.lowest_script <= (target := word(rom, at)) < 2 * BANK:
            script = offset(start // BANK, target)
            scripts.pointers[at] = "p", target
            waiting.append(script)
            if script > start:
                limit = min(limit, script)
            at += 2
        return at


def follow_commands(rom, starts, operands):
    """TaleSpin's scripts. Operands as above, and: r a script by its distance, g h o q other pointers. Commands from $80 have two
    optional words. Returns only the pointers."""
    waiting, seen, pointers = list(starts), set(), {}
    while waiting:
        at = waiting.pop()
        while at not in seen:
            seen.add(at)
            command = rom[at]
            kinds = "d" * (command >> 6 & 1) + "c" * (command >> 5 & 1) if command & 0x80 else operands[command]
            at += 1
            for kind in kinds.rstrip("!"):
                if kind in "br":
                    if kind == "r":
                        waiting.append(at + 1 + signed(rom[at]))
                    at += 1
                    continue
                target = word(rom, at)
                pointers[at] = kind, target
                if kind == "p" and target < 2 * BANK:
                    waiting.append(offset(at // BANK, target))
                at += 2
            if kinds.endswith("!"):
                break
    return pointers
