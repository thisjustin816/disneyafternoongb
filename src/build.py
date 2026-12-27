"""Build the collection from the four original ROMs, or one game by itself from its original ROM.

    python3 src/build.py ROM ROM ROM ROM [-o OUTPUT]
    python3 src/build.py ROM [-o OUTPUT] [--patch PATCH]"""
import argparse
import hashlib
import json
import sys
import tempfile
from collections import namedtuple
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
from bps import make_bps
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
GAME_BANKS = {"ducktales": 0x00, "ducktales2": 0x10, "darkwing": 0x18, "talespin": 0x20}
COLOR_BANKS = {"ducktales2": 0x30, "darkwing": 0x31, "talespin": 0x32, "ducktales": 0x33}
IMAGE_BANKS = {"ducktales2": 0x28, "darkwing": 0x2A, "talespin": 0x2C, "ducktales": 0x2E}
ORIGINAL_BANK = 0x5F                            # TaleSpin's fixed bank as it was
SAVES = {"ducktales": (2, 0xBD), "ducktales2": (3, 0xBD), "talespin": (3, 0xBF), "darkwing": (3, 0xBE)}      # RAM bank and page
# The music of each title screen: the bank of the game's sound code, the routines that start it and that play a frame, and where to
# write which song number
MUSIC = {"ducktales": (0x02, 0x402F, 0x4029, 0xFFA9, 0x48), "ducktales2": (0x13, 0x4000, 0x4003, 0xFF8F, 1),
         "talespin": (0x25, 0x4000, 0x4003, 0xDFE0, 1), "darkwing": (0x1B, 0x4000, 0x4003, 0xFF8F, 1)}
COLOR_BANK_OFFSET = 0x1C                        # the loader finds a color bank at half the image bank's number plus this
ROM_BYTES = 0x200000
HEADER = b"DISNEY AFT", 0xC0, 0x1B, 6, 3        # for the Game Boy Color only; MBC5 with RAM and a battery, 2 MiB, 32 KiB
# Where the parts of a game go: its own banks, its color code, its RAM image in two banks, and for TaleSpin its
# fixed bank as it was
Places = namedtuple("Places", "game color image original")
# A game by itself: the questions are behind the menu's bank, and DuckTales has its own banks in front of it. For each: the title and the
# size in the header
SINGLE_PLACES = Places(0x10, 0x0A, 0x0C, 0x0B)
SINGLES = {"ducktales": (b"DUCK TALES", 3), "ducktales2": (b"DUCK TALES 2", 4), "talespin": (b"TALE SPIN", 4),
           "darkwing": (b"DARK WING DUCK", 4)}
SHARED_ENGINE = "engine/color.asm", "start.asm"


def color_constants(color_bank, relocation, game, status, **others):
    """What the color code needs to know about its game. status: the label of the handler that the status interrupt calls."""
    colors = relocation.COLORS
    return {"BANK_T": color_bank, "OBT": colors, "VBL": game.labels["vblank"], "STATI": game.labels[status], **others}


# A game's builder returns its banks, which begin with its fixed bank, its color bank, and its RAM image in two banks.
def build_ducktales2(rom, places):
    game = Game(rom, ducktales2.relocation.plan(places.game))
    constants = color_constants(
        places.color, ducktales2.relocation, game, "w_0246", CURSET=0xFF9A, LIST_END=0xFFA0, PCNT=0xC9FC, PSRC=0xC9FD, PDST=0xC9FE,
        MODE=0xC0A0, MODE_IN_LEVEL=3, PARTS_CHOOSE_SCENE=1)
    code = ColorCode("ducktales2", SHARED_ENGINE, constants, ducktales2.colors.tables(rom), include=["ducktales2"])
    return game.banks, code.bank, cartridge.ram_image(game, "vblank", "w_0246")


