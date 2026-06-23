# lunart

> Terminal moon phase viewer — dynamically rendered ASCII art with ANSI colours.

![](https://img.shields.io/badge/python-3.10+-blue)

Every pixel of the moon is lit by a 3-D sphere lighting model — no pre-baked templates, no image files. The terminator line between light and dark is smooth, and the moon sits centered in your terminal with a field of background stars.

```
              -:~=+**##
         .:'-=~=+**###%%%
       ::'-=~=+**##%%%%@@@
     .::-~=+**##%%%@@@@@@@
    ::-=~=+*##%%%@@@@@@@@@
   .:-=~+*##%%@@@@@@@@@@@@
   :-=~+*##%%@@@@@@@@@@@@@
  :-=~+*##%%@@@@@@@@@@@@@@@
  :=~+*##%%@@@@@@@@@@@@@@@
  :-=~+*##%%@@@@@@@@@@@@@@@
   :-=~+*##%%@@@@@@@@@@@@@
   .:-=~+*##%%@@@@@@@@@@@@
    ::-=~=+*##%%%@@@@@@@@@
     .::-~=+**##%%%@@@@@@@
       ::'-=~=+**###%%%%@@
         .:'-=~=+**###%%%
              -:~=+**##
```

## Features

- **Dynamic rendering** — 3-D sphere lighting computes brightness per pixel; the terminator is never pre-drawn
- **ANSI colours** — warm gold on the sunlit side, muted moonlight-blue for the dark side
- **Star field** — subtle background stars scattered around the moon
- **Bilingual** — phase names in English and Chinese
- **Next phase** — shows how many days until the next major phase
- **Customisable** — date, radius, colours, and stars are all toggleable via CLI flags

## Usage

```bash
python moon_phase.py              # today
python moon_phase.py -d 2026-12-25   # specific date
python moon_phase.py -C            # no colour
python moon_phase.py -S            # no background stars
python moon_phase.py -r 16         # larger moon (radius in rows)
```

## How it works

The phase is calculated from the number of days since the new moon of 2000-01-06, using a synodic month of 29.530588853 days and a Julian Date conversion.

For each character cell inside the lunar disk, the renderer:

1. Computes the 3-D surface normal `(x, y, √(R²−x²−y²))`
2. Dots it with the sun direction `(sin 2πp, 0, −cos 2πp)`
3. Applies limb darkening (edges recede into shadow)
4. Maps the continuous brightness to a 9-level character gradient

Characters used: `'  -  :  ~  =  +  *  #  %  @` (dark → bright)

## License

MIT
