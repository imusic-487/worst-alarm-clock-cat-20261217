# World's Worst Alarm Clock: Wake the Cat

[![make.fun competition](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/imusic-487/worst-alarm-clock-cat-20261217/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/imusic-487/worst-alarm-clock-cat-20261217/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A tiny, exhausted alarm clock rings its bells, crashes a cymbal, shouts
through a megaphone and tickles with a feather — while a giant orange tabby
sleeps blissfully through all of it, one paw plugging its ear, dreaming of
fish. No caption needed.

`main.py` is pure Python 3 standard library (no PIL/numpy): it rasterises
the cartoon scene with scanline shape fills at 2x supersampling, box
downsamples, and writes a deterministic 1024x1024 PNG to
`$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png`). The image contains
no text, letters or numbers — the clock face uses tick marks only.

Run it with:

```sh
python3 main.py
```