def build_darkwing(rom, places):
    game = Game(rom, darkwing.relocation.plan(places.game))
    darkwing.corrections.write(game.banks)
    darkwing.portraits.write_layout(game.banks)
    constants = color_constants(
        places.color, darkwing.relocation, game, "w_0228", CURSET=0xFF99, LIST_END=0xFF9A, PCNT=0xC99A, PSRC=0xC99B, PDST=0xC99C,
        MODE=0xC0A0, PORTRAIT_MODE=darkwing.portraits.MODE, PORTRAIT_TILES=darkwing.portraits.TILES, PORTRAIT_ATTRIBUTE=darkwing.portraits.ATTRIBUTE)
    code = ColorCode("darkwing", SHARED_ENGINE, constants, darkwing.colors.tables(rom), include=["darkwing"])
    return game.banks, code.bank, cartridge.ram_image(game, "vblank", "w_0228")


def build_talespin(rom, places):
    plan = talespin.relocation.plan(rom, places.game, places.original)
    game = Game(rom, plan)
    talespin.levels.write_rooms(game.banks, rom)
    constants = color_constants(
        places.color, talespin.relocation, game, "w_0231", BGT=talespin.relocation.COLORS + 0x100, TIMER=game.labels["timer"],
        ROM_BANK=places.game)
    code = ColorCode("talespin", ("talespin/color.asm", "start.asm"), constants, talespin.colors.tables(rom), include=["talespin"])
    return game.banks, code.bank, cartridge.ram_image(game, "vblank", "w_0231", "timer")


def build_ducktales(rom, places):
    game = ducktales.relocation.Relocation(rom)
    (WORK / "x.asm").write_text(game.sections["X"])
    (WORK / "y.asm").write_text(game.sections["Y"])
    (WORK / "stubs.asm").write_text(game.stub_source())
    start, end = ducktales.relocation.SCRIPTS
    (WORK / "scripts.asm").write_text(db(rom[start:end]))
    settings = {"BANK_T": places.color, "START": cartridge.START, "BOOT": BOOT, "SCRIPTS": start}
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


BUILDERS = {"ducktales": build_ducktales, "ducktales2": build_ducktales2, "darkwing": build_darkwing, "talespin": build_talespin}


def menu_bank(launch, places, music, question_bank, shapes):
    """launch: the loader's address. places, music: those of each game in the menu's order; a single game has no menu, only the questions
    about its save. shapes: the letters for the message."""
    games = list(places)
    drivers = [bytes([bank]) + words(others[:3]) + bytes(others[3:]) for bank, *others in (music[name] for name in games)]
    lists = {"IMAGE_LIST": bytes(places[name].image for name in games), "SAVE_LIST": bytes(part for name in games for part in SAVES[name]),
             "DRIVER_LIST": b"".join(drivers)}
    constants = {"GAMESTART": launch, "PIX": PICTURE_BANK, "ASK": question_bank, "MOVING": hicolor.MOVING, "GAMES": len(games)}
    constants |= {name: BANK + place for name, place in pictures.TITLE.items()}
    text = "".join(f"DEF {key} EQU {value}\n" for key, value in constants.items())
    text += "".join(f'DEF {key} EQUS "{",".join(map(str, data))}"\n' for key, data in lists.items())
    text += (HERE / "menu/menu.asm").read_text() + message.tables(shapes)
    return assemble(WORK, "menu", text, pad="0x00")[0][BANK:2 * BANK].ljust(BANK, b"\0")


class Cartridge:
    """A ROM that is filled bank by bank"""

    def __init__(self, size):
        self.rom = bytearray(b"\xff" * size)

    def put(self, bank, data):
        at = bank * BANK
        if set(self.rom[at:at + len(data)]) != {0xFF}:
            raise ValueError(f"bank ${bank:02x} is taken")
        self.rom[at:at + len(data)] = data

    def put_game(self, name, rom, places):
        banks, colors, image = BUILDERS[name](rom, places)
        if places.game:                         # the original mapper takes bank 0 for bank 1
            self.put(places.game, banks[BANK:2 * BANK])
        self.put(places.game + 1, banks[BANK:])
        self.put(places.color, colors)
        self.put(places.image, image[0])
        self.put(places.image + 1, image[1])
        if name == "talespin":
            self.put(places.original, rom[:BANK])

    def put_questions(self, first, picture, line):
        """line: the game's line in the menu of its picture"""
        for bank, (lines, marked) in enumerate(pictures.QUESTIONS, first):
            self.put(bank, pictures.bank(pictures.question(picture, line, lines, marked)))


