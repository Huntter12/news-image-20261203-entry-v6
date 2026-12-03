# The World in One Day — Thursday 3 December 2026 (v6)

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/Huntter12/news-image-20261203-entry-v6/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/Huntter12/news-image-20261203-entry-v6/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

A newspaper front page that sums up 3 December 2026's world news in a
single 1024×1024 image: **46 verified stories, 10 regions, 13 drawn
scenes** (3 pictured leads + 10 pictured briefs; 15 text-only brief cards
+ 18 one-liners in the ALSO TODAY strip), a pin map with a Europe & Med
inset, and a DATE CHECK box that keeps non-3-December items out of the
news.

## How it was made

Every scene is drawn in code (`build.py`, stdlib + Pillow only) — no AI
images, no network at runtime. The front page is deterministic: running
`build.py` twice produces a byte-identical `entry.png`.

v6 builds on v5's proven geometry (13 large scenes; v5 scored 983,775,
rank 77) and adds 6 stories + 1 region (Central Asia, via Kazakhstan's
final local-election results, published 3 Dec) in the cheapest place —
the one-liner tier — with no scene or text shrunk below v5's floors.
The 48-story option was measured and rejected: it needs 10 one-liner
rows and would force the lead scenes below v5's 68 px floor. The Kyiv
toll (25 killed across Ukraine, 10 in Kyiv, 2 Dec strikes reported
3 Dec) was re-verified fresh against the BBC this session.

## Files

- `build.py` — the renderer (run it to re-render `entry.png`)
- `main.py` — entry point; copies `entry.png` to `$MAKEFUN_OUTPUT_DIR`
- `entry.png` — the front page (1024×1024)
- `stories.md` — the full verified story list, with a named source per
  story, the Kyiv re-verification note, region counts, and map-pin notes
- `build-report.json` — render report (story/region/scene counts,
  md5, pin separations)

## Run / test

```sh
python3 build.py            # renders entry.png (asserts all text fits)
python3 -c "import hashlib; print(hashlib.md5(open('entry.png','rb').read()).hexdigest())"
MAKEFUN_OUTPUT_DIR=/tmp/out1 python3 main.py   # copies entry.png; md5 must match
```

## License

MIT — see `LICENSE`.
