"""Build the collection from the four original ROMs.

    python3 src/build.py ROM ROM ROM ROM [-o OUTPUT]"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from tools import BANK, HERE, db, words
import cartridge
import codemap
import darkwing.colors
import darkwing.corrections
import darkwing.portraits
import darkwing.relocation
import ducktales.colors
import ducktales.relocation
import ducktales2.colors
import ducktales2.relocation
import talespin.colors
import talespin.levels
import talespin.relocation
from menu import hicolor, message, pictures
from relocate import HALF, Game
from rgbds import assemble
from sm83 import assemble_lines

BOOT = cartridge.START + 0x80                   # the color code's own start, behind start.asm
CODE_LIMIT = 0x400                              # the code in cartridge RAM is shorter than this
WORK = Path(tempfile.mkdtemp())


class ColorCode:
    """A color bank: the code for cartridge RAM, then the tables, then the start."""

    def __init__(self, name, sources, constants, tables, include=()):
        settings = constants | {"START": cartridge.START, "BOOT": BOOT}
        text = "".join(f"DEF {key} EQU {value}\n" for key, value in settings.items()) + tables
        text += "".join((HERE / source).read_text() for source in sources)
        image, self.symbols = assemble(WORK, name, text, pad="0x00", include=[HERE / folder for folder in ("engine", *include)])
        code = self.symbols["CODE_END"] % cartridge.CARTRIDGE_RAM
        if code > CODE_LIMIT:
            raise ValueError(f"{name}: the color code has {code} bytes")
        if self.symbols["T_END"] > cartridge.START:
            raise ValueError(f"{name}: the color tables do not fit")
        bank = bytearray(image[BANK:2 * BANK])
        bank[:code] = image[:code]
        self.bank = bytes(bank)


MENU_BANK, PICTURE_BANK = 4, 5                 # the title screen, and behind it the pictures in the menu's order
QUESTION_BANK = 0x40
PICTURES = "title", "ducktales", "ducktales2", "talespin", "darkwing"
COLOR_BANKS = {"ducktales2": 0x30, "darkwing": 0x31, "talespin": 0x32, "ducktales": 0x33}
IMAGE_BANKS = {"ducktales2": 0x28, "darkwing": 0x2A, "talespin": 0x2C, "ducktales": 0x2E}
SAVES = {"ducktales": (2, 0xBD), "ducktales2": (3, 0xBD), "talespin": (3, 0xBF), "darkwing": (3, 0xBE)}      # RAM bank and page
# The music of each title screen: the bank of the game's sound code, the routines that start it and that play a frame, and where to
# write which song number
MUSIC = {"ducktales": (0x02, 0x402F, 0x4029, 0xFFA9, 0x48), "ducktales2": (0x13, 0x4000, 0x4003, 0xFF8F, 1),
         "talespin": (0x25, 0x4000, 0x4003, 0xDFE0, 1), "darkwing": (0x1B, 0x4000, 0x4003, 0xFF8F, 1)}
COLOR_BANK_OFFSET = 0x1C                        # the loader finds a color bank at half the image bank's number plus this
ROM_BYTES = 0x200000
HEADER = b"DISNEY AFT", 0xC0, 0x1B, 6, 3        # for the Game Boy Color only; MBC5 with RAM and a battery, 2 MiB, 32 KiB
SHARED_ENGINE = "engine/color.asm", "start.asm"


def color_constants(name, relocation, game, status, **others):
    """What the color code needs to know about its game. status: the label of the handler that the status interrupt calls."""
    colors = relocation.COLORS
    return {"BANK_T": COLOR_BANKS[name], "OBT": colors, "VBL": game.labels["vblank"], "STATI": game.labels[status], **others}


def build_ducktales2(rom):
    game = Game(rom, ducktales2.relocation.plan())
    constants = color_constants(
        "ducktales2", ducktales2.relocation, game, "w_0246", CURSET=0xFF9A, LIST_END=0xFFA0, PCNT=0xC9FC, PSRC=0xC9FD, PDST=0xC9FE,
        MODE=0xC0A0, MODE_IN_LEVEL=3, PARTS_CHOOSE_SCENE=1)
    code = ColorCode("ducktales2", SHARED_ENGINE, constants, ducktales2.colors.tables(rom), include=["ducktales2"])
    return game, code, cartridge.ram_image(game, "vblank", "w_0246")


def build_darkwing(rom):
    game = Game(rom, darkwing.relocation.plan())
    darkwing.corrections.write(game.banks)
    darkwing.portraits.write_layout(game.banks)
    constants = color_constants(
        "darkwing", darkwing.relocation, game, "w_0228", CURSET=0xFF99, LIST_END=0xFF9A, PCNT=0xC99A, PSRC=0xC99B, PDST=0xC99C,
        MODE=0xC0A0, PORTRAIT_MODE=darkwing.portraits.MODE, PORTRAIT_TILES=darkwing.portraits.TILES, PORTRAIT_ATTRIBUTE=darkwing.portraits.ATTRIBUTE)
    code = ColorCode("darkwing", SHARED_ENGINE, constants, darkwing.colors.tables(rom), include=["darkwing"])
    return game, code, cartridge.ram_image(game, "vblank", "w_0228")


def build_talespin(rom):
    plan = talespin.relocation.plan(rom)
    game = Game(rom, plan)
    talespin.levels.write_rooms(game.banks, rom)
    constants = color_constants(
        "talespin", talespin.relocation, game, "w_0231", BGT=talespin.relocation.COLORS + 0x100, TIMER=game.labels["timer"],
        ROM_BANK=plan.rom_bank)
    code = ColorCode("talespin", ("talespin/color.asm", "start.asm"), constants, talespin.colors.tables(rom), include=["talespin"])
    return game, code, cartridge.ram_image(game, "vblank", "w_0231", "timer")


def build_ducktales(rom):
    game = ducktales.relocation.Relocation(rom)
    (WORK / "x.asm").write_text(game.sections["X"])
    (WORK / "y.asm").write_text(game.sections["Y"])
    (WORK / "stubs.asm").write_text(game.stub_source())
    start, end = ducktales.relocation.SCRIPTS
    (WORK / "scripts.asm").write_text(db(rom[start:end]))
    settings = {"BANK_T": COLOR_BANKS["ducktales"], "START": cartridge.START, "BOOT": BOOT, "SCRIPTS": start}
    source = "".join(f"DEF {key} EQU {value}\n" for key, value in settings.items()) + ducktales.colors.tables(rom)
    source += "".join((HERE / name).read_text() for name in ("ducktales/color.asm", "start.asm"))
    image, symbols = assemble(WORK, "ducktales", source, pad="0xd3", include=[HERE / "engine", HERE / "ducktales"])
    common = symbols["COMMON_END"] - symbols["COMMON"]
    colors, first, second = (bytearray(image[bank * BANK:(bank + 1) * BANK]) for bank in (1, 2, 3))
    colors[:common] = second[:common] = first[:common]
    banks = bytearray(rom)
    for at, text in game.changes.items():
        code = assemble_lines(text.split(" / "), codemap.address(at), symbols)
        banks[at:at + len(code)] = code
    ram = first[:HALF] + second[:HALF]
    # The work RAM part cannot be empty. The game clears all of it when it starts.
    return banks, bytes(colors), cartridge.loader_banks(ram, 0xC000, b"\0", bytes(cartridge.HIGH_RAM_BYTES), 1, symbols["X_0150"])


RELOCATED = {"ducktales2": build_ducktales2, "darkwing": build_darkwing, "talespin": build_talespin}


def menu_bank(launch, first_game):
    """launch: the loader's address. first_game: the DuckTales ROM."""
    games = PICTURES[1:]
    drivers = [bytes([bank]) + words(others[:3]) + bytes(others[3:]) for bank, *others in (MUSIC[name] for name in games)]
    lists = {"IMAGE_LIST": bytes(IMAGE_BANKS[name] for name in games), "SAVE_LIST": bytes(part for name in games for part in SAVES[name]),
             "DRIVER_LIST": b"".join(drivers)}
    constants = {"GAMESTART": launch, "PIX": PICTURE_BANK, "ASK": QUESTION_BANK, "MOVING": hicolor.MOVING, "GAMES": len(games)}
    constants |= {name: BANK + place for name, place in pictures.TITLE.items()}
    text = "".join(f"DEF {key} EQU {value}\n" for key, value in constants.items())
    text += "".join(f'DEF {key} EQUS "{",".join(map(str, data))}"\n' for key, data in lists.items())
    text += (HERE / "menu/menu.asm").read_text() + message.tables(first_game)
    return assemble(WORK, "menu", text, pad="0x00")[0][BANK:2 * BANK].ljust(BANK, b"\0")