def build(roms):
    """The collection. roms: {name: the original ROM}"""
    result, first_game = Cartridge(ROM_BYTES), roms["ducktales"]
    fixed, labels = cartridge.fixed_bank(MENU_BANK, COLOR_BANK_OFFSET, first_game[0x104:0x134])
    result.put(0, fixed)
    places = {name: Places(GAME_BANKS.get(name), COLOR_BANKS.get(name), IMAGE_BANKS[name], ORIGINAL_BANK) for name in PICTURES[1:]}
    for name in BUILDERS:
        result.put_game(name, roms[name], places[name])
    result.put(MENU_BANK, menu_bank(labels["launch"], places, MUSIC, QUESTION_BANK, message.ducktales_letters(first_game)))
    result.put(PICTURE_BANK, pictures.title_bank())
    for number, name in enumerate(PICTURES[1:], 1):
        picture = pictures.read_picture(name)
        result.put(PICTURE_BANK + number, pictures.bank(picture))
        result.put_questions(QUESTION_BANK + len(pictures.QUESTIONS) * (number - 1), picture, number)
    cartridge.write_header(result.rom, *HEADER)
    return bytes(result.rom)


def build_single(name, rom):
    """One game by itself: it starts at once, or with the questions if it has a save."""
    title, size = SINGLES[name]
    places, picture = SINGLE_PLACES._replace(game=0 if name == "ducktales" else SINGLE_PLACES.game), pictures.read_picture(name)
    result = Cartridge(0x8000 << size)
    fixed, labels = cartridge.fixed_bank(MENU_BANK, places.color - places.image // 2, rom[0x104:0x134])
    result.put(0, fixed)
    result.put_game(name, rom, places)
    driver, *others = MUSIC[name]
    music = {name: (driver - GAME_BANKS[name] + places.game, *others)}
    result.put(MENU_BANK, menu_bank(labels["launch"], {name: places}, music, PICTURE_BANK, pictures.letters(picture)))
    result.put_questions(PICTURE_BANK, picture, PICTURES.index(name))
    cartridge.write_header(result.rom, title, *HEADER[1:3], size, HEADER[4])
    return bytes(result.rom)


def collection():
    """What docs/collection.js says about the collection and its games"""
    text = (HERE.parent / "docs/collection.js").read_text()
    return json.loads(text[text.index("= {") + 2:text.rindex(";")])


def read_roms(paths):
    """{name: the ROM}, whatever the order of the files: one game, or all of them"""
    games = {game["sha256"]: game for game in collection()["games"] if game.get("system") != "NES"}
    roms = {}
    for path in paths:
        data = Path(path).read_bytes()
        game = games.get(hashlib.sha256(data).hexdigest())
        if not game:
            sys.exit(f"{path} is not the original ROM of one of the games")
        roms[game["id"]] = data
    if len(roms) > 1 and (missing := [game["name"] for game in games.values() if game["id"] not in roms]):
        sys.exit(f"missing: {', '.join(missing)}")
    return roms


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roms", nargs="+", type=Path, metavar="ROM", help="the four original ROMs, in any order, or one of them")
    parser.add_argument("-o", "--output", type=Path, help="default: four-games.gbc, or the name of the one game")
    parser.add_argument("--patch", type=Path, help="for one game: also write a BPS patch that makes the output from the original ROM")
    args = parser.parse_args()
    roms = read_roms(args.roms)
    name = next(iter(roms)) if len(roms) == 1 else None
    if args.patch and not name:
        parser.error("--patch takes one ROM")
    rom = build_single(name, roms[name]) if name else build(roms)
    output = args.output or Path(f"{name or 'four-games'}.gbc")
    output.write_bytes(rom)
    print(f"{output}: md5 {hashlib.md5(rom).hexdigest()}")
    if args.patch:
        args.patch.write_bytes(make_bps(roms[name], rom))


if __name__ == "__main__":
    main()
