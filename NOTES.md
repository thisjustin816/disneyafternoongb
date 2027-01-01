# Notes

## The cartridge

| ROM banks | Contents |
| --- | --- |
| `$00` | The interrupt vectors, the start and the loader |
| `$01`-`$03`, `$10`-`$17`, `$18`-`$1F`, `$20`-`$27` | DuckTales without its fixed bank, DuckTales 2, Darkwing Duck, TaleSpin |
| `$04` | Menu |
| `$05` | Title screen |
| `$06`-`$09` | Pictures of the menu |
| `$28`-`$2F` | The RAM images of the four games, two banks each |
| `$30`-`$33` | Color code and tables for each game |
| `$40`-`$53` | Pictures of the questions about a save, five for each game |
| `$5F` | TaleSpin's first bank as it was, for reads past the end of its tables |

| RAM bank | DuckTales | The other games |
| --- | --- | --- |
| 0 | Engine, sprite color code | Part of the fixed bank |
| 1 | Script interpreter, background color code | The rest of the fixed bank |
| 2 | Scripts, save | DuckTales' save stays here |
| 3 | | Color code, one save for each game |

The ROM that the web page makes also has both Rescue Rangers games:

| ROM banks | Contents |
| --- | --- |
| `$06`-`$0B` | Pictures of the menu |
| `$34`-`$35`, `$3A`-`$3B` | The RAM images of Rescue Rangers and Rescue Rangers 2 |
| `$36`, `$39` | Their title music for the menu, and their saves |
| `$40`-`$5D` | Pictures of the questions about a save |
| `$61`-`$99`, `$A1`-`$DA` | Rescue Rangers, Rescue Rangers 2 |

## A cartridge with one game

`build_single` in `src/build.py` uses the same loader, color code and saves as the collection. The header has the original title. The menu's bank only asks about the save, and the title and menu code is left out when it is assembled.

| ROM banks | Contents |
| --- | --- |
| `$00` | The interrupt vectors, the start and the loader |
| `$04` | The questions about the save |
| `$05`-`$09` | Their pictures |
| `$0A` | Color code and tables |
| `$0B` | TaleSpin's first bank as it was |
| `$0C`-`$0D` | The RAM image |
| `$10`-`$17` | The game, except DuckTales, which is in `$01`-`$03` |

A game keeps its save in the same RAM bank and page as in the collection. The message for a Game Boy without color uses the letters of the menu's picture, because only DuckTales has the letters that the collection takes for it.

The patches are BPS files, because most of the output is the original ROM in another place, which IPS would have to carry. What they carry themselves is the added code and tables and the picture behind the questions.

## Rescue Rangers on the page

Both games are ports of the NES games. Their 6502 code is translated to Game Boy code, and their art is made smaller: scenery to three quarters of its size, figures to about five sixths.

A patch alone would have to carry that code and art, because little of it matches the NES ROMs byte for byte. So `docs/rangers.js` makes both from the player's ROMs, and the patch then reads the result as part of its source. `docs/rangers.json` tells it what to do:

- `art` says which rows and columns each tile or figure loses. It also has the few tiles that are drawn by hand.
- `sequences` lists the Game Boy instructions that each NES instruction can become.
- `code` says which of them every instruction of the games uses, and gives the addresses that the linker chose.

The patch has the rest: the ports' own drawing code and lookup tables, and the menu's pictures.

## Moving a fixed bank to RAM

Every game expects its own first 16 KiB at `$0000`, but a mapper only switches the second half of the ROM area. So the first bank of each game is taken apart, and its code and data go to 8 KiB banks of cartridge RAM. The loader copies them there when the game starts. DuckTales uses three such banks. The other games use two, and a few free places in work RAM.

`src/relocate.py` does this for DuckTales 2, Darkwing Duck and TaleSpin, and `src/ducktales/relocation.py` for DuckTales. Both use `src/codemap.py` to tell code from data and `src/sm83.py` to read and write instructions. Each game's `relocation.py` lists what the code alone does not show: entry points that are only reached through tables, numbers that are addresses, and the formats of its script commands. The build stops if an instruction it does not expect turns up in the places that it changes.

DuckTales 2 and Darkwing Duck share an engine with a script interpreter. The interpreter goes in the second RAM bank and the rest of the engine in the first. Short stubs in work RAM switch between the two (`src/engine/hooks.py`).

DuckTales has so little free work RAM that its stubs are in cartridge RAM too: all three of its banks begin with the same bytes, so code there can change the bank it runs from.

## Title screen and menu

The title screen has more than 700 colors. `src/menu/hicolor.py` picks four palettes for each line, and `title_frame` in `src/menu/menu.asm` writes them while the screen is drawn. The last 24 lines keep their colors, which leaves time for the music. `src/menu/title.png` is the picture: the collection's logo, scaled down and retouched, on white with a few drawn shapes.

The music is the games' own. All four sound drivers keep their variables at the end of work RAM and in high RAM, and none needs anything from its game's first bank, so the menu maps a driver's bank and calls it once a frame. The title screen plays DuckTales, and the menu plays the title music of the selected game. Before a game starts, the menu puts memory and the sound registers back to what the game expects at power-on.

## Color

The color code runs at double speed from cartridge RAM.

- **Backgrounds:** every tile set has a palette number for each tile. When the game writes a tile to the map, the code writes the matching attribute. In DuckTales 2 and Darkwing Duck, the palette numbers and colors of a tile set change with the scene. Some DuckTales 2 rooms load only part of a set, and in those the color code chooses the scene when that part arrives.
- **Sprites:** each tile of a sprite set has a palette number, which replaces the one in the game's sprite list. If bit 7 is set, the tile is drawn twice: a second sprite in front holds the orange part, from video bank 1.
- **Second palette:** the games draw some figures darker by using the console's second sprite palette (attribute bit 4). The tile's entry then has bit 3 set. In DuckTales it makes the $50,000 gem red. In DuckTales 2 and Darkwing Duck it chooses a copy of the tile in video bank 1 with its own palette: the red gem and the sleeping armor, and pickups that blink before they disappear and the sign of the chosen level on the map.
- **Sprite limit:** the LCD draws ten sprites on a line. Where the second sprites would push the game's own sprites off a line, `thin` in the color code removes second sprites. The sprite list holds 40. When it fills up, the code removes all second sprites, or the characters that come last would lose pieces.
- **Fades:** DuckTales 2, Darkwing Duck and TaleSpin fade through the shade register. Each step of a fade has its own version of the palettes.
- **Tiles that load in flight:** TaleSpin loads the next tile set a few tiles a frame while the screen is on. The new palettes apply as soon as the first tiles arrive, so tiles that two neighboring sets share have the same palette slot and colors in both. The sets at the ends of levels 2, 3 and 6 are redrawn in the cartridge's copy of the game, because the loader has no single moment at which the code could redraw them.

The tables come from the `levels.py`, `sprites.py`, `screens.py` and `pictures.py` files of each game. They assign a palette letter to every tile and name the colors. Where one tile holds two materials, a redrawn copy takes its place.

## Saves

None of the games has saves or passwords. Each one keeps its progress in one or two blocks of work RAM. When the next map, shop or level starts after a finished level, `save_put` in `src/engine/save.asm` copies those blocks to cartridge RAM with two checksums. If the player picks Continue, the menu marks the save, and the game puts the blocks back and starts in the screen that was saved.

A save counts only if its mark and both checksums are right, so random data in new cartridge RAM is ignored.
