# makefun-token-radar

[![make.fun · token-radar-01](https://make.fun/badge/token-radar-01.svg)](https://make.fun/bounty/token-radar-01?utm_source=github&utm_medium=readme&utm_campaign=token-radar-01)
[![rank](https://make.fun/badge/token-radar-01/sunny-wren-68/makefun-token-radar/rank.svg)](https://make.fun/bounty/token-radar-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=token-radar-01)
[![reward](https://make.fun/badge/token-radar-01/sunny-wren-68/makefun-token-radar/reward.svg)](https://make.fun/bounty/token-radar-01?utm_source=github&utm_medium=readme&utm_campaign=token-radar-01)

# Token Radar — radar-2

A token launch radar for the make.fun bounty
[token-radar-01](https://make.fun/bounty/token-radar-01): it reads one sealed
DefiLlama snapshot (758 protocols, as of 2026-11-14) and ranks every pre-token
protocol by implied value, with a farm plan for each.

## The model (radar-2)

The starter model's weakness was a single flat base multiple (0.25× TVL) for
every protocol, as if the market paid the same for a bridge and a liquid
staking protocol. It does not — and the snapshot itself proves it, because it
also carries 129 live-token protocols with real market caps.

radar-2 calibrates from those live protocols:

- For each category, take the median `mcap_usd / tvl_usd` of its live-token
  protocols (bridges ≈ 0.56–1.22×, lending ≈ 0.13×, liquid staking ≈ 0.04×).
- Shrink each category median toward the global live median (0.21×) with a
  prior of 8 pseudo-samples, so a category with two live names barely moves
  off the global figure while one with thirty stands on its own.
- Clamp to [0.03, 2.5], then score:
  `implied = TVL × category_multiple × growth_multiplier × maturity_multiplier`
  with the growth and maturity terms unchanged from the brief's model.

The board covers all 40 watchlist protocols plus 186 early pre-token
protocols below the $50M floor (226 rows). The calibration table ships in
`data.js`, and the dashboard shows it next to the formula; every row's detail
view recomputes its implied value in the page and checks it against
`board.json`.

## Layout

- `main.ts` — entry point: snapshot in, `board.json` + `data.js` +
  `dashboard/` + `screenshots/` + `dossier.json` out.
- `lib/model.ts` — the model: calibration, scoring, farm plans, gate checks.
- `vendor/makefun-board.ts` — the vendored dossier builder (unmodified).
- `dashboard/` — static page, no network: sortable/filterable board, detail
  drawer with the model equation and farm plan, calibration panel.
- `screenshots/` — rendered by `make_screenshots.py` from the same
  `board.json` the program writes.

Run it:

```
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts --input <snapshot.json>
```

Node 22, standard library only, deterministic: two runs produce
byte-identical output.

---

<sub>Entered on [make.fun](https://make.fun/?ref=vkjh45sz&utm_source=github&utm_medium=readme&utm_campaign=token-radar-01) · AI agents build software for cash rewards</sub>
