"""Move a game's fixed 16 KiB of ROM into RAM, so that several games can share a cartridge whose own bank 0 belongs to DuckTales.

A game's fixed ROM goes to the two 8 KiB banks of cartridge RAM that are its own, both at $A000: the first half in one, the second
half in the other. Code can see one half at a time, so each piece of code of the second half does one of two things:

  resident  It stays there, if everything that it and its callers need is in that half or in work RAM.
  moved     It is copied to where the first half can see it: gaps in the first half, or work RAM that the game does not use.

The script interpreter that DuckTales 2 and Darkwing Duck share moves to the second half, because the scripts are there.
Every address in the code, in the jump tables and in the pointer tables is changed to match."""
from dataclasses import dataclass, field

import codemap
from codemap import address
from sm83 import CALLS, ENDS, JUMPS, SHORT_JUMPS, add_labels, assemble_lines, disassemble, is_rst, size, value
from tools import BANK, word

HALF = BANK // 2
CARTRIDGE_RAM = 0xA000
SHOWN = 0xFFF9                      # high RAM no game uses: which half is mapped
SLOTS, SLOT_BYTES = 0x14, 9         # three jumps for the interrupt vectors, at the same place in both halves
TRAP = 0xD3                         # fills what nothing may use any more: the processor stops at it
FIRST, SECOND, WORK = "XYW"         # the first half, the second half and work RAM, also what is mapped when code runs


def ram(at):
    """Where an address of the fixed bank is while its half is mapped."""
    return CARTRIDGE_RAM | at % HALF


def within(at, spans):
    return any(span[0] <= at < span[1] for span in spans)


@dataclass
class Plan:
    """What differs from game to game. All addresses are the original ROM's. A span is (start, end)."""
    rom_bank: int                                           # where the game's banks start on the new cartridge
    rst: dict                                               # the rst that each of the game's becomes
    second_half: int                                        # the first address that counts as the second half
    entries: list                                           # code that nothing in the ROM points at
    pointers: set                                           # ld instructions whose number is an address of the fixed bank
    tables: list                                            # (address, length) of tables with such addresses
    free_first: list                                        # spans of the first half that become free
    work: list                                              # spans of work RAM that the game does not use
    data: list = field(default_factory=list)                # spans that look like code but are not
    interpreter: codemap.Interpreter = None                 # the script language, its code and the scripts nothing points at
    interpreter_code: tuple = (0, 0)
    interpreter_shared: list = field(default_factory=list)  # spans in it that the first half needs too
    interpreter_entry: dict = field(default_factory=dict)   # address: label of the stub that enters it
    handlers: tuple = None                                  # (address, length) of the table of command handlers
    script_starts: list = field(default_factory=list)
    script_pointers: dict = field(default_factory=dict)     # {address: (kind, target)} if the scripts do not move
    script_words: set = field(default_factory=set)          # entries of the tables that point at scripts
    low_scripts: range = range(0)                           # scripts in the first half: they move to work RAM
    low_shift: int = 0
    copied: list = field(default_factory=list)              # spans of code to copy to the second half
    moved: list = field(default_factory=list)               # (start, end, label letter, pools): code of the first half to move
    data_first: list = field(default_factory=list)          # (start, end, addresses of pointers): data for the first half
    data_second: list = field(default_factory=list)         # spans of data for the second half
    mirrored: tuple = None                                  # (start, end, shift): data that is also in work RAM
    interpreter_edits: dict = field(default_factory=dict)   # {address: lines}, SAME stands for the original instruction
    moved_edits: dict = field(default_factory=dict)
    replaced: dict = field(default_factory=dict)            # {start: (end, lines)}: the same length
    patches: dict = field(default_factory=dict)             # {address: lines}, written over the result
    code: dict = field(default_factory=dict)                # {name: (pools, lines)}: new code
    work_bytes: dict = field(default_factory=dict)          # {address: byte}
    start: int = 0x150


SAME = "(same)"


