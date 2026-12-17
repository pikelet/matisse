<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img src="docs/logo-light.svg" alt="matisse" width="320">
  </picture>
</p>

<p align="center">
  A Claude Code skill that finds colour palettes for illustrations and designs.<br>
  Describe a mood, and compare 12 palettes from three sources.
</p>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/preview.png">
  <img src="docs/preview.webp" alt="A matisse page for the brief &quot;Silver-white winters that melt into springs&quot;. It scrolls from the Sanzo Wada palettes to Color Hunt and museum art.">
</picture>

## What it does

Give matisse a short brief: a mood, a place, a line from your sketchbook. It makes one page with 12 palettes:

- **4 by Sanzo Wada**, from *A Dictionary of Color Combinations*, with the original colour names
- **4 from Color Hunt**, each with a link to its page
- **4 from museum art**, with colours measured from public domain paintings and prints

Each palette appears in the same four pictures: tulips in a jar, a cat asleep on books, a mountain valley and a small living room. Only the colours change, so you can compare the palettes fairly.

## An example

```text
/matisse Silver-white winters that melt into springs
```

The animation at the top scrolls through the page that this prompt made. To view the page yourself, with additional examples, see [pikelet.github.io/matisse](https://pikelet.github.io/matisse/).

matisse also gives a reason for each palette and recommends one. For this brief, it chose a Monet:

> **The Departure of the Boats, Étretat**, Claude Monet, 1885
> `#49474A` `#46754E` `#87AFAD` `#BDC6D0`
>
> Silver and ice blue over charcoal, with one deep evergreen. This is winter on the edge of turning.

## Install

Clone this repository into your Claude Code skills folder.

```bash
git clone https://github.com/pikelet/matisse.git ~/.claude/skills/matisse
```

Start a new Claude Code session, then type `/matisse` and your brief.

**You need:**

- Claude Code
- Python 3.9 or later. There are no packages to install.
- A browser that Claude can use, such as the one built into the Claude desktop app. Color Hunt needs it. Without one, matisse uses an offline set of ColourLovers palettes and tells you.

## Use it

Type `/matisse` with a brief, or ask for a palette in your own words.

```text
/matisse raindrops on roses and whiskers on kittens
/matisse colours from pokemon pokopia
/matisse something that goes with #f85ba2
```

Then ask for changes, such as "more purples" or "swap the second one".

### On the page

- Click a colour to copy its hex code.
- A dot marks each original palette colour. The other swatches are tints and shades that matisse suggests.
- The colours are sorted into roles: lead, partner, accent, ink and paper.
- The page is one file and works offline.

### Save a palette

**Save as image** makes a PNG or an SVG card:

<img src="docs/card.png" alt="A saved card with the Monet palette, its hex codes and its painted swatches" width="560">

**Download palette file** makes a file for your drawing app:

| App | File |
| --- | --- |
| Procreate | `.swatches` |
| Photoshop, Illustrator, InDesign, Affinity | `.ase` |
| Clip Studio Paint, FireAlpaca | `.aco` |
| Pixelmator Pro, macOS colour picker | `.clr` |
| Krita, GIMP, Inkscape | `.gpl` |
| Figma, Sketch | `.svg` |

For code, ask matisse to export a palette. You get JSON, CSS variables and an SVG swatch sheet.

## No generative AI artwork

matisse helps people choose colours for art that they make themselves. It does not generate images, write image prompts or choose palettes for generated pictures. If you ask, it refuses:

> matisse does not make or support generative AI artwork.
>
> "There is nothing more difficult for a truly creative painter than to paint a rose, because before he can do so he has first to forget all the roses that were ever painted."
> \- Henri Matisse

The example illustrations are by me, then re-drawn in Claude Code to make them editable. The skill only changes their colours.

## Where the colours come from

| Source | What is included | Licence |
| --- | --- | --- |
| [A Dictionary of Color Combinations](https://github.com/mattdesl/dictionary-of-colour-combinations) | 348 combinations, as data | MIT |
| [Color Hunt](https://colorhunt.co) | Nothing. Claude reads two pages for each brief. | See the site |
| [art-colors](https://github.com/meodai/art-colors) | Colours from 5,783 works in the Art Institute of Chicago and the Cleveland Museum of Art | CC0 |
| [nice-color-palettes](https://github.com/Jam3/nice-color-palettes) | ColourLovers palettes, as a backup | MIT |

Screen colours are only close to printed ink and paint. The licence texts are in [`data/licences`](data/licences).

## Licence

The code is under the [MIT licence](LICENSE). The palette data keeps its own licences, shown in the table above.

This project is not affiliated with Color Hunt, the museums or the Matisse estate.

## What is in the folder

```text
SKILL.md               the instructions that Claude follows
scripts/palette.py     finds, builds and exports palettes
scripts/pictures.py    the four sample pictures
assets/                the page template and the logo
references/tags.md     which Color Hunt tags suit which mood
data/                  palette data and licences
docs/                  the example page and the pictures in this README
LICENSE                the MIT licence
```
