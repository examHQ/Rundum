# Rundum

Make it Rubik, but rounded.

![Rundum in Medium, SemiBold and Bold](specimen.png)

Rundum is [Rubik](https://github.com/googlefonts/rubik) with rounder corners. Every outer corner gets 14 units
(of 1000 per em) more radius than Rubik's own, at the same weight. Letter heights stay where they are; the
letters are 28 units wider, and their spacing grows with them.

It was made for the examHQ app.

## Styles

| File | Style | Weight class |
| --- | --- | --- |
| `fonts/ttf/Rundum-Medium.ttf` | Medium | 500 |
| `fonts/ttf/Rundum-SemiBold.ttf` | SemiBold | 600 |
| `fonts/ttf/Rundum-Bold.ttf` | Bold | 700 |

Each style is a little lighter than Rubik of the same name: its stems match Rubik at 450, 550 and 650.

## How it is made

`source/make.py` takes a lighter static instance of Rubik's variable font (`source/Rubik[wght].ttf`) and grows
every glyph on all sides with round joins. That growth rounds the outer corners and brings the stems up to the
target weight. The source weight is picked so that its stem, once grown, equals the target's. The grown letters
are then squeezed back onto Rubik's cap height. `source/embolden.swift` does the growing with CoreGraphics.

To build it yourself, on a Mac with Xcode's command line tools:

```bash
python3 -m venv env && env/bin/pip install fonttools
env/bin/python source/make.py fonts/ttf
```

## License

Rundum is licensed under the SIL Open Font License, Version 1.1, like Rubik. See [OFL.txt](OFL.txt).
Rubik is copyright 2015 The Rubik Project Authors.
