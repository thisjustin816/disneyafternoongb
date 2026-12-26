# The Disney Afternoon Collection

Four Game Boy games in one Game Boy Color ROM, all in full color and with saves:

- DuckTales
- DuckTales 2
- TaleSpin
- Darkwing Duck

**[Make the ROM in the browser](https://thisjustin816.github.io/disneyafternoongb/)** from the four original ROMs. The files stay on the device.

The title screen shows the collection's logo and plays the DuckTales music. The menu shows a picture for each game and plays its title music. Up, Down or Select changes the game, and A or Start starts it. To change games, turn the power off and on.

## What's added

- **Color:** the colors follow the NES versions, material by material, because the Game Boy art is redrawn at a smaller size. Scrooge's and Darkwing Duck's beaks are orange, as they are there, which takes a second sprite for some tiles.
- **Saves:** a game saves when a level is finished. If a game has a save, the menu offers to continue, start a new game or erase the save. A new game keeps the old save until its first level is finished.

The games play as before, with less slowdown.

## What it runs on

A Game Boy Color, or an emulator or console that runs its games. A Game Boy without color shows a message instead. A cartridge needs MBC5, 2 MiB of ROM and 32 KiB of battery-backed RAM.

Most testing was in emulators, SameBoy above all. The cartridge also runs on a ModRetro Chromatic.

## Build it

The build needs Python 3.11 or later with NumPy and Pillow, [RGBDS](https://rgbds.gbdev.io/), and the four original ROMs (Game Boy, USA). `docs/collection.js` has their SHA-256 hashes.

```bash
git clone --recursive https://github.com/thisjustin816/disneyafternoongb
cd disneyafternoongb
python3 src/build.py ducktales.gb ducktales2.gb talespin.gb darkwing.gb -o "The Disney Afternoon Collection.gbc"
```

The order of the ROMs does not matter. After a change, remake the patch that the web page applies:

```bash
python3 src/converter.py ducktales.gb ducktales2.gb talespin.gb darkwing.gb
```

`src/verify.py` tests the saves in the emulator. [NOTES.md](NOTES.md) explains how the collection works.

## Credits

The games are by Capcom, for Disney. The title screen and the menu use the logos of The Disney Afternoon Collection and its games. No ROMs are included. This is a fan project, not affiliated with Disney or Capcom.
