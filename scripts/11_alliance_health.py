#!/usr/bin/env python3
"""Build alliance-health metrics and a recruit-opportunity ranking.

Uses only cached data:
  - data/raw/alliances/*.json   fresh rosters (membership, roles, activity)
  - data/raw/players/*.json     live profiles (squad might, history)
  - data/history/observations.jsonl  accumulated observations (activity trend)

Outputs:
  data/out/alliance_health.csv        one row per scanned alliance
  data/out/recruit_opportunities.csv  roster members with top squad >= 6M,
                                      scored by strength x alliance dysfunction
                                      x role weight (leaders are harder to move)
"""
import csv
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from store import load_history, recent_saturdays, kvk_stats, load_rosters, roster_rank  # noqa: E402

STRONG = 6_000_000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLIANCE_DIR = os.path.join(ROOT, "data", "raw", "alliances")
PLAYER_DIR = os.path.join(ROOT, "data", "raw", "players")
OUT_DIR = os.path.join(ROOT, "data", "out")

ROLE_WEIGHT = {"R5": 0.5, "R4": 0.7, "R3": 0.9}   # R1/R2/unranked = 1.0


def role_weight(label: str) -> float:
    for k, w in ROLE_WEIGHT.items():
        if (label or "").startswith(k):
            return w
    return 1.0


def profile(uid: int) -> dict | None:
    p = os.path.join(PLAYER_DIR, f"{uid}.json")
    if not os.path.isfile(p):
        return None
    return json.load(open(p))


def top_squad(d: dict | None) -> int:
    if not d:
        return 0
    sq = d.get("squads") or []
    return max((s["power"] for s in sq if s.get("power") is not None), default=0) if sq else 0


def kills_trend(obs: list[dict], days: int = 7) -> int | None:
    """Kills gained across the last N days of observations (None if coverage < N-1d)."""
    if len(obs) < 2:
        return None
    obs = sorted(obs, key=lambda o: o["observed_at"])
    now = obs[-1]["observed_at"]
    start = now - days * 86400
    before = [o for o in obs if o["observed_at"] <= start]
    if not before:
        return None
    return (obs[-1].get("kills") or 0) - (before[-1].get("kills") or 0)


def main() -> int:
    seen, accumulated = load_history()
    sats = recent_saturdays(datetime.datetime.now(datetime.timezone.utc))

    health_rows, opp_rows = [], []
    rosters = load_rosters()
    files_by_aid = {}
    for f in os.listdir(ALLIANCE_DIR):
        try:
            d0 = json.load(open(os.path.join(ALLIANCE_DIR, f)))
            files_by_aid.setdefault(d0.get("union_id"), []).append(f)
        except Exception:
            continue
    for aid, d in rosters.items():
        ms = d.get("members") or []
        files = files_by_aid.get(aid) or [""]
        tag = sorted(files)[-1].split("_", 1)[1].rsplit(".", 1)[0] if files[0] else d.get("abbr") or ""
        rank = roster_rank(d) or int(sorted(files)[-1].split("_")[0])

        with_data = [m for m in ms if m.get("active") is not None]
        inactive = sum(1 for m in with_data if m["active"] < 200)
        leader = next((m for m in ms if m.get("uid") == d.get("leader_id")), None)
        leads = {m.get("uid"): m for m in ms if (m.get("rank_label") or "").startswith("R4")}
        if leader:
            leads[leader.get("uid")] = leader
        lead_active = [m["active"] for m in leads.values() if m.get("active") is not None]
        lead_inactive = sum(1 for a in lead_active if a < 200)
        # leadership activity fallback from observation trend where roster data is missing
        lead_kills_7d = {}
        for uid in leads:
            obs = accumulated.get(int(uid)) or []
            if obs:
                lead_kills_7d[uid] = kills_trend(obs)
        missing_leads = [u for u, m in leads.items() if m.get("active") is None]
        missing_leads_active = [u for u in missing_leads if (lead_kills_7d.get(u) or 0) > 2000]

        strong = []
        for m in ms:
            uid = int(m["uid"])
            prof = profile(uid)
            top = top_squad(prof)
            if top >= STRONG:
                role = m.get("rank_label") or "—"
                strong.append((top, m.get("nick_name"), role, uid, m))

        inactive_pct = round(100 * inactive / len(with_data)) if with_data else None
        health_rows.append({
            "rank": rank, "tag": tag, "name": d.get("name"),
            "members": len(ms), "with_activity_data": len(with_data),
            "inactive_pct": inactive_pct if inactive_pct is not None else "",
            "leaders": len(leads),
            "leaders_inactive_roster": lead_inactive,
            "leaders_verified_active_missing": len(missing_leads_active),
            "leaders_missing_roster_data": len(missing_leads),
            "leader": (leader or {}).get("nick_name") or d.get("leader_name"),
            "leader_active": (leader or {}).get("active") if leader and leader.get("active") is not None else "",
            "strong_count": len(strong),
            "best_squad": max((s[0] for s in strong), default=""),
        })

        for top, nick, role, uid, member in strong:
            prof = profile(uid) or {}
            obs = accumulated.get(uid) or []
            kvk = kvk_stats(obs, sats)
            last = kvk[-1] if kvk else None
            ratio = lead_inactive / max(len(lead_active), 1)
            score = (top / 1e6) * (1 + (inactive_pct or 0) / 100) * (1 + ratio) * role_weight(role)
            opp_rows.append({
                "player": nick, "uid": uid, "role": role,
                "level": prof.get("level"),
                "alliance_tag": tag, "alliance_rank": rank,
                "alliance_inactive_pct": inactive_pct if inactive_pct is not None else "",
                "leaders_inactive": lead_inactive, "leaders_with_data": len(lead_active),
                "top_squad_might": top,
                "s2_might": next((s["power"] for s in prof.get("squads") or []
                                  if s.get("squad") == 2), ""),
                "s3_might": next((s["power"] for s in prof.get("squads") or []
                                  if s.get("squad") == 3), ""),
                "weekly_active": member.get("active") if member.get("active") is not None else "",
                "kills": prof.get("kills"),
                "kvk_date": last["date"] if last else "",
                "kvk_power_delta": last["power_delta"] if last else "",
                "kvk_kills_delta": last["kills_delta"] if last else "",
                "kvk_participated": ("yes" if last["participated"] else "no") if last else "unknown",
                "opportunity_score": round(score, 1),
            })

    health_rows.sort(key=lambda r: (r["strong_count"], r["rank"]), reverse=True)
    opp_rows.sort(key=lambda r: r["opportunity_score"], reverse=True)

    with open(os.path.join(OUT_DIR, "alliance_health.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(health_rows[0]))
        w.writeheader()
        w.writerows(health_rows)
    with open(os.path.join(OUT_DIR, "recruit_opportunities.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(opp_rows[0]))
        w.writeheader()
        w.writerows(opp_rows)

    print(f"alliance_health.csv: {len(health_rows)} alliances")
    print(f"recruit_opportunities.csv: {len(opp_rows)} players with top squad >= {STRONG/1e6:.0f}M")
    for r in opp_rows[:12]:
        print(f"  {r['player'][:22]:<22} {r['alliance_tag']:<5} {r['role']:<18} "
              f"{r['top_squad_might']/1e6:>5.2f}M  inact={r['alliance_inactive_pct']}% "
              f"leads={r['leaders_inactive']}/{r['leaders_with_data']} score={r['opportunity_score']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
