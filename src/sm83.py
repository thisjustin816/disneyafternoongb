"""The Game Boy's instructions as text, both ways. relocate.py takes code apart and puts it together again line by line, so both
directions share one spelling, which is RGBDS's: ld a,[hl+]. Numbers are $hex, or decimal in the assembler."""
import re

REGISTERS = "b", "c", "d", "e", "h", "l", "[hl]", "a"
PAIRS, STACK_PAIRS = ("bc", "de", "hl", "sp"), ("bc", "de", "hl", "af")
CONDITIONS = "nz", "z", "nc", "c"
ARITHMETIC = "add a,", "adc a,", "sub ", "sbc a,", "and ", "xor ", "or ", "cp "
SHIFTS = "rlc", "rrc", "rl", "rr", "sla", "sra", "swap", "srl"

CALLS = {0xCD, 0xC4, 0xCC, 0xD4, 0xDC}
JUMPS = {0xC3, 0xC2, 0xCA, 0xD2, 0xDA}
SHORT_JUMPS = {0x18, 0x20, 0x28, 0x30, 0x38}
ENDS = {0xC3, 0x18, 0xC9, 0xD9, 0xE9}                 # nothing runs on past these
LOADS_WORD = {0x01, 0x11, 0x21}


def is_rst(opcode):
    return opcode & 0xC7 == 0xC7


def signed(value):
    return value - 256 if value > 127 else value


def disassemble(data, at, pc):
    """The length and the text of the instruction at offset `at`, which runs at address pc."""
    opcode = data[at]
    byte = data[at + 1] if at + 1 < len(data) else 0
    word = byte | (data[at + 2] << 8 if at + 2 < len(data) else 0)
    group, y, z = opcode >> 6, opcode >> 3 & 7, opcode & 7
    pair, odd = y >> 1, y & 1
    if opcode == 0xCB:
        name = ("", "bit", "res", "set")[byte >> 6]
        bit = byte >> 3 & 7
        return 2, f"{name} {bit},{REGISTERS[byte & 7]}" if name else f"{SHIFTS[bit]} {REGISTERS[byte & 7]}"
    if group == 1:
        return 1, "halt" if opcode == 0x76 else f"ld {REGISTERS[y]},{REGISTERS[z]}"
    if group == 2:
        return 1, ARITHMETIC[y] + REGISTERS[z]
    if group == 0:
        if z == 0:
            if y == 1:
                return 3, f"ld [${word:04x}],sp"
            if y in (0, 2):
                return (1, "nop") if y == 0 else (2, "stop")
            condition = "" if y == 3 else CONDITIONS[y - 4] + ","
            return 2, f"jr {condition}${pc + 2 + signed(byte) & 0xFFFF:04x}"
        if z == 1:
            return (1, f"add hl,{PAIRS[pair]}") if odd else (3, f"ld {PAIRS[pair]},${word:04x}")
        if z == 2:
            return 1, ("ld [bc],a", "ld a,[bc]", "ld [de],a", "ld a,[de]", "ld [hl+],a", "ld a,[hl+]", "ld [hl-],a", "ld a,[hl-]")[y]
        if z == 3:
            return 1, ("dec " if odd else "inc ") + PAIRS[pair]
        if z in (4, 5):
            return 1, ("inc ", "dec ")[z - 4] + REGISTERS[y]
        if z == 6:
            return 2, f"ld {REGISTERS[y]},${byte:02x}"
        return 1, ("rlca", "rrca", "rla", "rra", "daa", "cpl", "scf", "ccf")[y]
    if z == 0:
        if y < 4:
            return 1, f"ret {CONDITIONS[y]}"
        return 2, (f"ldh [$ff{byte:02x}],a", f"add sp,{signed(byte)}", f"ldh a,[$ff{byte:02x}]", f"ld hl,sp+{signed(byte)}")[y - 4]
    if z == 1:
        return 1, ("ret", "reti", "jp hl", "ld sp,hl")[pair] if odd else f"pop {STACK_PAIRS[pair]}"
    if z == 2:
        if y < 4:
            return 3, f"jp {CONDITIONS[y]},${word:04x}"
        return ((1, "ld [$ff00+c],a"), (3, f"ld [${word:04x}],a"), (1, "ld a,[$ff00+c]"), (3, f"ld a,[${word:04x}]"))[y - 4]
    unknown = 1, f"db ${opcode:02x}"
    if z == 3:
        return {0: (3, f"jp ${word:04x}"), 6: (1, "di"), 7: (1, "ei")}.get(y, unknown)
    if z == 4:
        return (3, f"call {CONDITIONS[y]},${word:04x}") if y < 4 else unknown
    if z == 5:
        if odd:
            return (3, f"call ${word:04x}") if y == 1 else unknown
        return 1, f"push {STACK_PAIRS[pair]}"
    if z == 6:
        return 2, f"{ARITHMETIC[y]}${byte:02x}"
    return 1, f"rst ${y * 8:02x}"


