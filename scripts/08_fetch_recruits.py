#!/usr/bin/env python3
"""Recruit scouting, stage 2: profile candidates, confirm squads, accumulate history.

For each candidate in data/out/recruit_candidates.csv:
  - GET /v1/players/{uid}?fresh=1 (live), saved to data/raw/players/<uid>.json
  - observations are appended to data/history/observations.jsonl (see store.py)
  - Saturday-morning KvK signal: power/kills change 09:00-14:00 ET

Writes data/out/recruit_shortlist.csv: candidates with top-squad might >= 6.5M.

Options:
  --skip-recent-hours N   skip profiles whose raw file is younger than N hours
"""
import csv
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from store import load_history, ingest, recent_saturdays, kvk_stats  # noqa: E402

API = "https://api.lastasylumtracker.com/v1/players/{uid}?fresh=1"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
MIN_SQUAD = 6_500_000

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND_CSV = os.path.join(ROOT, "data", "out", "recruit_candidates.csv")
OUT_CSV = os.path.join(ROOT, "data", "out", "recruit_shortlist.csv")
RAW_DIR = os.path.join(ROOT, "data", "raw", "players")


def api_key() -> str:
    env = os.environ.get("LA_API_KEY")
    if env:
        return env.strip()
    return open(os.path.join(ROOT, ".api_key")).read().strip()


def main() -> int:
    key = api_key()
    os.makedirs(RAW_DIR, exist_ok=True)
    skip_h = 0.0
    if "--skip-recent-hours" in sys.argv:
        skip_h = float(sys.argv[sys.argv.index("--skip-recent-hours") + 1])

    with open(CAND_CSV) as f:
        cands = list(csv.DictReader(f))
    print(f"profiling {len(cands)} candidates (fresh), skip if younger than {skip_h}h")

    seen, accumulated = load_history()
    sats = recent_saturdays(datetime.datetime.now(datetime.timezone.utc))
    print("KvK Saturdays evaluated:", [s.strftime("%Y-%m-%d") for s in sats])

    rows, failures, skipped = [], [], 0
    for i, c in enumerate(cands, 1):
        uid = int(c["uid"])
        path = os.path.join(RAW_DIR, f"{uid}.json")
        if skip_h and os.path.isfile(path):
            age_h = (time.time() - os.path.getmtime(path)) / 3600
            if age_h < skip_h:
                skipped += 1
                d = json.load(open(path))
            else:
                d = None
        else:
            d = None

        fetched = False
        if d is None:
            try:
                req = urllib.request.Request(API.format(uid=uid),
                                             headers={"User-Agent": UA,
                                                      "Authorization": f"Bearer {key}"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    d = json.loads(resp.read())
                with open(path, "w") as f:
                    json.dump(d, f)
                fetched = True
            except Exception as e:
                failures.append((uid, c["player"], repr(e)))
                print(f"[{i}/{len(cands)}] {c['player']}: FAILED {e!r}", file=sys.stderr)
                time.sleep(1.0)
                continue

        merged = ingest(d, uid, seen, accumulated)
        kvk = kvk_stats(merged, sats)
        last = kvk[-1] if kvk else None

        squads = d.get("squads") or []
        mights = {s["squad"]: s["power"] for s in squads if s.get("power") is not None}
        top = max(mights.values()) if mights else 0
        if i <= 15 or i % 40 == 0:
            print(f"[{i}/{len(cands)}] {d.get('nick')}: top={top/1e6:.2f}M "
                  f"kvk={(last['date'] + ' %+.1fM' % (last['power_delta'] / 1e6)) if last else 'n/a'}")
        if top < MIN_SQUAD:
            continue
        rows.append({
            "player": d.get("nick") or c["player"],
            "uid": uid,
            "level": d.get("level"),
            "power": d.get("power"),
            "current_alliance": d.get("alliance_abbr") or "",
            "scanned_alliance": c["alliance_tag"],
            "scanned_alliance_rank": c["alliance_rank"],
            "top_squad_might": top,
            "s2_might": mights.get(2, ""),
            "s3_might": mights.get(3, ""),
            "squads": len(squads),
            "weekly_active": c["weekly_active"],
            "kills": d.get("kills"),
            "x": d.get("x"),
            "y": d.get("y"),
            "kvk_date": last["date"] if last else "",
            "kvk_power_delta": last["power_delta"] if last else "",
            "kvk_kills_delta": last["kills_delta"] if last else "",
            "kvk_participated": ("yes" if last["participated"] else "no") if last else "unknown",
        })
        if fetched:
            time.sleep(0.7)

    rows.sort(key=lambda r: r["top_squad_might"], reverse=True)
    fields = ["player", "uid", "level", "power", "current_alliance", "scanned_alliance",
              "scanned_alliance_rank", "top_squad_might", "s2_might", "s3_might",
              "squads", "weekly_active", "kills", "x", "y", "kvk_date",
              "kvk_power_delta", "kvk_kills_delta", "kvk_participated"]
    with open(OUT_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    print(f"\nskipped {skipped} recent profiles; shortlist: {len(rows)} players "
          f"with top squad >= {MIN_SQUAD/1e6:.1f}M -> {OUT_CSV}")
    done = sum(1 for r in rows if r["kvk_participated"] in ("yes", "no"))
    yes = sum(1 for r in rows if r["kvk_participated"] == "yes")
    print(f"KvK signal resolved for {done}; participated last Saturday: {yes}")
    if failures:
        print(f"failures: {failures}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
