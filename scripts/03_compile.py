#!/usr/bin/env python3
"""Compile the Kingdom War dataset: top 20 players per server by top-squad might.

Inputs:
  data/candidates_<server>.csv   candidate pool (rank by total hero might)
  data/raw/squads/<uid>.json     all-squad data from the tracker API

Outputs (data/out/):
  kingdom_war_<server>_top20.csv       player + squad mights (main deliverable)
  kingdom_war_squads_detail.csv        one row per squad incl. hero composition
  summary.md                           quick human-readable overview
"""
import csv
import datetime
import json
import os
import sys

SERVERS = [410, 409]
TOP_N_OUT = 20
SLOT_LABEL = {1: "squad1_might", 2: "squad2_might", 3: "squad3_might", 4: "squad4_might"}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYERS_DIR = os.path.join(ROOT, "data", "raw", "players")   # live ?fresh=1 responses
SQUADS_DIR = os.path.join(ROOT, "data", "raw", "squads")     # cached /squads responses
OUT_DIR = os.path.join(ROOT, "data", "out")


def load_candidates(server: int) -> dict[int, dict]:
    path = os.path.join(ROOT, "data", f"candidates_{server}.csv")
    with open(path) as f:
        return {int(r["uid"]): r for r in csv.DictReader(f)}


def load_squads(uid: int) -> dict | None:
    """Prefer a live player response (data/raw/players) over a cached squads
    response (data/raw/squads); both carry the same squad structure."""
    for d in (PLAYERS_DIR, SQUADS_DIR):
        path = os.path.join(d, f"{uid}.json")
        if os.path.isfile(path):
            with open(path) as f:
                return json.load(f)
    return None


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    main_rows, detail_rows, summary_lines = [], [], []
    all_rows = []   # every candidate, for the 100-player distribution chart
    summary_lines.append("# Kingdom War 410 vs 409 — top players by top-squad might\n")
    problems = []

    for server in SERVERS:
        candidates = load_candidates(server)
        # Only candidates whose squad data was fetched (top-40 window from 02)
        # participate in ranking; the rest are outside the candidate window.
        fetched = {u: c for u, c in candidates.items() if load_squads(u) is not None}
        skipped = len(candidates) - len(fetched)
        players = []
        for uid, cand in fetched.items():
            sq = load_squads(uid)
            squads = sq.get("squads") or []
            if not squads:
                problems.append(f"server {server}: {cand['name']} (uid {uid}) returned 0 squads "
                                f"(untracked or profile private)")
                continue
            mights = {s["squad"]: s["power"] for s in squads if s.get("power") is not None}
            top = max(mights.values()) if mights else 0
            heroes_by_squad = {s["squad"]: s.get("heroes") or [] for s in squads}
            players.append({
                "uid": uid, "name": sq.get("nick") or cand["name"],
                # Live game alliance (from the ?fresh=1 player response) beats the
                # leaderboard tag, which can lag by weeks.
                "tag": sq.get("alliance_abbr") or cand["tag"],
                "tag_live": bool(sq.get("alliance_abbr")),
                "server": server, "top_squad_might": top,
                "mights": mights, "heroes": heroes_by_squad,
                "total_hero_might": int(cand["total_hero_might"]),
            })

        players.sort(key=lambda p: p["top_squad_might"], reverse=True)
        top20 = players[:TOP_N_OUT]

        for rank, p in enumerate(players, 1):
            all_rows.append({
                "server": server, "rank": rank, "player": p["name"], "tag": p["tag"],
                "uid": p["uid"], "top_squad_might": p["top_squad_might"],
                "squads": len(p["mights"]), "total_hero_might": p["total_hero_might"],
            })
        if skipped:
            summary_lines.append(
                f"\n_{skipped} candidates beyond the top-{len(fetched)} hero-might window "
                f"were not fetched (quota economy)._")

        summary_lines.append(f"\n## Server {server} — top 20 by top-squad might\n")
        summary_lines.append("| # | Player | Tag | Top squad | S1 | S2 | S3 | S4 |")
        summary_lines.append("|---|--------|-----|-----------|----|----|----|----|")

        for rank, p in enumerate(top20, 1):
            m = p["mights"]
            row = {
                "server": server, "rank": rank, "player": p["name"], "tag": p["tag"],
                "uid": p["uid"], "top_squad_might": p["top_squad_might"],
            }
            for slot in (1, 2, 3, 4):
                row[SLOT_LABEL[slot]] = m.get(slot, "")
            row["total_hero_might"] = p["total_hero_might"]
            main_rows.append(row)
            summary_lines.append(
                f"| {rank} | {p['name']} | [{p['tag']}] " if p["tag"] else f"| {rank} | {p['name']} |  "
            )
            summary_lines[-1] += f"| {p['top_squad_might']:,} | " + " | ".join(
                f"{m.get(s, 0):,}" for s in (1, 2, 3, 4)) + " |"

            for slot in (1, 2, 3, 4):
                hs = p["heroes"].get(slot) or []
                if slot not in m and not hs:
                    continue
                detail_rows.append({
                    "server": server, "rank": rank, "player": p["name"], "uid": p["uid"],
                    "squad": slot, "squad_might": m.get(slot, ""),
                    "heroes": "; ".join(
                        f"{h['name']} T{h['tier']} lv{h['lv']}"
                        + (f" star{h['star']}" if h.get("star") else "")
                        + (f" hon{h['honor']}" if h.get("honor") else "")
                        for h in hs),
                    "soldiers": next((s["soldiers"] for s in squads if s["squad"] == slot), "")
                    if False else "",
                })

    # fix soldiers per squad properly (re-walk raw file per detail row)
    for r in detail_rows:
        sq = load_squads(r["uid"])
        for s in (sq.get("squads") or []):
            if s["squad"] == r["squad"]:
                r["soldiers"] = s.get("soldiers", "")

    main_fields = ["server", "rank", "player", "tag", "uid", "top_squad_might",
                   "squad1_might", "squad2_might", "squad3_might", "squad4_might",
                   "total_hero_might"]
    with open(os.path.join(OUT_DIR, "kingdom_war_top20_both_servers.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=main_fields)
        w.writeheader()
        w.writerows(main_rows)

    detail_fields = ["server", "rank", "player", "uid", "squad", "squad_might",
                     "soldiers", "heroes"]
    with open(os.path.join(OUT_DIR, "kingdom_war_squads_detail.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=detail_fields)
        w.writeheader()
        w.writerows(detail_rows)

    all_fields = ["server", "rank", "player", "tag", "uid", "top_squad_might",
                  "squads", "total_hero_might"]
    with open(os.path.join(OUT_DIR, "kingdom_war_all_100.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=all_fields)
        w.writeheader()
        w.writerows(all_rows)

    if problems:
        summary_lines.append("\n## Data issues\n")
        summary_lines.extend(f"- {p}" for p in problems)

    summary_lines.append(f"\n_Generated {datetime.datetime.now():%Y-%m-%d %H:%M} "
                         f"from lastasylum.gg (candidates) + lastasylumtracker.com (squads)._")
    with open(os.path.join(OUT_DIR, "summary.md"), "w") as f:
        f.write("\n".join(summary_lines) + "\n")

    print(f"wrote {len(main_rows)} main rows, {len(detail_rows)} detail rows -> {OUT_DIR}")
    for p in problems:
        print(f"NOTE: {p}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
