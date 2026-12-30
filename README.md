# late-movie-lists

What's on **The Late Movie**, a home-made TV app that acts like an old cable box.

The app looks here once a day. If a list is newer than the one it has, it downloads it and uses it the next time it starts. If anything about a list looks wrong, it keeps the old one.

| File | What's in it |
| --- | --- |
| `version.json` | The version number of each list |
| `movies.json` | Channel 2: films, series and cartoons |
| `crafts.json` | Channel 3: the Craft Room |
| `music.json` | Channel 5: music videos |
| `archive.json` | Channel 6: old documentaries and engineering films |
| `xtreme.json` | Channel 7: short films about bikes, skis, waves and cliffs (app 1.17 and up) |
| `fire.json` | Channel 8: fireplaces and campfires. `x` marks the Christmas ones (app 1.26 and up) |

The lists hold titles, lengths and YouTube ids. There are no videos here, and nothing in them runs as a program.

## Updating

```bash
pip install pillow
python3 tools/update.py find
python3 tools/update.py dead
python3 tools/update.py save
```

`find` looks for new songs from Stereogum, Gorilla vs. Bear, Billboard (through Wikipedia) and Anthony Fantano's Loved List, and writes the official videos it finds to `tools/new.json`. Read through that and delete anything that doesn't belong. `dead` finds videos that were taken down. `save` puts the changes in, runs the app's own checks and raises the version numbers. Then commit and push.

## What belongs in crafts.json

Vintage only: the picture is the old, nearly square TV shape, or the show is known to be from before 2005. *Game of Wool* is the one exception. Only videos posted by whoever owns them, no fan uploads.

The shows marked `"g":"ross"` in movies.json only play in app versions before 1.15, which won't take the list without one.
