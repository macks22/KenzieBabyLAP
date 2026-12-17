#!/usr/bin/env python3
"""Fetch all-squad data for the candidate pool via the Last Asylum Tracker API.

For each of the top N candidates (by total hero might) per server, calls
GET /v1/players/{uid}/squads and stores the raw JSON in data/raw/squads/{uid}.json.

Idempotent: existing files are skipped, so it can be re-run safely to fill in
misses. The API key is read from $LA_API_KEY or .api_key in the project root.
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.lastasylumtracker.com/v1/players/{uid}/squads"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
TOP_N = 100         # candidates per server: full leaderboard depth. Anyone
                    # outside it has total hero might < ~12.2M, so a top squad
                    # above the ~10M top-20 threshold would require >83% of all
                    # hero might concentrated in 5 heroes — not a real case.
SLEEP = 0.5         # seconds between calls, to be polite
MIN_QUOTA_LEFT = 20 # abort before eating into this
MAX_ATTEMPTS = 3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw", "squads")


def api_key() -> str:
    env = os.environ.get("LA_API_KEY")
    if env:
        return env.strip()
    keyfile = os.path.join(ROOT, ".api_key")
    if os.path.isfile(keyfile):
        return open(keyfile).read().strip()
    sys.exit("No API key: set LA_API_KEY or create .api_key in project root")


def load_candidates() -> list[int]:
    uids = []
    for server in (410, 409):
        path = os.path.join(ROOT, "data", f"candidates_{server}.csv")
        with open(path) as f:
            rows = list(csv.DictReader(f))
        uids += [int(r["uid"]) for r in rows[:TOP_N]]
    return uids


def fetch(uid: int, key: str) -> dict:
    url = API.format(uid=uid)
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Authorization": f"Bearer {key}",
    })
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504) and attempt < MAX_ATTEMPTS:
                time.sleep(2.0 * attempt)
                continue
            raise
    raise RuntimeError("unreachable")


def main() -> int:
    key = api_key()
    os.makedirs(RAW_DIR, exist_ok=True)
    uids = load_candidates()
    todo = [u for u in uids if not os.path.isfile(os.path.join(RAW_DIR, f"{u}.json"))]
    print(f"{len(uids)} candidates, {len(todo)} to fetch")

    done = missing = 0
    quota_left = None
    for i, uid in enumerate(todo, 1):
        if quota_left is not None and quota_left < MIN_QUOTA_LEFT:
            print(f"aborting: quota down to {quota_left}", file=sys.stderr)
            return 1
        try:
            data = fetch(uid, key)
        except Exception as e:
            print(f"[{i}/{len(todo)}] uid {uid}: FAILED {e!r}", file=sys.stderr)
            missing += 1
            continue
        with open(os.path.join(RAW_DIR, f"{uid}.json"), "w") as f:
            json.dump(data, f)
        done += 1
        q = data.get("quota") or {}
        if "remaining" in q:
            quota_left = q["remaining"]
        n_sq = len(data.get("squads") or [])
        print(f"[{i}/{len(todo)}] uid {uid} ({data.get('nick')}): "
              f"{n_sq} squads, cached={data.get('cached')}, "
              f"quota_left={quota_left}")
        time.sleep(SLEEP)

    print(f"done: {done} fetched, {missing} failed, {len(todo) - done - missing} skipped-existing-this-run")
    return 0 if missing == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
