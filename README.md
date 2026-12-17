# KenzieBabyLAP — Kingdom War 410 vs 409 briefing + recruit scouting

This repo holds both the published pages and the generator code that builds
them.

## Repo layout

| Path | What |
|---|---|
| `index.html`, `kvk-409-261212.html` | the war briefing page (same page at two URLs) |
| `recruits.html` | the recruit-targets page |
| `elixir-scramble.html` | Elixir Scramble role guide (Language + Role selectors; inline I18N dictionary ready for translations) |
| `scripts/` | generators 01–11 + `store.py` (shared observation store) + `06_publish_pages.sh` |
| `data/candidates_*.csv` | leaderboard snapshots (top 100 per kingdom by total hero might) |
| `data/history/observations.jsonl` | append-only observation store — grows past the API's rolling 40-entry history on every fetch |
| `data/out/*.csv`, `data/out/summary.md` | compiled dataset snapshots |

Not committed (see `.gitignore`): `.api_key` (the tracker API key), `data/raw/`
(raw API dumps, regenerable), local render previews.

Live site: https://macks22.github.io/KenzieBabyLAP/kvk-409-261212.html
(recruits: https://macks22.github.io/KenzieBabyLAP/recruits.html ·
Elixir Scramble role guide: https://macks22.github.io/KenzieBabyLAP/elixir-scramble.html)

## Data sources

| What | Where | Auth |
|---|---|---|
| Candidate pool: top 100 players per kingdom by total hero might; alliance power rankings | [lastasylum.gg](https://lastasylum.gg/en) leaderboards (public, server-rendered) | none |
| Squad mights, slots, hero compositions, player history, alliance rosters | [Last Asylum Tracker API](https://api.lastasylumtracker.com/docs) | API key in `.api_key` (`lap_…`, free tier 1,000 req/day) |

UIDs match between the two sites (verified against player power). The tracker
is a fan site, unaffiliated with lastasylum.gg. The tracker reports squad
strength as **power** — equivalent to in-game squad might.

## Ranking method (war briefing)

1. Take the top 100 per server by **total hero might** as the candidate pool.
2. Fetch each candidate's squads; compute **top-squad might = strongest of the
   four squad slots**.
3. Rank by that and take the top 20 per server.

Analysis focus: fourth squads are out of scope; third squads matter only above
7M. Ranking is top-squad might.

## Pipeline

Run from the repo root (create `.api_key` with the tracker API key first;
`data/raw/` and derived folders are created on demand):

```bash
# war briefing
python3 -I scripts/01_scrape_leaderboards.py   # candidate pools -> data/candidates_<server>.csv
python3 -I scripts/02_fetch_squads.py          # squad data for candidates -> data/raw/squads/
python3 -I scripts/03_compile.py               # rankings -> data/out/*.csv + summary.md
python3 -I scripts/04_refresh_top20.py         # force live (?fresh=1) data for top-20
python3 -I scripts/04_refresh_top20.py --all   # ...or all 200 candidates (distribution chart)
python3 -I scripts/03_compile.py               # recompile with the live data
python3 -I scripts/05_build_artifact.py        # briefing page -> data/out/*.html

# recruit scouting (alliances outside the top 15; ranks 16-86)
python3 -I scripts/07_scrape_alliances.py      # rosters -> data/raw/alliances/, data/out/recruit_candidates.csv
python3 -I scripts/08_fetch_recruits.py        # live profiles + KvK signal -> data/out/recruit_shortlist.csv, appends history
python3 -I scripts/10_verify_leaders.py        # live profiles for R4/R5s of alliances holding 6M+ members
python3 -I scripts/11_alliance_health.py       # health + opportunity scores -> data/out/alliance_health.csv, recruit_opportunities.csv
python3 -I scripts/09_build_recruits_page.py   # recruits page -> data/out/recruits*.html

# publish (copies data/out pages to the repo root, commits and pushes)
bash scripts/06_publish_pages.sh
```

### Recruit pipeline notes

- Roster scan filters on level ≥21, power ≥16M (pre-filter only), weekly active
  ≥200 — 1 API call per alliance. Stale cached rosters (>24h) are force-refreshed
  with `?fresh=1`.
- Stage 2 profiles each candidate live and confirms top-squad might ≥6.5M.
- **History accumulation:** every profile fetch appends its 40-entry history
  (plus a current snapshot) to `data/history/observations.jsonl`, append-only and
  deduplicated by observation id. The API's history is a rolling 40 observations
  (~1–2 weeks); the local store grows coverage on every run.
- **KvK signal:** compare the last observation before Saturday 09:00 ET with the
  first in the following 5 hours; a ≥2M power drop or ≥25k kill gain flags
  participation. Baseline observations older than 24h are ignored. Absence of a
  signal does not prove absence.
- **Alliance health:** member inactivity share (weekly active <200 among
  reporting), leadership inactivity (R4/R5 + leader), strong members
  (roster-joined profiles with 6M+ top squads). Leaders without roster activity
  are verified via live profile + 7-day kill trend from accumulated history.
- **Opportunity score:** top squad × (1 + member-inactivity share) × (1 +
  inactive-leader ratio) × role weight (R1/R2 1.0, R3 0.9, R4 0.7, R5 0.5).
- **Roster dedupe:** the alliance power leaderboard reorders between scrapes, so
  rosters are deduplicated by `union_id` (newest file wins). Membership comes
  from the fresh roster — a profile's `alliance_abbr` can lag by a day.
- **Shortlist slider:** the recruits table is built from the full 6M+ pool and
  filtered client-side by a squad-might slider (default 6.5M, down to 6M).

### API gotchas

- `?fresh=1` forces a live game lookup on `GET /v1/players/{uid}` (which also
  returns the full `squads` array and the 40-entry `history`) and on
  `GET /v1/alliances/{server}/{tag}`. The `/v1/players/{uid}/squads` endpoint
  ignores it and serves cache.
- lastasylum.gg leaderboard alliance tags lag the game; live profile
  `alliance_abbr` / fresh rosters win.

## Outputs (`data/out/`)

- `kingdom_war_top20_both_servers.csv` — main briefing dataset: player, tag,
  top-squad might, S1–S4 mights, total hero might
- `kingdom_war_all_100.csv` — all 100 candidates per server with top-squad might
- `kingdom_war_squads_detail.csv` — one row per squad incl. hero composition
- `recruit_candidates.csv` — roster-filtered candidates
- `recruit_shortlist.csv` — confirmed 6.5M+ recruits with KvK signal
- `recruit_opportunities.csv` — 6M+ players with role, alliance health, score
- `alliance_health.csv` — per-alliance health metrics
- `summary.md` — top-20 tables in markdown

## Publishing

- Canonical war link: https://macks22.github.io/KenzieBabyLAP/kvk-409-261212.html
  (`index.html` is kept in sync so the root URL works too)
- Recruits: https://macks22.github.io/KenzieBabyLAP/recruits.html
- Pages carry Open Graph tags, so Discord shows a title card for the link.
- `bash scripts/06_publish_pages.sh` copies the generated standalone pages from
  `data/out/` to the repo root and pushes.
