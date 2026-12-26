// The collection, for the page and for src/build.py, which reads the part between the outer braces as JSON.
export const COLLECTION = {
  "name": "The Disney Afternoon Collection",
  "title": "DISNEY AFT",
  "output": "The Disney Afternoon Collection.gbc",
  "patch": "disney-afternoon-collection.bps",
  "prepare": "./rangers.js",
  "menu": ["ducktales", "ducktales2", "rangers", "rangers2", "talespin", "darkwing"],
  "games": [
    { "id": "ducktales", "name": "DuckTales", "release": "Game Boy, USA", "title": "DUCK TALES", "sha256": "8182c444dd9457c0396cb1b5b17aeaba0e8d428ac16599cd1d7528e3fe50314c" },
    { "id": "ducktales2", "name": "DuckTales 2", "release": "Game Boy, USA", "title": "DUCK TALES 2", "sha256": "0175d150df92e4e5823bf82b77eb27e44ba0ff83b63044c77f86d6973ac485ea" },
    { "id": "talespin", "name": "TaleSpin", "release": "Game Boy, USA", "title": "TALE SPIN", "sha256": "f20ef9ae0cf8c19f78d1446aa0c66b8e6b9d3ad64d4824cbaad8ad471b4b9a7b" },
    { "id": "darkwing", "name": "Darkwing Duck", "release": "Game Boy, USA", "title": "DARK WING DUCK", "sha256": "122a1d3bd99c87a337f770fbdef2b7cf8538673df1595585af6684d4d4807614" },
    { "id": "rangers", "name": "Chip 'n Dale Rescue Rangers", "release": "NES, from The Disney Afternoon Collection", "system": "NES", "sha256": "1c6c7dece64aaf96701aa4491edb90cb27f61c24a667c5ee83f390068930a4db" },
    { "id": "rangers2", "name": "Chip 'n Dale Rescue Rangers 2", "release": "NES, from The Disney Afternoon Collection", "system": "NES", "sha256": "0dc0466bf3a5eede4ebc191b0589d5b1e722d74eaa09cf2cde437676949339f1" }
  ]
};
