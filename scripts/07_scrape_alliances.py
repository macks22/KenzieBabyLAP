#!/usr/bin/env python3
"""Recruit scouting, stage 1: scan alliances ranked below the top 15 on server 410.

1. Scrape the public alliance-power leaderboard (lastasylum.gg) -> alliances
   outside the top 15, i.e. ranks 16-86 (lower on the power board = 16 and below).
2. Fetch each alliance roster via the tracker API (1 call per alliance), cached to
   data/raw/alliances/<rank>_<tag>.json (delete one to force a refetch).
3. Filter members on roster data only: level >= 21, power >= 20M, weekly active >= 200.
   Members with a missing weekly activity score are kept in a separate "unknown"
   bucket instead of being discarded silently.
4. Write data/out/recruit_candidates.csv and print per-alliance counts.

Stage 2 (08_fetch_recruits.py) profiles only the candidates to confirm top-squad might.
"""
import csv
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SERVER = 410
TOP_EXCLUDE = 15          # scan alliances outside the top 15 (rank numbers 16-86,
                          # i.e. 16 and below on the power board = weaker than #15)
MIN_LEVEL = 21
MIN_POWER = 16_000_000    # roster pre-filter only; squad might is confirmed by profile.
                          # 16M keeps the band where low-power 6M+ squads can hide
                          # (power-to-squad ratio dips to ~0.17).
MIN_ACTIVE = 200          # weekly activity score (0-2195, resets Monday)

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw", "alliances")
OUT_DIR = os.path.join(ROOT, "data", "out")

ROW_RE = re.compile(
    r'<tr><td class="num muted">(\d+)</td><td[^>]*>[^<]*(?:<[^>]+>)*\s*(?:<a[^>]*>)?\s*'
    r'\[([^\]]+)\]\s*([^<]*?)(?:</a>)?\s*</td><td class="num strong">([\d,]+)</td></tr>',
    re.S)


def api_key() -> str:
    env = os.environ.get("LA_API_KEY")
    if env:
        return env.strip()
    return open(os.path.join(ROOT, ".api_key")).read().strip()


def fetch_leaderboard():
    url = f"https://lastasylum.gg/en/leaderboard/servers/{SERVER}/alliance-power"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    body = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    m = re.search(r"<table class=\"board\">.*?</table>", body, re.S)
    if not m:
        sys.exit("error: alliance table not found on leaderboard page")
    rows = re.findall(r"<tr>(.*?)</tr>", m.group(0), re.S)
    out = []
    for r in rows:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
        if len(cells) < 3:
            continue
        rank = int(re.sub(r"<[^>]+>", "", cells[0]).strip())
        name_cell = re.sub(r"<[^>]+>", "", cells[1]).strip()
        mm = re.match(r"\[([^\]]+)\]\s*(.*)", html.unescape(name_cell))
        if not mm:
            continue
        aid_m = re.search(r"/leaderboard/alliance/(\d+)", cells[1])
        out.append({
            "rank": rank,
            "tag": mm.group(1).strip(),
            "name": mm.group(2).strip(),
            "aid": int(aid_m.group(1)) if aid_m else None,
            "power": int(re.sub(r"[^\d]", "", cells[2])),
        })
    return out


def fetch_roster(tag: str, key: str, aid: int | None = None, fresh: bool = False) -> dict:
    """Look up by tag; on 404/409 (ambiguous or renamed tag) retry by alliance id."""
    qs = "?fresh=1" if fresh else ""

    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                   "Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())

    enc = urllib.parse.quote(tag, safe="")
    try:
        return get(f"https://api.lastasylumtracker.com/v1/alliances/{SERVER}/{enc}{qs}")
    except urllib.error.HTTPError as e:
        if e.code in (404, 409) and aid:
            time.sleep(0.5)
            return get(f"https://api.lastasylumtracker.com/v1/alliances/{aid}{qs}")
        raise


