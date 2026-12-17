#!/usr/bin/env python3
"""Verify leadership activity for alliances that host strong (6M+) members.

Roster activity scores are sometimes missing; this fetches live profiles for
every R4/R5 (and the leader) of alliances where at least one roster member has
a profiled top squad >= 6M, so leadership inactivity can be judged from the
player's own last-seen and observation history rather than roster fields alone.

Saves profiles to data/raw/players/ and appends observations to the shared
store (data/history/observations.jsonl).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from store import load_history, ingest  # noqa: E402

API = "https://api.lastasylumtracker.com/v1/players/{uid}?fresh=1"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
STRONG = 6_000_000
SKIP_HOURS = 6

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw", "players")


def api_key() -> str:
    env = os.environ.get("LA_API_KEY")
    if env:
        return env.strip()
    return open(os.path.join(ROOT, ".api_key")).read().strip()


def profile_top(uid: int) -> int | None:
    path = os.path.join(RAW_DIR, f"{uid}.json")
    if not os.path.isfile(path):
        return None
    d = json.load(open(path))
    sq = d.get("squads") or []
    return max((s["power"] for s in sq if s.get("power") is not None), default=0) if sq else 0


def main() -> int:
    key = api_key()
    seen, accumulated = load_history()

    # alliances (from cached rosters) that host at least one profiled 6M+ member
    targets = {}
    for p in sorted(__import__("glob").glob(os.path.join(ROOT, "data", "raw", "alliances", "*.json"))):
        d = json.load(open(p))
        ms = d.get("members") or []
        strong = [m for m in ms if (profile_top(m.get("uid")) or 0) >= STRONG]
        if not strong:
            continue
        tag = os.path.basename(p).split("_", 1)[1].rsplit(".", 1)[0]
        leader = next((m for m in ms if m.get("uid") == d.get("leader_id")), None)
        leads = {m.get("uid"): m for m in ms if (m.get("rank_label") or "").startswith("R4")}
        if leader:
            leads[leader.get("uid")] = leader
        targets[tag] = {
            "rank": int(os.path.basename(p).split("_")[0]),
            "leader_uids": leads,
            "strong": len(strong),
        }

    print(f"alliances hosting 6M+ members: {len(targets)}")
    total = sum(len(t["leader_uids"]) for t in targets.values())
    print(f"leadership profiles to verify: {total}")

    verified = skipped = failed = 0
    for tag, t in sorted(targets.items(), key=lambda kv: kv[1]["rank"]):
        for uid, m in t["leader_uids"].items():
            path = os.path.join(RAW_DIR, f"{uid}.json")
            if os.path.isfile(path) and (time.time() - os.path.getmtime(path)) / 3600 < SKIP_HOURS:
                skipped += 1
                continue
            try:
                req = urllib.request.Request(API.format(uid=uid),
                                             headers={"User-Agent": UA,
                                                      "Authorization": f"Bearer {key}"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    d = json.loads(resp.read())
                with open(path, "w") as f:
                    json.dump(d, f)
                ingest(d, int(uid), seen, accumulated)
                verified += 1
                print(f"  [{tag}] {m.get('nick_name')} ({m.get('rank_label') or 'R5'}): "
                      f"active={m.get('active')} last_seen={d.get('last_seen_at')}")
                time.sleep(0.7)
            except urllib.error.HTTPError as e:
                failed += 1
                print(f"  [{tag}] {m.get('nick_name')}: FAILED HTTP {e.code}", file=sys.stderr)
            except Exception as e:
                failed += 1
                print(f"  [{tag}] {m.get('nick_name')}: FAILED {e!r}", file=sys.stderr)

    print(f"\nverified {verified}, skipped recent {skipped}, failed {failed}")
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
