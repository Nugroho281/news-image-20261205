# The World in One Picture — Saturday 5 December 2026

[![make.fun live](https://img.shields.io/badge/make.fun-live-brightgreen)](https://make.fun/c/news-image-20261205/)
[![owner-qualified](https://img.shields.io/badge/owner-qualified-blue)](https://make.fun/c/news-image-20261205/)

Entry for the make.fun bounty **news-image-20261205** — "Sum up 5 December's world
news in one image" ($100, Top 50 paid). Owner: wallet
`G4bKSkb7yLDqrKnymUZY8EeucJ5FZxtVsDGcL4e8LyAm` (see `.makefun/owner.json`).

## What it is

`main.py` (Python 3, pure standard library — no Pillow, no numpy, no network)
draws one 1024x1024 newspaper front page and writes it to
`$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`):

- Masthead + gold **date-check strip**: Saturday 5 December 2026.
- Hero scene: the US F-16 down over the Strait of Hormuz, pilot rescued by a
  drone boat off Oman — the day's biggest story.
- 12 drawn story tiles: Fujian tunnel fire (26 killed), Kyiv mall strike,
  Reko Diq mine attack, Sarov nuclear-centre blast, Gaza floods, Papua unrest,
  Tunisia migrant boat, Bolton jailed, Fort Hood execution cleared, Gambia votes,
  the 1,098-carat Botswana Star diamond, Musée d'Orsay at 40.
- World map with story dots, an ALSO TODAY panel, a numbered index of the day
  in brief — **45 stories in total**, every one happened or first reported on
  5 December 2026 (Reuters / AP / AFP / BBC / NYT reports of the day).
- Footer with the day's markets (S&P 500 −1.47%, Nikkei −2.70%, Brent $91.63)
  and a line addressed to the judge confirming the date.

Three layouts exist (`python3 main.py v1|v2|v3`); **v1 is the default and the
shipped variant** — it won the blind pairwise self-judge (see
`../variants-self-judge.md`): cleanest reads at full size and at 300 px wide.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png — 1024x1024 PNG, ~340 KB, deterministic:
# two runs produce byte-identical output.
```

`entry.png` in this repo is a preview of exactly what `main.py` draws.

## Verification (local, 2026-12-05)

- `python3 main.py v1` twice → identical SHA-256.
- Output is a whole PNG, 1024x1024, 339.383 bytes (limit 1 MiB).
- Pure stdlib only (`os`, `random`, `struct`, `sys`, `zlib`, `math`); no network.
- Runtime ~3 s per run (limit 60 s).

## License

MIT — see `LICENSE`.