def safe_name(tag: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", tag)


def main() -> int:
    key = api_key()
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    alliances = [a for a in fetch_leaderboard() if a["rank"] > TOP_EXCLUDE]
    print(f"scanning {len(alliances)} alliances ranked {TOP_EXCLUDE + 1}+ "
          f"(of the server's full leaderboard)")

    candidates, per_alliance, failures = [], [], []
    for i, a in enumerate(alliances, 1):
        path = os.path.join(RAW_DIR, f"{a['rank']:02d}_{safe_name(a['tag'])}.json")
        data = None
        max_age = 86400   # refetch cached rosters older than a day
        if os.path.isfile(path):
            data = json.load(open(path))
            if (data.get("age_seconds") or 0) > max_age:
                print(f"[{i}/{len(alliances)}] {a['rank']:>2} [{a['tag']}] stale "
                      f"({data.get('age_seconds'):,}s), refetching live")
                data = None
        if data is None:
            try:
                data = fetch_roster(a["tag"], key, a.get("aid"),
                                    fresh=os.path.isfile(path))
                with open(path, "w") as f:
                    json.dump(data, f)
                time.sleep(0.5)
            except urllib.error.HTTPError as e:
                failures.append((a["rank"], a["tag"], f"HTTP {e.code}"))
                print(f"[{i}/{len(alliances)}] {a['rank']:>2} [{a['tag']}] FAILED HTTP {e.code}",
                      file=sys.stderr)
                continue
            except Exception as e:
                failures.append((a["rank"], a["tag"], repr(e)))
                print(f"[{i}/{len(alliances)}] {a['rank']:>2} [{a['tag']}] FAILED {e!r}",
                      file=sys.stderr)
                continue

        members = data.get("members") or []
        passed = unk = 0
        for m in members:
            lvl = m.get("level") or m.get("lv") or 0
            pw = m.get("power") or 0
            if lvl < MIN_LEVEL or pw < MIN_POWER:
                continue
            act = m.get("active")
            if act is None:
                bucket = "unknown"
                unk += 1
            elif act >= MIN_ACTIVE:
                bucket = "active"
            else:
                continue
            passed += 1
            candidates.append({
                "server": SERVER,
                "alliance_rank": a["rank"],
                "alliance_tag": a["tag"],
                "alliance_name": data.get("name") or a["name"],
                "uid": m.get("uid"),
                "player": m.get("nick_name"),
                "level": lvl,
                "power": pw,
                "weekly_active": act if act is not None else "",
                "daily_honor": m.get("daily_honor") or "",
                "daily_tech": m.get("daily_tech") or "",
                "kills": m.get("kills") or "",
                "x": m.get("x"),
                "y": m.get("y"),
                "activity_bucket": bucket,
            })
        per_alliance.append({
            "rank": a["rank"], "tag": a["tag"], "name": a["name"],
            "members": len(members), "candidates": passed, "active": passed - unk,
            "unknown": unk,
        })

    candidates.sort(key=lambda c: c["power"], reverse=True)
    fields = ["server", "alliance_rank", "alliance_tag", "alliance_name", "uid",
              "player", "level", "power", "weekly_active", "daily_honor",
              "daily_tech", "kills", "x", "y", "activity_bucket"]
    out_csv = os.path.join(OUT_DIR, "recruit_candidates.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(candidates)

    print(f"\n{'rank':>4} {'tag':<8} {'members':>7} {'cand':>5} {'active':>6} {'unknown':>7}  name")
    for p in per_alliance:
        flag = "" if p["members"] else "  <- EMPTY ROSTER"
        print(f"{p['rank']:>4} {p['tag']:<8} {p['members']:>7} {p['candidates']:>5} "
              f"{p['active']:>6} {p['unknown']:>7}  {p['name']}{flag}")

    act = sum(1 for c in candidates if c["activity_bucket"] == "active")
    unk = len(candidates) - act
    print(f"\nTotal candidates: {len(candidates)} ({act} active>=200, {unk} activity unknown)")
    print(f"Written: {out_csv}")
    if failures:
        print(f"\nFailures: {failures}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