def build(roms):
    """The collection. roms: {name: the original ROM}"""
    result = bytearray(b"\xff" * ROM_BYTES)

    def put(bank, data):
        at = bank * BANK
        if set(result[at:at + len(data)]) != {0xFF}:
            raise ValueError(f"bank ${bank:02x} is taken")
        result[at:at + len(data)] = data

    def put_image(name, image):
        for number, data in enumerate(image, IMAGE_BANKS[name]):
            put(number, data)

    banks, colors, image = build_ducktales(roms["ducktales"])
    fixed, labels = cartridge.fixed_bank(MENU_BANK, COLOR_BANK_OFFSET, banks[0x104:0x134])
    put(0, fixed)
    put(1, banks[BANK:])
    put(COLOR_BANKS["ducktales"], colors)
    put_image("ducktales", image)
    for name, builder in RELOCATED.items():
        game, code, image = builder(roms[name])
        put(game.plan.rom_bank, game.banks[BANK:2 * BANK])
        put(game.plan.rom_bank + 1, game.banks[BANK:])
        put_image(name, image)
        put(COLOR_BANKS[name], code.bank)
    put(talespin.relocation.ORIGINAL_BANK, roms["talespin"][:BANK])
    put(MENU_BANK, menu_bank(labels["launch"], roms["ducktales"]))
    put(PICTURE_BANK, pictures.title_bank())
    for number, name in enumerate(PICTURES[1:], 1):
        picture = pictures.read_picture(name)
        put(PICTURE_BANK + number, pictures.bank(picture))
        for place, (lines, marked) in enumerate(pictures.QUESTIONS, QUESTION_BANK + len(pictures.QUESTIONS) * (number - 1)):
            put(place, pictures.bank(pictures.question(picture, number, lines, marked)))
    cartridge.write_header(result, *HEADER)
    return bytes(result)


def collection():
    """What docs/collection.js says about the collection and its games"""
    text = (HERE.parent / "docs/collection.js").read_text()
    return json.loads(text[text.index("= {") + 2:text.rindex(";")])


def read_roms(paths):
    """{name: the ROM}, whatever the order of the files"""
    games = {game["sha256"]: game for game in collection()["games"] if game.get("system") != "NES"}
    roms = {}
    for path in paths:
        data = Path(path).read_bytes()
        game = games.get(hashlib.sha256(data).hexdigest())
        if not game:
            sys.exit(f"{path} is not the original ROM of one of the games")
        roms[game["id"]] = data
    if missing := [game["name"] for game in games.values() if game["id"] not in roms]:
        sys.exit(f"missing: {', '.join(missing)}")
    return roms


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roms", nargs="+", type=Path, metavar="ROM", help="the four original ROMs, in any order")
    parser.add_argument("-o", "--output", type=Path, default=Path("four-games.gbc"))
    args = parser.parse_args()
    rom = build(read_roms(args.roms))
    args.output.write_bytes(rom)
    print(f"{args.output}: md5 {hashlib.md5(rom).hexdigest()}")


if __name__ == "__main__":
    main()