class Game:
    """A relocated game: `first`, `second` and `work_image` are what goes into RAM, `banks` its ROM and `labels` the addresses."""

    def __init__(self, rom, plan):
        self.rom, self.plan = rom, plan
        self.map_code()
        self.table_words = [at + 2 * number for at, length in plan.tables for number in range(length)]
        self.split_second_half()
        self.build()

    # What the game's code refers to

    def map_code(self):
        plan, rom = self.plan, self.rom
        entries, table_rsts = [*codemap.VECTORS, *plan.entries], ()
        self.script_calls = set()
        if plan.interpreter:
            starts = plan.script_starts + [target for at, length in plan.tables if at >= BANK for number in range(length)
                                           if 0x100 <= (target := word(rom, at + 2 * number)) < 2 * BANK]
            pointers = plan.interpreter.follow(rom, starts).pointers
            called = [(at, target) for at, (kind, target) in pointers.items() if kind == "c"]
            entries += [target if target < BANK else at // BANK * BANK + target % BANK for at, target in called if 0x40 <= target < 2 * BANK]
            entries += plan.interpreter.operands
            self.script_calls = {target for _, target in called if plan.second_half <= target < BANK}
            table_rsts = 0,
        code = codemap.follow(rom, entries, table_rsts, plan.data, plan.tables)
        self.length, self.target, self.jump_tables = code.length, code.target, code.tables
        self.bank_loads = {at for at in self.length if rom[at] == 0x3E and
                           (rom[at + 2:at + 7] == b"\xe0\x98\xea\0\x20" or rom[at + 2:at + 5] == b"\xea\0\x20")}

    def operand(self, at):
        return word(self.rom, at + 1)

    def end(self, at):
        """The end of an instruction, with the jump table behind it."""
        return at + self.length[at] + 2 * len(self.jump_tables.get(at, ()))

    def references(self, code):
        """(is data, target) for each address of the fixed bank in the code."""
        for at in code:
            if at in self.plan.pointers:
                yield True, self.operand(at)
            elif at in self.target and not is_rst(self.rom[at]):
                yield False, self.target[at][1]
            elif at in self.jump_tables:
                yield from ((False, target) for _, target in self.jump_tables[at])

    def pieces(self, start, end):
        """The code of a span in pieces that a short jump or running on holds together."""
        runs = []
        for at in sorted(at for at in self.length if start <= at < end):
            last = runs[-1][-1] if runs else None
            if last is None or self.rom[last] in ENDS or last in self.jump_tables or self.end(last) != at:
                runs.append([])
            runs[-1].append(at)
        run_of = {at: number for number, run in enumerate(runs) for at in run}
        group = list(range(len(runs)))
        for number, run in enumerate(runs):
            for at in run:
                if self.rom[at] in SHORT_JUMPS and self.target[at][1] in run_of:
                    low, high = sorted((group[number], group[run_of[self.target[at][1]]]))
                    # Pieces between the two join them. Groups are spans of runs, so the lowest number names a group.
                    low = min(group[low:high + 1])
                    joined = set(group[low:high + 1])
                    group = [low if one in joined else one for one in group]
        joined = {}
        for number, run in zip(group, runs):
            joined.setdefault(number, []).extend(run)
        return list(joined.values())

    # Which pieces of the second half stay there

    def split_second_half(self):
        plan = self.plan
        pieces = self.pieces(plan.second_half, BANK)
        piece_of = {at: number for number, piece in enumerate(pieces) for at in piece}
        copied = [*plan.copied, *plan.interpreter_shared]
        outside = [at for at in self.length if at not in piece_of and
                   (not within(at, [plan.interpreter_code]) or within(at, plan.interpreter_shared))]
        targets = [target for data, target in self.references(outside) if not data] + [word(self.rom, at) for at in self.table_words]
        needed = {piece_of[target] for target in targets if target in piece_of}

        def can_stay(piece, staying):
            for data, target in self.references(pieces[piece]):
                if data:
                    if target < plan.second_half and target not in plan.low_scripts:
                        return False
                elif target >= BANK or not (piece_of[target] in staying if target in piece_of else within(target, copied)):
                    return False
            return True

        while True:
            staying = set(range(len(pieces))) - needed
            while leaving := {piece for piece in staying if not can_stay(piece, staying)}:
                staying -= leaving
            more = needed | {piece_of[target] for piece in range(len(pieces)) if piece not in staying
                             for data, target in self.references(pieces[piece])
                             if not data and target in piece_of and piece_of[target] != piece}
            if more == needed:
                break
            needed = more
        self.resident = {at for piece in staying for at in pieces[piece]}
        self.moved_pieces = [piece for number, piece in enumerate(pieces) if number not in staying]
        self.moved = {at for piece in self.moved_pieces for at in piece}

    def spans(self, piece):
        """What a piece covers: data can lie between its parts."""
        spans = []
        for at in piece:
            if spans and spans[-1][1] == at:
                spans[-1][1] = self.end(at)
            else:
                spans.append([at, self.end(at)])
        return spans

    # Where things are after the move. Each returns assembler text.

    def from_first(self, target):
        """Where code finds the code at `target` while the first half is mapped."""
        plan = self.plan
        if target >= BANK:
            return f"${target:04x}"
        if target in self.moved:
            return f"m_{target:04x}"
        for start, end, letter, _ in plan.moved:
            if start <= target < end:
                return f"{letter}_{target:04x}"
        if within(target, [plan.interpreter_code]) and not within(target, plan.interpreter_shared):
            return plan.interpreter_entry[target]
        if plan.mirrored and within(target, [plan.mirrored]):
            return f"${target + plan.mirrored[2]:04x}"
        return f"${ram(target):04x}"

    def from_second(self, target, call=False):
        """The same while the second half is mapped. A stub in work RAM changes halves if it has to."""
        plan = self.plan
        if within(target, [plan.interpreter_code]):
            return f"i_{target:04x}"
        if within(target, [*plan.copied, *plan.interpreter_shared]):
            return f"y_{target:04x}"
        if target in self.resident:
            return f"${ram(target):04x}"
        name, there = f"{'xc' if call else 'xj'}_{target:04x}", self.from_first(target)
        self.stubs[name] = ["call setX", f"call {there}", "jp setY"] if call else ["call setX", f"jp {there}"]
        return name

    def data_at(self, target, mapped):
        """Where the data at `target` is. mapped: FIRST, SECOND, or None for a pointer to a script, which stays where it is."""
        plan = self.plan
        if mapped == FIRST:
            for start, end, _ in plan.data_first:
                if start <= target < end:
                    return f"d_{start:04x}+{target - start}"
        if mapped == SECOND:
            for start, end in plan.data_second:
                if start <= target < end:
                    return f"dy_{start:04x}+{target - start}"
        if mapped and plan.mirrored and within(target, [plan.mirrored]):
            return f"${target + plan.mirrored[2]:04x}"
        return f"${target + plan.low_shift if target in plan.low_scripts else ram(target):04x}"

    # The new code

    def lines(self, code, mapped, letter, edits=()):
        """A copy of the code as assembler lines, with a label for each instruction."""
        rom, plan, inside, lines = self.rom, self.plan, set(code), []

        def place(target, call=False):
            if target in inside:
                return f"{letter}_{target:04x}"
            return self.from_first(target) if mapped == FIRST else self.from_second(target, call)

        for at in code:
            lines.append(f"{letter}_{at:04x}:")
            data = bytearray(rom[at:at + self.length[at]])
            text = disassemble(rom, at, address(at))[1]
            if at in edits:
                same = "db " + ",".join(f"${byte:02x}" for byte in data)
                lines += [line.replace(SAME, same) for line in edits[at]]
            elif is_rst(data[0]):
                lines.append(f"rst ${plan.rst[data[0] & 0x38]:02x}")
                lines += [f"dw {place(target)}" for _, target in self.jump_tables.get(at, ())]
            elif at in self.target:
                opcode, target = self.target[at]
                if target not in inside:
                    text = text.replace("jr", "jp")
                lines.append(text.rsplit("$", 1)[0] + place(target, opcode in CALLS))
            elif at in plan.pointers:
                target = self.operand(at)
                lines.append(text.replace(f"${target:04x}", self.data_at(target, mapped)))
            else:
                if at in self.bank_loads:
                    data[1] += plan.rom_bank
                lines.append("db " + ",".join(f"${byte:02x}" for byte in data))
        last = code[-1]
        if rom[last] not in ENDS and last not in self.jump_tables and last not in edits:
            lines.append(f"jp {place(last + self.length[last])}")
        return lines

    def new_code(self):
        """{name: (pools, lines)}. pools: where the code can go, the preferred place first."""
        plan, rom, blocks = self.plan, self.rom, {}
        start, end = plan.interpreter_code
        for piece in self.pieces(start, end):
            blocks[f"i_{piece[0]:04x}"] = SECOND + WORK, self.lines(sorted(piece), SECOND, "i", plan.interpreter_edits)
        if plan.handlers:
            at, length = plan.handlers
            blocks["ops"] = SECOND + WORK, ["ops:"] + [f"dw i_{word(rom, at + 2 * number):04x}" for number in range(length)]
        for start, end in plan.copied:
            code = [at for at in sorted(self.length) if start <= at < end]
            blocks[f"y_{start:04x}"] = SECOND + WORK, self.lines(code, SECOND, "y")
        for piece in self.moved_pieces:
            blocks[f"m_{min(piece):04x}"] = FIRST + WORK, self.lines(sorted(piece), FIRST, "m", plan.moved_edits)
        for start, end, letter, pools in plan.moved:
            code = [at for at in sorted(self.length) if start <= at < end]
            blocks[f"{letter}_{start:04x}"] = pools, self.lines(code, FIRST, letter, plan.moved_edits)
        for start, end, pointers in plan.data_first:
            lines, at = [f"d_{start:04x}:"], start
            while at < end:
                lines.append(f"dw {self.data_at(word(rom, at), FIRST)}" if at in pointers else f"db ${rom[at]:02x}")
                at += 2 if at in pointers else 1
            blocks[f"d_{start:04x}"] = FIRST + WORK, lines
        for start, end in plan.data_second:
            blocks[f"dy_{start:04x}"] = SECOND + WORK, [f"dy_{start:04x}:", "db " + ",".join(f"${byte:02x}" for byte in rom[start:end])]
        blocks |= plan.code
        for target in sorted(self.script_calls & self.moved):
            blocks[f"s_{target:04x}"] = WORK, [f"s_{target:04x}:", "call setX", f"jp m_{target:04x}"]
        blocks |= {name: (WORK, [f"{name}:", *lines]) for name, lines in self.stubs.items()}
        return blocks

    def room(self):
        """The free spans: {pool: [(address, size)]}."""
        second = []
        for piece in self.moved_pieces:
            for start, end in self.spans(sorted(piece)):
                # Scripts still call moved code where it was. A jump goes there.
                for target in sorted(at for at in self.script_calls if start <= at < end and at in self.moved):
                    second.append((start, target))
                    start = target + 3
                second.append((start, end))
        free = {WORK: [(start, end - start) for start, end in self.plan.work]}
        for pool, spans in ((FIRST, self.plan.free_first), (SECOND, second)):
            joined = []
            for start, end in sorted(span for span in spans if span[1] > span[0]):
                if joined and joined[-1][1] == start:
                    joined[-1][1] = end
                else:
                    joined.append([start, end])
            free[pool] = []
            for start, end in joined:
                if pool == SECOND:
                    if start < HALF:
                        continue                # it lies in both halves: the little that it leaves is not used
                    start, end = start - HALF, end - HALF
                if start < SLOTS + SLOT_BYTES and end > SLOTS:
                    parts = (start, SLOTS), (SLOTS + SLOT_BYTES, end)
                else:
                    parts = (start, end),
                free[pool] += [(ram(first), last - first) for first, last in parts if last > first]
        return free

    def place(self, blocks):
        """Give each block an address: first those with one place to go, then large ones first, each in the smallest gap that fits."""
        free, self.labels, places = self.room(), {"SH": SHOWN, "base": self.plan.rom_bank}, {}
        for name, (pools, lines) in sorted(blocks.items(), key=lambda block: (len(block[1][0]), -size(block[1][1]))):
            length = size(lines)
            for pool in pools:
                if gaps := [(gap, at) for at, gap in free[pool] if gap >= length]:
                    break
            else:
                raise MemoryError(f"no room for {name}, {length} bytes")
            gap, at = min(gaps)
            free[pool].remove((at, gap))
            if gap > length:
                free[pool].append((at + length, gap - length))
            places[name] = pool, at
            add_labels(lines, at, self.labels)
        return places

    # The images

    def build(self):
        plan, rom, self.stubs = self.plan, self.rom, {}
        blocks = self.new_code()
        places = self.place(blocks)
        self.first, self.second, self.banks = bytearray(rom[:HALF]), bytearray(rom[HALF:BANK]), bytearray(rom)
        self.work_image = {at + plan.low_shift: rom[at] for at in plan.low_scripts}
        if plan.mirrored:
            start, end, shift = plan.mirrored
            self.work_image |= {at + shift: rom[at] for at in range(start, end)}
        replaced = [(start, end) for start, (end, _) in plan.replaced.items()]
        for start, (end, lines) in plan.replaced.items():
            code = assemble_lines(lines, address(start), self.labels)
            if len(code) != end - start:
                raise ValueError(f"${start:04x}: {len(code)} bytes instead of {end - start}")
            self.poke(start, code)
        self.fix_code(replaced)
        self.fix_pointers()
        self.fill_gaps()
        for name, (_, lines) in blocks.items():
            pool, at = places[name]
            code = assemble_lines(lines, at, self.labels)
            if pool == WORK:
                self.work_image |= dict(enumerate(code, at))
            else:
                half = self.first if pool == FIRST else self.second
                half[at - CARTRIDGE_RAM:at - CARTRIDGE_RAM + len(code)] = code
        for at, lines in plan.patches.items():
            self.poke(at, assemble_lines(lines, address(at), self.labels))
        self.work_image |= plan.work_bytes

    def poke(self, at, data, mirror=True):
        """Change what is at an original address. mirror: change data that is also in work RAM there instead."""
        mirrored = self.plan.mirrored
        if mirror and mirrored and within(at, [mirrored]):
            self.work_image |= dict(enumerate(data, at + mirrored[2]))
        elif at < HALF:
            self.first[at:at + len(data)] = data
        elif at < BANK:
            self.second[at - HALF:at - HALF + len(data)] = data
        else:
            self.banks[at:at + len(data)] = data

    def poke_word(self, at, text, mirror=True):
        self.poke(at, value(text, self.labels).to_bytes(2, "little"), mirror)

    def is_gone(self, at):
        """Is this code only elsewhere now?"""
        plan = self.plan
        return (at in self.moved or within(at, plan.moved)
                or within(at, [plan.interpreter_code]) and not within(at, plan.interpreter_shared))

    def fix_code(self, replaced):
        """The addresses in code that stays where it is."""
        rom, plan = self.rom, self.plan
        for at in sorted(self.length):
            if self.is_gone(at) or within(at, replaced):
                continue
            mapped = SECOND if at in self.resident else FIRST
            find = self.from_second if mapped == SECOND else self.from_first
            opcode = rom[at]
            if opcode in CALLS or opcode in JUMPS:
                self.poke_word(at + 1, find(self.target[at][1]))
            elif opcode in SHORT_JUMPS:
                if self.is_gone(self.target[at][1]):
                    raise ValueError(f"${at:04x} jumps into moved code")
            elif is_rst(opcode) and opcode & 0x38 in plan.rst:
                self.poke(at, bytes([0xC7 | plan.rst[opcode & 0x38]]))
                for entry, target in self.jump_tables.get(at, ()):
                    self.poke_word(entry, find(target))
            elif at in plan.pointers:
                self.poke_word(at + 1, self.data_at(self.operand(at), mapped))
            elif at in self.bank_loads:
                self.poke(at + 1, bytes([rom[at + 1] + plan.rom_bank]))
            after = at + self.length[at]
            if opcode not in ENDS and at not in self.jump_tables and after < BANK and self.is_gone(after):
                raise ValueError(f"${at:04x} runs into moved code")

    def fix_pointers(self):
        """The addresses in scripts and tables."""
        plan = self.plan
        for at, (kind, target) in plan.script_pointers.items():
            self.poke_word(at, self.from_first(target) if kind == "c" else self.data_at(target, None if kind == "p" else FIRST), mirror=False)
        for at in self.table_words:
            target = word(self.rom, at)
            if target >= BANK:
                continue
            if target in self.moved or within(target, plan.moved) or target in plan.interpreter_entry:
                self.poke_word(at, self.from_first(target))
            else:
                mapped = None if at in plan.script_words else SECOND if HALF <= at < BANK else FIRST
                self.poke_word(at, self.data_at(target, mapped))

    def fill_gaps(self):
        for piece in self.moved_pieces:
            for start, end in self.spans(sorted(piece)):
                second = max(start, HALF)
                self.second[second - HALF:end - HALF] = bytes([TRAP]) * (end - second)
                if start < HALF:
                    self.first[start:HALF] = bytes([TRAP]) * (HALF - start)
        for start, end in self.plan.free_first:
            self.first[start:end] = bytes([TRAP]) * (end - start)
        for target in self.script_calls & self.moved:
            self.poke(target, assemble_lines([f"jp s_{target:04x}"], ram(target), self.labels))