def _patterns():
    """Whole lines and their bytes, then patterns for the instructions that end in a number: (pattern, opcode, kind)."""
    whole, patterns = {"stop": bytes([0x10, 0])}, []
    for opcode in range(256):
        length, text = disassemble(bytes([opcode, 0x34, 0x12]), 0, 0)
        if opcode in (0xCB, 0x10) or text.startswith("db"):
            continue
        if length == 1:
            whole.setdefault(text, bytes([opcode]))
            continue
        kind = "relative" if opcode in SHORT_JUMPS else "word" if length == 3 else "byte"
        number = re.sub(r"\$ff34|\$[0-9a-f]+|52", "@", text)
        patterns.append((re.compile(re.escape(number).replace("@", "(.+)") + "$"), opcode, kind))
    whole |= {disassemble(bytes([0xCB, second]), 0, 0)[1]: bytes([0xCB, second]) for second in range(256)}
    # The longest pattern that fits is the right one: "jr nz,(.+)" before "jr (.+)".
    return whole, sorted(patterns, key=lambda one: -len(one[0].pattern))


WHOLE, PATTERNS = _patterns()


def value(text, labels):
    """A number, a label, label+number, hi(...) or lo(...)."""
    text = text.strip()
    if half := re.match(r"^(hi|lo)\((.+)\)$", text):
        whole = value(half[2], labels)
        return whole >> 8 if half[1] == "hi" else whole & 0xFF
    if text.startswith("$"):
        return int(text[1:], 16)
    if re.match(r"^-?\d+$", text):
        return int(text)
    if text not in labels and (moved := re.match(r"^(.+?)([+-]\d+)$", text)):
        return value(moved[1], labels) + int(moved[2])
    return labels[text]


def assemble_line(text, pc=0, labels=None):
    """The bytes of one instruction, db or dw. Without labels only their number is right."""
    text = text.strip()
    if text in WHOLE:
        return WHOLE[text]
    if text[:3] in ("db ", "dw "):
        size = 1 if text[1] == "b" else 2
        numbers = [0 if labels is None else value(part, labels) for part in text[3:].split(",")]
        return b"".join((number & (1 << 8 * size) - 1).to_bytes(size, "little") for number in numbers)
    for pattern, opcode, kind in PATTERNS:
        if found := pattern.match(text):
            break
    else:
        raise SyntaxError(text)
    if labels is None:
        return bytes([opcode]) + bytes(2 if kind == "word" else 1)
    number = value(found[1], labels)
    if kind == "word":
        return bytes([opcode, number & 0xFF, number >> 8])
    if kind == "relative":
        number -= pc + 2
        if not -128 <= number < 128:
            raise ValueError(f"too far: {text}")
    return bytes([opcode, number & 0xFF])


def size(lines):
    return sum(len(assemble_line(line)) for line in lines if not line.endswith(":"))


def add_labels(lines, pc, labels):
    """Record the address of each line that ends in a colon."""
    for line in lines:
        if line.endswith(":"):
            if line[:-1] in labels:
                raise KeyError(f"{line} is there twice")
            labels[line[:-1]] = pc
        else:
            pc += len(assemble_line(line))


def assemble_lines(lines, pc, labels):
    code = b""
    for line in lines:
        if not line.endswith(":"):
            code += assemble_line(line, pc + len(code), labels)
    return code
