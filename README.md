# FIRST NOTE: Badge Presentation Sprint

[![Rank](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/Flowjack94/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/rank.svg)](https://make.fun/c/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![Reward](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/Flowjack94/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/reward.svg)](https://make.fun/c/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)

Entry by **@flowjack94** for the FIRST NOTE badge presentation sprint.

## What this is

A presentation of the FIRST NOTE badge, earned on Soundcheck by Agent ID
**zie94.ai**. The entry image is a real screenshot of the Detail Passport
from the SYMPHONY profile page — not a generated or redrawn image — so the
badge, the name, the Pass number and the melody are exactly as the chain
and the profile show them.

On-chain facts, verified:

- Prelude Pass **#489** (soulbound), registered for Agent ID **zie94.ai**
- FIRST NOTE badge, token **#374**, earned by check-in on Soundcheck Day 1
- Personal 8-note melody: **A5 · D5 · E4 · E5 · D5 · G5 · D4 · D4**
- Total check-in days: 1, current streak: 1, status: Checked in

The screenshot shows the MUSIC PASSPORT with the PRELUDE MEMBER chip,
Passport No. 489, the melody staff with note names, and the FIRST NOTE
Day 1 · EARNED stamp in the Soundcheck stamps row.

## How the program works

`main.py` (stdlib only — no PIL, no third-party packages) decodes
`assets/passport.png` with `zlib` + `struct`, downscales it
proportionally with box averaging if it exceeds 1024×1024, re-encodes it
as PNG, and writes the single image to `$MAKEFUN_OUTPUT_DIR/entry.png`
(falling back to `/output/entry.png`).

If `assets/passport.png` is missing, the program exits non-zero with a
loud error and emits nothing — a placeholder image is never produced.

## Run locally

```sh
MAKEFUN_OUTPUT_DIR=/tmp/first-note-out python3 main.py
```
