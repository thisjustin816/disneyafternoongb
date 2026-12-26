# The Disney Afternoon Collection

The six games of The Disney Afternoon Collection in one Game Boy Color ROM, all in full color and with saves:

- DuckTales
- DuckTales 2
- Chip 'n Dale Rescue Rangers
- Chip 'n Dale Rescue Rangers 2
- TaleSpin
- Darkwing Duck

**[Make the ROM in the browser](https://thisjustin816.github.io/disneyafternoongb/)** from the original ROMs: four Game Boy games (USA), and both Rescue Rangers games from the NES. The files stay on the device. The NES ROMs are the ones in The Disney Afternoon Collection, and other versions may not work.

The title screen shows the collection's logo and plays the DuckTales music. The menu shows a picture for each game and plays its title music. Up, Down or Select changes the game, and A or Start starts it. To change games, turn the power off and on.

## What's added

- **Color:** the colors of the four Game Boy games follow the NES versions, material by material, because the Game Boy art is redrawn at a smaller size. Scrooge's and Darkwing Duck's beaks are orange, as they are there, which takes a second sprite for some tiles.
- **Rescue Rangers:** both games are converted from the NES to the Game Boy Color, with everything drawn smaller to fit the screen. Two players can link two consoles that each have this ROM.
- **Saves:** a game saves when a level is finished. If a game has a save, the menu offers to continue, start a new game or erase the save. A new game keeps the old save until its first level is finished.

The games play as before, with less slowdown.

## What it runs on

A Game Boy Color, or an emulator or console that runs its games. A Game Boy without color shows a message instead. A cartridge needs MBC5, 4 MiB of ROM and 32 KiB of battery-backed RAM.

Most testing was in emulators, SameBoy above all. The version with only the four Game Boy games also ran on a ModRetro Chromatic.

## Build it

`src/build.py` makes a cartridge with the four Game Boy games. It needs Python 3.11 or later with NumPy and Pillow, [RGBDS](https://rgbds.gbdev.io/), and the four original ROMs (Game Boy, USA). `docs/collection.js` has their SHA-256 hashes.

```bash
git clone --recursive https://github.com/thisjustin816/disneyafternoongb
cd disneyafternoongb
python3 src/build.py ducktales.gb ducktales2.gb talespin.gb darkwing.gb -o four-games.gbc
```

The order of the ROMs does not matter. The sources of the Rescue Rangers games are not in this repository, because they hold translated code of the original games. Only the web page adds those games.

`src/verify.py` tests the saves in the emulator. [NOTES.md](NOTES.md) explains how the collection works.

## Credits

The games are by Capcom, for Disney. The title screen and the menu use the logos of The Disney Afternoon Collection and its games. No ROMs are included. This is a fan project, not affiliated with Disney or Capcom.
