#!/usr/bin/env python3
"""Shared helpers: append-only observation store + KvK participation signal.

Used by 08_fetch_recruits.py and 10_verify_leaders.py. The store at
data/history/observations.jsonl accumulates observations across runs so
coverage grows past the tracker API's rolling 40-entry history.
"""
import datetime
import json
import os
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST_DIR = os.path.join(ROOT, "data", "history")
HIST_FILE = os.path.join(HIST_DIR, "observations.jsonl")

ET = ZoneInfo("America/New_York")
KvK_WINDOW_START_H = 9     # Saturday 09:00 ET
KvK_WINDOW_LEN_H = 5
BASELINE_MAX_AGE_H = 24
DROP_FLAG = -2_000_000     # >=2M power drop counts as participation
KILLS_FLAG = 25_000        # or >=25k kills gain


def obs_key(o: dict) -> str:
    if o.get("id") is not None:
        return f"{o.get('player_id')}:{o['id']}"
    return f"{o.get('player_id')}:{round(o.get('observed_at', 0))}"


def load_history() -> tuple[set[str], dict[int, list[dict]]]:
    seen, by_uid = set(), {}
    if os.path.isfile(HIST_FILE):
        with open(HIST_FILE) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                o = json.loads(line)
                seen.add(obs_key(o))
                by_uid.setdefault(o["player_id"], []).append(o)
    return seen, by_uid


def append_observations(new_obs: list[dict]):
    os.makedirs(HIST_DIR, exist_ok=True)
    if not new_obs:
        return
    with open(HIST_FILE, "a") as f:
        for o in new_obs:
            f.write(json.dumps(o) + "\n")


def ingest(d: dict, uid: int, seen: set[str], accumulated: dict) -> list[dict]:
    """Append deduped history + current snapshot; return merged observations."""
    new_obs = []
    for h in d.get("history") or []:
        h["player_id"] = h.get("player_id") or uid
        k = obs_key(h)
        if k not in seen:
            seen.add(k)
            new_obs.append(h)
    snap = {k: d.get(k) for k in ("nick", "power", "level", "kills", "union_abbr")}
    snap.update({"player_id": uid, "id": None, "observed_at": time.time(),
                 "source": "profile_snapshot"})
    k = f"{uid}:snap:{round(snap['observed_at'])}"
    if k not in seen:
        seen.add(k)
        new_obs.append(snap)
    append_observations(new_obs)

    merged = {(o.get("id") if o.get("id") is not None else round(o["observed_at"])): o
              for o in accumulated.get(uid, [])}
    for o in (d.get("history") or []) + new_obs:
        o.setdefault("player_id", uid)
        merged[(o.get("id") if o.get("id") is not None else round(o["observed_at"]))] = o
    return list(merged.values())


def recent_saturdays(now: datetime.datetime, lookback: int = 4) -> list[datetime.datetime]:
    d = now.date()
    sats = []
    for i in range(0, 7 * lookback + 7):
        day = d - datetime.timedelta(days=i)
        if day.weekday() == 5:
            sats.append(datetime.datetime(day.year, day.month, day.day,
                                          KvK_WINDOW_START_H, 0, tzinfo=ET))
    return sats[:lookback]


def kvk_stats(obs: list[dict], sats: list[datetime.datetime]) -> list[dict]:
    obs = sorted(obs, key=lambda o: o["observed_at"])
    out = []
    for w0 in sats:
        w1 = w0 + datetime.timedelta(hours=KvK_WINDOW_LEN_H)
        before = [o for o in obs if datetime.datetime.fromtimestamp(o["observed_at"], ET) <= w0]
        after = [o for o in obs
                 if w0 <= datetime.datetime.fromtimestamp(o["observed_at"], ET) <= w1]
        if not before or not after:
            continue
        b, a = before[-1], after[0]
        if w0.timestamp() - b["observed_at"] > BASELINE_MAX_AGE_H * 3600:
            continue
        drop = (a.get("power") or 0) - (b.get("power") or 0)
        kills = (a.get("kills") or 0) - (b.get("kills") or 0)
        out.append({
            "date": w0.date().isoformat(),
            "power_delta": drop,
            "kills_delta": kills,
            "participated": drop <= DROP_FLAG or kills >= KILLS_FLAG,
        })
    return out


def load_rosters() -> dict[int, dict]:
    """Roster files deduplicated by alliance id (union_id), newest file wins.

    The alliance leaderboard reorders between scrapes, so rank-based filenames
    can leave duplicated rosters under old and new ranks. The stored JSON has
    no stable id at the top level except union_id, which matches the game's
    alliance id used by lastasylum.gg.
    """
    import glob
    best = {}
    for p in glob.glob(os.path.join(ROOT, "data", "raw", "alliances", "*.json")):
        try:
            d = json.load(open(p))
        except Exception:
            continue
        aid = d.get("union_id")
        if aid is None:
            continue
        mtime = os.path.getmtime(p)
        if aid not in best or mtime > best[aid][0]:
            best[aid] = (mtime, d)
    return {aid: d for aid, (_m, d) in best.items()}


def roster_rank(d: dict) -> int | None:
    r = d.get("rank")
    if isinstance(r, dict):
        return r.get("rank")
    return None
