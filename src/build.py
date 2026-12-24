"""Build the collection from the four original ROMs.

    python3 src/build.py ROM ROM ROM ROM [-o OUTPUT]"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from tools import BANK, HERE
import cartridge
import darkwing.colors
import darkwing.corrections
import darkwing.portraits
import darkwing.relocation
import ducktales.colors
import ducktales.hooks
import ducktales2.colors
import ducktales2.relocation
import talespin.colors
import talespin.levels
import talespin.relocation
from menu import hicolor, message, pictures
from relocate import Game
from rgbds import assemble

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
QUESTION_BANK = 0x34
PICTURES = "title", "ducktales", "ducktales2", "talespin", "darkwing"
COLOR_BANKS = {"ducktales2": 0x30, "darkwing": 0x31, "talespin": 0x32, "ducktales": 0x33}
IMAGE_BANKS = {"ducktales2": 0x28, "darkwing": 0x2A, "talespin": 0x2C}
COLOR_BANK_OFFSET = 0x1C                        # the loader finds a color bank at half the image bank's number plus this
ROM_BYTES = 0x200000
HEADER = b"DISNEYDX", 0xC0, 0x1B, 6, 3          # for the Game Boy Color only; MBC5 with RAM and a battery, 2 MiB, 32 KiB
SHARED_ENGINE = "engine/color.asm", "start.asm"


def color_constants(name, relocation, game, status, **others):
    """What the color code needs to know about its game. status: the label of the handler that the status interrupt calls."""
    colors = relocation.COLORS
    return {"BANK_T": COLOR_BANKS[name], "OBT": colors, "VBL": game.labels["vblank"], "STATI": game.labels[status], **others}


def build_ducktales2(rom):
    game = Game(rom, ducktales2.relocation.plan())
    constants = color_constants(
        "ducktales2", ducktales2.relocation, game, "w_0246", CURSET=0xFF9A, LIST_END=0xFFA0, PCNT=0xC9FC, PSRC=0xC9FD, PDST=0xC9FE,
        MODE=0xC0A0, MODE_IN_LEVEL=3)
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
    code = ColorCode(
        "ducktales", ("ducktales/color.asm", "ducktales/start.asm"), {"BANK_T": COLOR_BANKS["ducktales"]}, ducktales.colors.tables(rom),
        include=["ducktales"])
    game = bytearray(rom)
    ducktales.hooks.write(game, code.symbols)
    return bytes(game), code


RELOCATED = {"ducktales2": build_ducktales2, "darkwing": build_darkwing, "talespin": build_talespin}


def menu_bank(launch, first_game):
    """launch: the loader's address. first_game: the DuckTales ROM."""
    images = [IMAGE_BANKS.get(name, 0) for name in PICTURES[1:]]
    constants = {"GAMESTART": launch, "PIX": PICTURE_BANK, "ASK": QUESTION_BANK, "MOVING": hicolor.MOVING}
    constants |= {f"IMG{number}": bank for number, bank in enumerate(images)}
    constants |= {name: BANK + place for name, place in pictures.TITLE.items()}
    text = "".join(f"DEF {key} EQU {value}\n" for key, value in constants.items())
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

    game, code = build_ducktales(roms["ducktales"])
    put(0, game)
    put(COLOR_BANKS["ducktales"], code.bank)
    for name, builder in RELOCATED.items():
        game, code, image = builder(roms[name])
        put(game.plan.rom_bank, game.banks[BANK:2 * BANK])
        put(game.plan.rom_bank + 1, game.banks[BANK:])
        for half, data in enumerate(image):
            put(IMAGE_BANKS[name] + half, data)
        put(COLOR_BANKS[name], code.bank)
    put(talespin.relocation.ORIGINAL_BANK, roms["talespin"][:BANK])
    labels = cartridge.write_fixed_bank(result, MENU_BANK, COLOR_BANKS["ducktales"], COLOR_BANK_OFFSET)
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
    games = {game["sha256"]: game for game in collection()["games"]}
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
    parser.add_argument("-o", "--output", type=Path, default=Path(collection()["output"]))
    args = parser.parse_args()
    rom = build(read_roms(args.roms))
    args.output.write_bytes(rom)
    print(f"{args.output}: md5 {hashlib.md5(rom).hexdigest()}")


if __name__ == "__main__":
    main()
