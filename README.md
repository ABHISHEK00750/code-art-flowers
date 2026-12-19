# Code Art — Flowers

Flowers built out of letters: blossoms, petals and bark drawn from thousands of tiny phrases ("i love you" in many languages), rendered in Python with pygame + numpy.

Made by [@abhi_buildz](https://www.instagram.com/abhi_buildz/).

## Setup

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
python rose.py                      # interactive window
python export_all.py rose           # export the reel to video/
python fast_export.py .             # tulip_bouquet reel in parallel chunks
```

## Scripts

### blossom tree

`blossom_tree.py` — One cherry blossom tree whose blossoms say "I love you" in 222 languages.

### lotus pond

`lotus_pond.py` — One lotus on moonlit water: it blooms, the water ripples, and "I love you" floats on the pond in 222 languages. Lotus, lily pads and water are drawn in "love you" letters.

### rose

`rose.py` — One red rose that opens and turns, circled by "I love you" in 222 languages. The rose, its stem and leaves are drawn in "love you" letters.

### sunflower

`sunflower.py` — One sunflower at golden hour, with "I love you" in 222 languages drifting like pollen.

### tulip field

`tulip_field.py` — A Dutch tulip field at sunrise, with "I love you" in 222 languages drifting over it.

### tulip bouquet

`tulip_bouquet.py` — _(no description)_

### love garden

`love_garden.py` — A blossom garden that says "I love you" in 200+ languages.

## Shared modules

- `love_common.py` — Shared parts of the "I love you" scenes: 222 languages, multilingual text, letter grid, 3D point rendering, captions, HUD, glow, video export and the window loop.
- `daily_common.py` — Shared base for the daily reel series: one scene a day, every one a different idea.
- `export_all.py` — Export reels one at a time, each one split across every CPU core, skipping reels already done.
- `fast_export.py` — Render the 9:16 reel of tulip_bouquet.py in parallel chunks, then join them.

Rendered videos are not stored in the repo; export them locally into `video/`.
