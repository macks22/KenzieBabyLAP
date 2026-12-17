#!/usr/bin/env python3
"""Build the recruit-targets subpage from data/out/recruit_shortlist.csv.

Outputs:
  data/out/recruits-standalone.html   self-contained page (publish as recruits.html)
  data/out/recruits.html              page fragment (for artifact publishing)
"""
import csv
import datetime
import html
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "out")


def esc(x):
    return html.escape(str(x), quote=True)


def fmt_m(v):
    try:
        return f"{int(v) / 1e6:.2f}M"
    except (TypeError, ValueError):
        return "—"


CSS = '''
/* layout concept: recruit shortlist — tiles, one sortable-looking table, method notes */
:root{
  --bg:#fcfcfb; --surface:#f4f4f1; --ink:#0b0b0b; --ink-2:#52514e; --ink-3:#898781;
  --line:#e0dfd9; --good:#1f9e63; --bad:#d03b3b; --accent:#2a78d6;
  --font-body:'Inter',system-ui,-apple-system,sans-serif;
  --font-head:'Space Grotesk','Inter',system-ui,sans-serif;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#1a1a19; --surface:#232322; --ink:#ffffff; --ink-2:#c3c2b7; --ink-3:#898781;
    --line:#34332f; --good:#28a866; --bad:#e05555; --accent:#3987e5; color-scheme:dark;
  }
}
:root[data-theme="dark"]{
  --bg:#1a1a19; --surface:#232322; --ink:#ffffff; --ink-2:#c3c2b7; --ink-3:#898781;
  --line:#34332f; --good:#28a866; --bad:#e05555; --accent:#3987e5; color-scheme:dark;
}
body{background:var(--bg); color:var(--ink); font-family:var(--font-body);
  font-size:19px; line-height:1.55; margin:0;
  padding-left:max(16px,env(safe-area-inset-left,0px));
  padding-right:max(16px,env(safe-area-inset-right,0px));}
.page{max-width:1120px; margin:0 auto; padding-block:12px 56px;}
.eyebrow{font-size:16px; font-weight:600; letter-spacing:.14em; text-transform:uppercase;
  color:var(--ink-2); margin:26px 0 6px;}
h1{font-family:var(--font-head); font-size:40px; font-weight:700; line-height:1.1;
  margin:0 0 10px; letter-spacing:-.01em;}
.sub{font-size:20px; color:var(--ink-2); max-width:70ch; margin:0 0 8px;}
.stamp{font-size:16px; color:var(--ink-3);}
a{color:inherit;}
section{margin-top:40px;}
h2{font-family:var(--font-head); font-size:22px; font-weight:700; margin:0 0 8px;}
.kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-top:20px;}
.tile{background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:16px 18px;}
.tile .lab{font-size:16px; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:var(--ink-2);}
.tile .val{font-family:var(--font-head); font-size:30px; font-weight:700; margin:6px 0 2px;
  font-variant-numeric:tabular-nums; letter-spacing:-.01em;}
.tile .det{font-size:16px; color:var(--ink-2);}
.filterbar{display:flex; align-items:center; gap:14px; flex-wrap:wrap; margin:16px 0 4px;}
.filterbar label{font-size:16px; font-weight:600; text-transform:uppercase; letter-spacing:.07em; color:var(--ink-2);}
.filterbar input[type=range]{flex:0 1 320px; min-width:180px; accent-color:var(--accent);}
.filterbar output{font-size:16px; color:var(--ink-2); font-variant-numeric:tabular-nums;}
tr[hidden]{display:none !important;}
.tablewrap{overflow-x:auto; margin-top:12px;}
table.rec{border-collapse:collapse; width:100%; min-width:860px; font-variant-numeric:tabular-nums;}
table.rec th{font-size:16px; font-weight:600; text-transform:uppercase; letter-spacing:.07em;
  color:var(--ink-2); text-align:left; padding:8px 10px; border-bottom:2px solid var(--line);}
table.rec th.num, table.rec td.num{text-align:right;}
table.rec td{font-size:19px; padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:middle;}
table.rec td.rank, table.rec td.lvl{color:var(--ink-2);}
table.rec td.player{font-weight:600;}
table.rec td.ally{font-size:16px; color:var(--ink-2);}
table.rec td.best{font-weight:700;}
table.rec td.dim{color:var(--ink-3);}
.cellsub{display:block; font-size:16px; color:var(--ink-2); font-weight:400; margin-top:2px;}
.kvk-ok{color:var(--good); font-weight:600;}
.kvk-no{color:var(--ink-3);}
.kvk-unk{color:var(--ink-3);}
.kvk-sub{display:block; font-size:15px; color:var(--ink-2); font-weight:400;}
ul.notes{margin:8px 0 0; padding-left:22px;}
ul.notes li{margin-bottom:8px;}
footer{margin-top:48px; border-top:1px solid var(--line); padding-top:16px;
  font-size:16px; color:var(--ink-3); line-height:1.5;}
footer b{color:var(--ink-2); font-weight:600;}
@media (max-width:560px){ h1{font-size:32px;} .sub{font-size:19px;} }
'''


