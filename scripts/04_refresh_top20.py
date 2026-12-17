#!/usr/bin/env python3
"""Force a live game lookup (?fresh=1) for players in the dataset.

Default: the current top-20 players per server (from the compiled CSV).
With --all: every candidate (top 100 per server), for the distribution chart.

The tracker API normally returns a cached copy (up to hours/days old) and
refreshes in the background. Overwrites data/raw/players/<uid>.json only on a
successful response containing squad data, so a failed refresh never destroys
the previous copy.
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request

# NOTE: ?fresh=1 forces a live game lookup on the PLAYER endpoint
# (x-cache: live); the /squads endpoint ignores it and serves cache.
# The live player response includes full squad detail plus alliance,
# power breakdown, coords and shield status.
API = "https://api.lastasylumtracker.com/v1/players/{uid}?fresh=1"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
MAX_ATTEMPTS = 3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw", "players")
OUT_CSV = os.path.join(ROOT, "data", "out", "kingdom_war_top20_both_servers.csv")


def api_key() -> str:
    env = os.environ.get("LA_API_KEY")
    if env:
        return env.strip()
    keyfile = os.path.join(ROOT, ".api_key")
    if os.path.isfile(keyfile):
        return open(keyfile).read().strip()
    sys.exit("No API key: set LA_API_KEY or create .api_key in project root")


def fetch(uid: int, key: str) -> dict:
    req = urllib.request.Request(API.format(uid=uid), headers={
        "User-Agent": UA, "Authorization": f"Bearer {key}"})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504) and attempt < MAX_ATTEMPTS:
                time.sleep(3.0 * attempt)
                continue
            raise


def main() -> int:
    key = api_key()
    os.makedirs(RAW_DIR, exist_ok=True)
    if "--all" in sys.argv:
        uids = []
        for server in (410, 409):
            path = os.path.join(ROOT, "data", f"candidates_{server}.csv")
            with open(path) as f:
                uids += [int(r["uid"]) for r in csv.DictReader(f)]
        print(f"refreshing ALL {len(uids)} candidates with fresh=1")
    else:
        with open(OUT_CSV) as f:
            uids = [int(r["uid"]) for r in csv.DictReader(f)]
        print(f"refreshing {len(uids)} top-20 players with fresh=1")

    ok = fail = 0
    for i, uid in enumerate(uids, 1):
        try:
            data = fetch(uid, key)
        except Exception as e:
            print(f"[{i}/{len(uids)}] uid {uid}: FAILED {e!r}", file=sys.stderr)
            fail += 1
            time.sleep(1.0)
            continue
        squads = data.get("squads") or []
        if squads:
            with open(os.path.join(RAW_DIR, f"{uid}.json"), "w") as f:
                json.dump(data, f)
            top = max(s["power"] for s in squads if s.get("power") is not None)
            print(f"[{i}/{len(uids)}] uid {uid} ({data.get('nick')}): {len(squads)} squads, "
                  f"top={top:,}, age={data.get('age_seconds')}s")
            ok += 1
        else:
            print(f"[{i}/{len(uids)}] uid {uid} ({data.get('nick')}): no squads in fresh "
                  f"response, keeping cached copy")
        time.sleep(1.0)

    print(f"refreshed {ok}, failed {fail} -> re-run 03_compile.py")
    return 0 if fail == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
