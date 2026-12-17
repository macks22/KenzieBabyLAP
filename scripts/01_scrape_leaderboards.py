#!/usr/bin/env python3
"""Scrape lastasylum.gg 'Hero Might Rank' leaderboards for the war servers.

Produces data/candidates_<server>.csv: rank, uid, name, tag, total_hero_might
for the top 100 players by total hero might. This is the candidate pool;
the true top-20 by top-squad might is computed later from squad data.

Leaderboard pages are public and server-rendered (plain HTML tables), so no
auth is needed. We send a normal browser User-Agent and pause between the
two requests to be polite.
"""
import csv
import html
import re
import sys
import time
import urllib.request

SERVERS = [410, 409]
BASE = "https://lastasylum.gg/en/leaderboard/servers/{server}/heroes"
OUT = "data/candidates_{server}.csv"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

ROW_RE = re.compile(
    r'<tr><td class="num muted">(\d+)</td>'
    r'<td class="name">\s*<a href="/en/leaderboard/player/(\d+)">(.*?)</a></td>'
    r'<td class="muted tagcol">(.*?)</td>'
    r'<td class="num strong">([\d,]+)</td></tr>',
    re.S,
)


def fetch(server: int) -> list[dict]:
    url = BASE.format(server=server)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8", "replace")

    rows = []
    for rank, uid, name, tag, might in ROW_RE.findall(body):
        rows.append({
            "hero_might_rank": int(rank),
            "uid": int(uid),
            "name": html.unescape(name).strip(),
            "tag": html.unescape(tag).strip().strip("[]"),
            "total_hero_might": int(might.replace(",", "")),
            "server": server,
        })
    return rows


def main() -> int:
    failures = []
    for i, server in enumerate(SERVERS):
        if i:
            time.sleep(2.0)
        try:
            rows = fetch(server)
        except Exception as e:
            failures.append((server, repr(e)))
            continue
        if len(rows) < 20:
            failures.append((server, f"only parsed {len(rows)} rows"))
            continue
        out = OUT.format(server=server)
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"server {server}: wrote {len(rows)} candidates -> {out}")
    if failures:
        for server, err in failures:
            print(f"server {server}: FAILED ({err})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