def build():
    rows = list(csv.DictReader(open(os.path.join(OUT_DIR, "recruit_shortlist.csv"))))
    rows.sort(key=lambda r: int(r["top_squad_might"]), reverse=True)

    opp = {}
    opp_path = os.path.join(OUT_DIR, "recruit_opportunities.csv")
    if os.path.isfile(opp_path):
        for r in csv.DictReader(open(opp_path)):
            opp[int(r["uid"])] = r
    health = [r for r in csv.DictReader(open(os.path.join(OUT_DIR, "alliance_health.csv")))
              if int(r["strong_count"] or 0) > 0]
    health.sort(key=lambda r: (-int(r["strong_count"]), int(r["rank"])))

    n = len(rows)
    over8 = sum(1 for r in rows if int(r["top_squad_might"]) >= 8_000_000)
    resolved = [r for r in rows if r["kvk_participated"] in ("yes", "no")]
    participated = sum(1 for r in resolved if r["kvk_participated"] == "yes")
    alliances = sorted({r["current_alliance"] for r in rows if r["current_alliance"]})

    tiles = [
        ("Confirmed targets", f"{n}", "top squad ≥ 6.5M, level 21+, active"),
        ("Above 8M", f"{over8}", "strongest squads on the list"),
        ("6M+ candidates", f"{len(opp)}", f"across {len(health)} alliances · {n} clear 6.5M"),
        ("Fought last KvK", f"{participated}", f"of {len(resolved)} with a usable signal"),
    ]
    tile_html = "".join(
        f'<div class="tile"><div class="lab">{lab}</div><div class="val">{val}</div>'
        f'<div class="det">{det}</div></div>' for lab, val, det in tiles)

    pool = sorted(opp.values(), key=lambda r: -int(r["top_squad_might"]))
    slider_max = math.ceil(max(int(r["top_squad_might"]) for r in pool) / 1e6)
    trs = []
    for i, r in enumerate(pool, 1):
        kvk_date = r["kvk_date"]
        if kvk_date:
            d = datetime.datetime.strptime(kvk_date, "%Y-%m-%d")
            delta = int(r["kvk_power_delta"])
            kd = int(r["kvk_kills_delta"])
            if r["kvk_participated"] == "yes":
                kvk = (f'<span class="kvk-ok">✔ {d:%b} {d.day}</span>'
                       f'<span class="kvk-sub">{delta/1e6:+.1f}M · {kd:+,} kills</span>')
            else:
                kvk = (f'<span class="kvk-no">✘ {d:%b} {d.day}</span>'
                       f'<span class="kvk-sub">{delta/1e6:+.1f}M · {kd:+,} kills</span>')
        else:
            kvk = '<span class="kvk-unk">– no signal</span>'
        s3 = r["s3_might"]
        s3_over7 = s3 and int(s3) > 7_000_000
        health_line = (f'{r["alliance_inactive_pct"]}% inactive · '
                       f'{r["leaders_inactive"]}/{r["leaders_with_data"]} leaders inactive')
        trs.append(
            f'<tr data-might="{int(r["top_squad_might"])}">'
            f'<td class="rank num">{i}</td>'
            f'<td class="player">{esc(r["player"])}<span class="cellsub">{esc(r["role"] or "member")}</span></td>'
            f'<td class="lvl num">{r["level"]}</td>'
            f'<td class="ally">[{esc(r["alliance_tag"])}] <span class="dim">#{r["alliance_rank"]}</span>'
            f'<span class="cellsub">{health_line}</span></td>'
            f'<td class="num best">{fmt_m(r["top_squad_might"])}</td>'
            f'<td class="num">{fmt_m(r["s2_might"])}</td>'
            f'<td class="num{" dim" if not s3_over7 else ""}">{fmt_m(s3) if s3 else "—"}</td>'
            f'<td class="num">{r["weekly_active"] or "—"}</td>'
            f'<td>{kvk}</td>'
            f'<td class="num">{int(r["kills"]):,}</td></tr>')

    htrs = []
    for h in health:
        members = sorted([o for o in opp.values() if o["alliance_tag"] == h["tag"]],
                         key=lambda o: -int(o["top_squad_might"]))
        names = "; ".join(
            f'{esc(m["player"])} {int(m["top_squad_might"]) / 1e6:.1f}M '
            f'<span class="dim">({esc(m["role"])})</span>' for m in members)
        lead = f'{esc(h["leader"])} · {h["leaders_inactive_roster"]}/{h["leaders"]} inactive'
        if h["leaders_missing_roster_data"] != "0":
            lead += (f'; {h["leaders_verified_active_missing"]} of '
                     f'{h["leaders_missing_roster_data"]} unlisted active')
        htrs.append(
            f'<tr><td class="ally"><b>[{esc(h["tag"])}]</b> <span class="dim">#{h["rank"]}</span></td>'
            f'<td class="num">{h["members"]}</td>'
            f'<td class="num">{h["inactive_pct"]}%</td>'
            f'<td>{lead}</td><td>{names}</td></tr>')

    now = datetime.datetime.now()
    body = f'''<title>Recruit Targets</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap">
<style>{CSS}</style>
<div class="page">
<header>
  <div class="eyebrow">Recruit Targets · Server 410</div>
  <h1>Recruit Targets</h1>
  <p class="sub">Strong, active players in alliances ranked below the top 15 — screened on roster data, then confirmed by live profile with top-squad might and last-KvK participation.</p>
  <p class="stamp">Profiles live-verified {now:%b} {now.day}, {now:%Y} · squad might in millions · <a href="kvk-409-261212.html">← war briefing</a></p>
</header>

<section class="kpis" aria-label="Shortlist summary">
  {tile_html}
</section>

<section>
  <h2>The shortlist</h2>
  <p class="sub" style="font-size:19px;font-weight:400;">Ranked by top-squad might, from the 6M+ pool. Set the floor with the slider — 6.5M by default. Third squads count only above 7M. KvK signal compares the last observation before Saturday 09:00 ET with the first after; ✔ means a ≥2M power drop or ≥25k kill gain.</p>
  <div class="filterbar">
    <label for="mightSlider">Squad-might floor</label>
    <input type="range" id="mightSlider" min="6" max="{slider_max}" step="0.1" value="6.5">
    <output id="mightCount" for="mightSlider">6.5M+</output>
  </div>
  <div class="tablewrap">
    <table class="rec">
      <thead><tr><th class="num">#</th><th>Player</th><th class="num">Lvl</th><th>Alliance</th>
      <th class="num">Top squad</th><th class="num">S2</th><th class="num">S3</th>
      <th class="num">Active</th><th>Last KvK</th><th class="num">Kills</th></tr></thead>
      <tbody>{''.join(trs)}</tbody>
    </table>
  </div>
</section>

<section>
  <h2>Alliance health</h2>
  <p class="sub" style="font-size:19px;font-weight:400;">Where the 6M+ talent sits. Inactive = weekly active below 200 among members reporting; leaders without roster activity were checked against their live profiles' 7-day kill trend. A strong player in a hollowed-out alliance is the easiest target; a strong player who is the leadership is a harder sell.</p>
  <div class="tablewrap">
    <table class="rec">
      <thead><tr><th>Alliance</th><th class="num">Members</th><th class="num">Inactive</th>
      <th>Leadership</th><th>Strong members (6M+)</th></tr></thead>
      <tbody>{''.join(htrs)}</tbody>
    </table>
  </div>
</section>

<section>
  <h2>Method & caveats</h2>
  <ul class="notes">
    <li>Scan covered every alliance outside the top 15 — ranks 16 through 86 on server 410's power leaderboard (71 alliances, 3,162 roster entries) — pre-filtered on roster data: level ≥21, power ≥16M, weekly active ≥200. All 168 survivors were profiled live; 21 hold a 6M+ top squad and 14 clear 6.5M. The 16–20M power band added 61 profiles and no 6.5M+ candidates.</li>
    <li>Membership comes from the fresh roster and squad numbers from the live profile; profile alliance tags can lag by a day, so the roster wins. Rosters are deduplicated by alliance id because the power leaderboard reorders between scrapes.</li>
    <li>Player power predicts squad might only loosely, so roster filtering is a pre-filter — every squad number above is from the live profile.</li>
    <li>Leader verification: live profiles were fetched for the R4/R5s of the alliances holding 6M+ members; where roster activity is missing, 7-day kill trends from accumulated history are the fallback.</li>
    <li>Opportunity score = top squad × (1 + member-inactivity share) × (1 + inactive-leader ratio) × role weight (R1/R2 1.0, R3 0.9, R4 0.7, R5 0.5). Leaders score lower because they have the most to lose by moving.</li>
    <li>KvK signal: power drops when troops die. Absence of a drop does not prove absence — an idle player, a sparse observation gap, or quick retraining can hide it. The tracker keeps 40 rolling observations per player (1–2 weeks); this pipeline appends every fetch to a local store, so coverage grows from here.</li>
    <li>Alliance rank is from the power leaderboard at scan time. Recruiting itself is social, not data.</li>
  </ul>
</section>

<footer>
  <b>Sources.</b> Candidate rosters: Last Asylum Tracker API (<code>/v1/alliances/410/…</code>, stale rosters force-refreshed). Profiles, squads and history: <code>/v1/players/{{uid}}?fresh=1</code>. Alliance ranks: lastasylum.gg. History accumulates in <code>data/history/observations.jsonl</code>.
</footer>
</div>
<script>
(function () {{
  var slider = document.getElementById('mightSlider');
  if (!slider) return;
  var out = document.getElementById('mightCount');
  var rows = Array.prototype.slice.call(document.querySelectorAll('tr[data-might]'));
  function apply() {{
    var min = parseFloat(slider.value) * 1e6;
    var shown = 0;
    rows.forEach(function (tr) {{
      var show = parseInt(tr.getAttribute('data-might'), 10) >= min;
      tr.hidden = !show;
      if (show) shown++;
    }});
    out.textContent = shown + ' of ' + rows.length + ' at ' + parseFloat(slider.value).toFixed(1) + 'M+';
  }}
  slider.addEventListener('input', apply);
  apply();
}})();
</script>'''

    frag = os.path.join(OUT_DIR, "recruits.html")
    with open(frag, "w") as f:
        f.write(body)

    skeleton = ('<!doctype html><html{dt}><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
                '<meta property="og:title" content="Recruit Targets — Server 410">'
                '<meta property="og:description" content="Strong, active players in alliances ranked below the top 15 on server 410.">'
                '<meta property="og:type" content="website">'
                '<style>body{{margin:0}}</style></head><body>')
    with open(os.path.join(OUT_DIR, "recruits-standalone.html"), "w") as f:
        f.write(skeleton.format(dt="") + body)
    print(f"wrote {frag} + recruits-standalone.html ({n} rows)")


if __name__ == "__main__":
    build()
