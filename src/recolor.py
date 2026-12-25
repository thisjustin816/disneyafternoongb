"""Give a picture new colors: from a color for every pixel to a palette and new shades for every tile."""
import numpy as np

from tools import cell, distance


def match_palettes(target, keys, palettes, colors, wanted=None):
    """target: the name of a color for each pixel. keys: a name for the tile at each place. palettes: {letter: four colors}, tried in
    this order. colors: {name: color}. wanted: {key: letter} for tiles that must not take the nearest palette.
    Returns {key: letter} and {key: pixels}. A tile that is there twice takes its colors from its first place."""
    letters, tiles = {}, {}
    for (y, x), key in np.ndenumerate(keys_array(keys)):
        if key in letters:
            continue
        pixels = target[cell(y, x)]
        names, counts = np.unique(pixels.astype(str), return_counts=True)
        best = None
        for letter, palette in palettes.items():
            if (wanted or {}).get(key, letter) != letter:
                continue
            shade = {name: min(range(4), key=lambda number: distance(palette[number], colors[name])) for name in names}
            error = sum(int(count) * distance(palette[shade[name]], colors[name]) for name, count in zip(names, counts))
            if best is None or error < best[0]:
                best = error, letter, shade
        letters[key] = best[1]
        tiles[key] = np.vectorize(best[2].get)(pixels).astype(int)
    return letters, tiles


def keys_array(keys):
    """Rows of keys as an array of objects, so that a key can be a tuple."""
    result = np.empty((len(keys), len(keys[0])), object)
    for y, row in enumerate(keys):
        for x, key in enumerate(row):
            result[y, x] = key
    return result


def parts(mask):
    """The separate parts of a mask: their numbers, and (number, size, left, right, top, bottom) of each."""
    from tools import label
    numbers, count = label(mask)
    found = []
    for number in range(1, count + 1):
        rows, columns = np.nonzero(numbers == number)
        found.append((number, len(rows), columns.min(), columns.max(), rows.min(), rows.max()))
    return numbers, found
