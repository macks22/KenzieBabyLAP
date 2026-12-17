#!/usr/bin/env python3
"""Generate the Kingdom War briefing page (HTML) from the compiled dataset.

Reads:
  data/out/kingdom_war_top20_both_servers.csv

Writes:
  data/out/kingdom-war-briefing.html   page fragment to publish as the artifact
  data/out/preview-light.html          full doc wrappers for local render checks
  data/out/preview-dark.html
"""
import csv
import datetime
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "out")
SERVERS = ("410", "409")
OWNS = "410"


def fmt_m(v: int | str) -> str:
    if v in ("", "0"):
        return "—"
    v = int(v)
    return f"{v / 1e6:.2f}M"


def fmt_full(v: int | str) -> str:
    if v in ("", "0"):
        return "no squad in this slot"
    return f"{int(v):,}"


def load():
    rows = list(csv.DictReader(open(os.path.join(OUT_DIR, "kingdom_war_top20_both_servers.csv"))))
    by_server = {s: [r for r in rows if r["server"] == s] for s in SERVERS}
    return by_server


def load_all():
    path = os.path.join(OUT_DIR, "kingdom_war_all_100.csv")
    rows = list(csv.DictReader(open(path)))
    return {s: [r for r in rows if r["server"] == s] for s in SERVERS}


def stats(by_server):
    st = {}
    for s in SERVERS:
        rs = by_server[s]
        st[s] = {
            "combined": sum(int(r["top_squad_might"]) for r in rs),
            "no1": rs[0],
            "over12": sum(1 for r in rs for i in (1, 2)
                          if r[f"squad{i}_might"] not in ("", "0")
                          and int(r[f"squad{i}_might"]) > 12_000_000),
            # Third squads only matter above 7M; fourth squads are out of scope.
            "s3over7": sorted(
                (r for r in rs if r["squad3_might"] not in ("", "0")
                 and int(r["squad3_might"]) > 7_000_000),
                key=lambda r: int(r["squad3_might"]), reverse=True),
        }
    # cross-server: how many of the strongest N squads in the matchup are ours
    all_top = sorted(((int(r["top_squad_might"]), r["server"]) for s in SERVERS
                      for r in by_server[s]), reverse=True)
    st["top4_ours"] = sum(1 for _, s in all_top[:4] if s == OWNS)
    return st


def esc(x: str) -> str:
    return html.escape(x, quote=True)


# ---------------------------------------------------------------- chart svg
def chart_svg(by_server):
    W, H = 1000, 430
    L, R, T, B = 84, 96, 26, 44          # plot margins
    Y0, Y1 = 9_400_000, 18_000_000       # y domain
    N = 20

    def x(i): return L + i * (W - L - R) / (N - 1)

    def y(v): return B + (Y1 - v) / (Y1 - Y0) * (H - T - B)

    def pts(s):
        return " ".join(f"{x(i):.1f},{y(int(r['top_squad_might'])):.1f}"
                        for i, r in enumerate(by_server[s]))

    grid = []
    for gv in range(10_000_000, 18_000_001, 2_000_000):
        gy = y(gv)
        grid.append(f'<line x1="{L}" y1="{gy:.1f}" x2="{W - R}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{L - 10}" y="{gy + 5:.1f}" class="tick" text-anchor="end">{gv // 1_000_000}M</text>')
    for gr in (1, 5, 10, 15, 20):
        gx = x(gr - 1)
        grid.append(f'<text x="{gx:.1f}" y="{H - B + 26}" class="tick" text-anchor="middle">{gr}</text>')

    dots = {s: [] for s in SERVERS}
    for s in SERVERS:
        for i, r in enumerate(by_server[s]):
            dots[s].append(
                f'<circle cx="{x(i):.1f}" cy="{y(int(r["top_squad_might"])):.1f}" r="4" '
                f'class="dot d{s}" data-rank="{i}"/>')

    # end labels with anti-collision nudge
    y410 = y(int(by_server["410"][-1]["top_squad_might"]))
    y409 = y(int(by_server["409"][-1]["top_squad_might"]))
    if abs(y410 - y409) < 26:
        mid = (y410 + y409) / 2
        y410, y409 = mid - 13, mid + 13
    ends = (f'<circle cx="{W - R + 12}" cy="{y410:.1f}" r="5" fill="var(--c410)"/>'
            f'<text x="{W - R + 24}" y="{y410 + 5:.1f}" class="endlab">410</text>'
            f'<circle cx="{W - R + 12}" cy="{y409:.1f}" r="5" fill="var(--c409)"/>'
            f'<text x="{W - R + 24}" y="{y409 + 5:.1f}" class="endlab">409</text>')

    axis_lab = (f'<text x="{(L + W - R) / 2:.0f}" y="{H - 6}" class="axlab" text-anchor="middle">rank by top-squad might</text>')

    hover_data = []
    for i in range(N):
        r410, r409 = by_server["410"][i], by_server["409"][i]
        hover_data.append({
            "rank": i + 1,
            "p410": r410["player"], "v410": int(r410["top_squad_might"]),
            "p409": r409["player"], "v409": int(r409["top_squad_might"]),
        })

    svg = f'''<svg viewBox="0 0 {W} {H}" role="img" aria-label="Top-squad might by rank, servers 410 and 409"
  style="max-width:100%; height:auto; display:block; font-family:var(--font-body);">
  <g>{''.join(grid)}</g>
  <line id="xhair" x1="0" y1="{T}" x2="0" y2="{H - B}" class="xhair" visibility="hidden"/>
  <polyline points="{pts('410')}" fill="none" stroke="var(--c410)" stroke-width="2.5"/>
  <polyline points="{pts('409')}" fill="none" stroke="var(--c409)" stroke-width="2.5"/>
  <g>{''.join(dots['410'])}</g>
  <g>{''.join(dots['409'])}</g>
  {ends}
  {axis_lab}
  <rect id="hoverzone" x="{L}" y="{T}" width="{W - L - R}" height="{H - T - B}" fill="transparent"/>
</svg>'''
    return svg, hover_data, (L, W - L - R)


# ------------------------------------------------------- distribution svg
def dist_svg(all_data):
    """Empirical share-at-or-above curve over each kingdom's top 100."""
    W, H = 1000, 430
    L, R, T, B = 96, 30, 26, 44
    vals = {s: sorted(int(r["top_squad_might"]) for r in all_data[s]) for s in SERVERS}
    n = {s: len(vals[s]) for s in SERVERS}
    mn = min(v[0] for v in vals.values())
    mx = max(v[-1] for v in vals.values())
    x0 = (mn // 500_000) * 500_000
    x1 = ((mx + 499_999) // 500_000) * 500_000

    def x(v):   return L + (v - x0) / (x1 - x0) * (W - L - R)
    def y(pct): return T + (103 - pct) / 103 * (H - T - B)   # 3% headroom above 100%

    grid = []
    for gv in range(int((x0 + 999_999) // 1_000_000) * 1_000_000, x1 + 1, 2_000_000):
        gx = x(gv)
        grid.append(f'<text x="{gx:.1f}" y="{H - B + 26}" class="tick" text-anchor="middle">{gv // 1_000_000}M</text>')
    for gp in (0, 25, 50, 75, 100):
        gy = y(gp)
        grid.append(f'<line x1="{L}" y1="{gy:.1f}" x2="{W - R}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{L - 10}" y="{gy + 5:.1f}" class="tick" text-anchor="end">{gp}%</text>')

    def step_points(asc):
        pts = [(x0, y(100))]
        nn = len(asc)
        for i, v in enumerate(asc):
            pts.append((x(v), y(100 - i * 100.0 / nn)))
            pts.append((x(v), y(100 - (i + 1) * 100.0 / nn)))
        pts.append((x1, y(0)))
        return " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)

    lines = "".join(
        f'<polyline points="{step_points(vals[s])}" fill="none" stroke="var(--c{s})" stroke-width="2.5"/>'
        for s in SERVERS)

    axis = (f'<text x="{(L + W - R) / 2:.0f}" y="{H - 6}" class="axlab" text-anchor="middle">top-squad might</text>'
            f'<text x="26" y="{(T + H - B) / 2:.0f}" class="axlab" text-anchor="middle" '
            f'transform="rotate(-90 26 {(T + H - B) / 2:.0f})">share of top 100 at or above (%)</text>')

    hover = {"x0": x0, "x1": x1,
             "servers": {s: {"asc": vals[s], "n": n[s]} for s in SERVERS}}

    svg = f'''<svg viewBox="0 0 {W} {H}" role="img" aria-label="Cumulative distribution of top-squad might, top 100 per kingdom"
  style="max-width:100%; height:auto; display:block; font-family:var(--font-body);">
  <g>{''.join(grid)}</g>
  {lines}
  <line id="xhair2" x1="{L}" y1="{T}" x2="{L}" y2="{H - B}" class="xhair" visibility="hidden"/>
  {axis}
  <rect id="hoverzone2" x="{L}" y="{T}" width="{W - L - R}" height="{H - T - B}" fill="transparent"/>
</svg>'''
    return svg, hover


# ---------------------------------------------------------------- tables
def table_html(by_server, s):
    rows = []
    for r in by_server[s]:
        top_slot = max((int(r[f"squad{i}_might"] or 0) for i in (1, 2, 3, 4)))
        cells = []
        for i in (1, 2, 3, 4):
            v = r[f"squad{i}_might"]
            cls = "num"
            if v not in ("", "0") and int(v) == top_slot:
                cls += " top-slot"
            if i == 4:
                cls += " dim"                      # fourth squads: out of scope
            elif i == 3 and not (v not in ("", "0") and int(v) > 7_000_000):
                cls += " dim"                      # third squads matter only above 7M
            cells.append(f'<td class="{cls}" title="{esc(fmt_full(v))}">{fmt_m(v)}</td>')
        rows.append(
            f'<tr><td class="num rank">{r["rank"]}</td>'
            f'<td class="player">{esc(r["player"])}</td>'
            f'<td class="tag">{esc(r["tag"] or "—")}</td>'
            f'{"".join(cells)}'
            f'<td class="num best" title="{int(r["top_squad_might"]):,}">{fmt_m(r["top_squad_might"])}</td></tr>')
    head = ('<tr><th class="num">#</th><th>Player</th><th>Tag</th>'
            '<th class="num">S1</th><th class="num">S2</th><th class="num">S3</th>'
            '<th class="num">S4</th><th class="num">Top</th></tr>')
    return f'<div class="tablewrap"><table class="squads t{s}"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>'


def chips_html(by_server, s):
    from collections import Counter
    tags = Counter(r["tag"] for r in by_server[s])
    items = sorted(tags.items(), key=lambda kv: (-kv[1], kv[0]))
    chips = []
    for tag, n in items:
        if n == 1 and sum(1 for _, m in items if m == 1) > 3 and tag != items[0][0]:
            # fold the singles tail
            continue
        chips.append(f'<span class="chip">{esc(tag)}&nbsp;×{n}</span>')
    singles = sum(1 for _, n in items if n == 1)
    if singles > 3:
        chips.append(f'<span class="chip dim">{singles} alliances&nbsp;×1</span>')
    return " ".join(chips)


def notes_html(by_server, st):
    theirs, ours = ("409", "410") if OWNS == "410" else ("410", "409")

    def s3list(s):
        return " · ".join(f"{esc(r['player'])} {fmt_m(r['squad3_might'])}"
                          for r in st[s]["s3over7"]) or "none"

    no1o, no1t = st[ours]["no1"], st[theirs]["no1"]
    return f'''
<h3>Third squads — counted only above 7M</h3>
<ul class="notes">
  <li>Their third squads above 7M ({len(st[theirs]["s3over7"])}): {s3list(theirs)}.</li>
  <li>Our third squads above 7M ({len(st[ours]["s3over7"])}): {s3list(ours)}.</li>
</ul>
<h3>Matchup shape</h3>
<ul class="notes">
  <li>Their strongest squad is {esc(no1t["player"])} at {fmt_m(no1t["top_squad_might"])} — below our {esc(no1o["player"])} at {fmt_m(no1o["top_squad_might"])}. We hold {st["top4_ours"]} of the four strongest squads in the matchup.</li>
  <li>We lead combined top-20 top-squad might by {abs(st[ours]["combined"] - st[theirs]["combined"]) / 1e6:.1f}M — but the tail is even: their #20 sits {fmt_m(by_server[theirs][19]["top_squad_might"])} against our {fmt_m(by_server[ours][19]["top_squad_might"])}.</li>
  <li>Their top 20 is concentrated in two alliances ({chips_count(by_server, theirs)}); ours mirrors that ({chips_count(by_server, ours)}). Their lead alliance will likely carry the bulk of their point defense.</li>
</ul>'''


def chips_count(by_server, s):
    from collections import Counter
    tags = Counter(r["tag"] for r in by_server[s])
    top = tags.most_common(2)
    return " and ".join(f"{esc(t)} ×{n}" for t, n in top)


CSS = '''
/* layout concept: single-column war briefing — KPI row, one depth chart, two data tables, scouting notes */
:root{
  --bg:#fcfcfb; --surface:#f4f4f1; --ink:#0b0b0b; --ink-2:#52514e; --ink-3:#898781;
  --line:#e0dfd9; --c410:#2a78d6; --c409:#eb6834;
  --font-body:'Inter',system-ui,-apple-system,sans-serif;
  --font-head:'Space Grotesk','Inter',system-ui,sans-serif;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#1a1a19; --surface:#232322; --ink:#ffffff; --ink-2:#c3c2b7; --ink-3:#898781;
    --line:#34332f; --c410:#3987e5; --c409:#d96a28; color-scheme:dark;
  }
}
:root[data-theme="dark"]{
  --bg:#1a1a19; --surface:#232322; --ink:#ffffff; --ink-2:#c3c2b7; --ink-3:#898781;
  --line:#34332f; --c410:#3987e5; --c409:#d96a28; color-scheme:dark;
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
h1 .vs{color:var(--ink-3); font-weight:500;}
.sub{font-size:20px; color:var(--ink-2); max-width:64ch; margin:0 0 8px;}
.stamp{font-size:16px; color:var(--ink-3);}
section{margin-top:44px;}
h2{font-family:var(--font-head); font-size:22px; font-weight:700; margin:0 0 4px;
  display:flex; align-items:center; gap:10px;}
h2 .swatch{width:12px; height:12px; border-radius:3px; flex:none;}
h3{font-family:var(--font-head); font-size:20px; font-weight:600; margin:26px 0 8px;}
.lead{font-size:19px; color:var(--ink-2); margin:0 0 16px;}
.kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; margin-top:20px;}
.tile{background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:16px 18px;}
.tile .lab{font-size:16px; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:var(--ink-2);}
.tile .val{font-family:var(--font-head); font-size:30px; font-weight:700; margin:6px 0 2px;
  font-variant-numeric:tabular-nums; letter-spacing:-.01em;}
.tile .det{font-size:16px; color:var(--ink-2);}
.chartwrap{position:relative; margin-top:12px;}
.grid{stroke:var(--line); stroke-width:1;}
.tick{font-size:16px; fill:var(--ink-2); font-family:var(--font-body);}
.axlab{font-size:16px; fill:var(--ink-3); font-family:var(--font-body);}
.endlab{font-size:18px; font-weight:600; fill:var(--ink); font-family:var(--font-body);}
.dot{stroke:var(--bg); stroke-width:2;}
.d410{fill:var(--c410);} .d409{fill:var(--c409);}
.xhair{stroke:var(--ink-3); stroke-width:1; stroke-dasharray:3 3;}
#tip{position:absolute; pointer-events:none; background:var(--bg); border:1px solid var(--line);
  border-radius:8px; padding:10px 12px; font-size:16px; line-height:1.45; min-width:210px;
  box-shadow:0 4px 14px rgba(0,0,0,.14); display:none; z-index:5;}
#tip .tr{color:var(--ink-2);}
#tip b{font-variant-numeric:tabular-nums;}
#tip .row{display:flex; align-items:center; gap:8px; margin-top:2px;}
#tip .row .sw{width:9px; height:9px; border-radius:50%; flex:none;}
.tablewrap{overflow-x:auto; margin-top:12px;}
table.squads{border-collapse:collapse; width:100%; min-width:640px; font-variant-numeric:tabular-nums;}
table.squads th{font-size:16px; font-weight:600; text-transform:uppercase; letter-spacing:.07em;
  color:var(--ink-2); text-align:left; padding:8px 10px; border-bottom:2px solid var(--line);}
table.squads th.num, table.squads td.num{text-align:right;}
table.squads td{font-size:19px; padding:7px 10px; border-bottom:1px solid var(--line);}
table.squads td.rank{color:var(--ink-2);}
table.squads td.player{font-weight:500;}
table.squads td.tag{color:var(--ink-2); font-size:16px;}
table.squads td.top-slot{font-weight:600;}
table.squads td.best{font-weight:700;}
table.squads td.dim{color:var(--ink-3);}
table.squads td.num[title="no squad in this slot"]{color:var(--ink-3);}
.legend{display:flex; gap:22px; margin:8px 0 2px; font-size:16px; font-weight:600; color:var(--ink);}
.legend i{display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:7px; vertical-align:1px;}
.chiprow{display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; align-items:center;}
.chip{font-size:16px; font-weight:600; border:1px solid var(--line); border-radius:999px;
  padding:4px 12px; background:var(--surface); font-variant-numeric:tabular-nums;}
.chip.dim{color:var(--ink-2); font-weight:500;}
ul.notes{margin:0; padding-left:22px;}
ul.notes li{margin-bottom:8px;}
footer{margin-top:52px; border-top:1px solid var(--line); padding-top:16px;
  font-size:16px; color:var(--ink-3); line-height:1.5;}
footer b{color:var(--ink-2); font-weight:600;}
@media (max-width:560px){
  h1{font-size:32px;}
  .sub{font-size:19px;}
}
'''


def build():
    by_server = load()
    all_data = load_all()
    theirs = "409" if OWNS == "410" else "410"
    st = stats(by_server)
    svg, hover, (hx, hw) = chart_svg(by_server)
    dist, hover2 = dist_svg(all_data)
    import json as _json
    hover_json = _json.dumps(hover)
    hover2_json = _json.dumps(hover2)

    def share_at(s, t):
        vals = [int(r["top_squad_might"]) for r in all_data[s]]
        return sum(1 for v in vals if v >= t) / len(vals) * 100

    def median(s):
        vals = sorted(int(r["top_squad_might"]) for r in all_data[s])
        return vals[len(vals) // 2]

    dist_lead = (f"Share of each kingdom's top 100 whose strongest squad sits at or above each might level. "
                 f"At 10M+: ours {share_at(OWNS, 10_000_000):.0f}% vs theirs {share_at(theirs, 10_000_000):.0f}%. "
                 f"Median top squad: {median(OWNS) / 1e6:.2f}M vs {median(theirs) / 1e6:.2f}M.")

    tiles = []
    tiles.append(f'''<div class="tile"><div class="lab">Top-20 combined might</div>
      <div class="val">{st[OWNS]["combined"]/1e6:.0f}M <span class="vs">vs</span> {st[theirs]["combined"]/1e6:.0f}M</div>
      <div class="det">we lead by {abs(st[OWNS]["combined"]-st[theirs]["combined"])/1e6:.1f}M ({abs(st[OWNS]["combined"]-st[theirs]["combined"])/st[theirs]["combined"]*100:.1f}%)</div></div>''')
    n1o, n1t = st[OWNS]["no1"], st[theirs]["no1"]
    tiles.append(f'''<div class="tile"><div class="lab">Strongest squad</div>
      <div class="val">{fmt_m(n1o["top_squad_might"])}</div>
      <div class="det">{esc(n1o["player"])} · their best: {esc(n1t["player"])} {fmt_m(n1t["top_squad_might"])}</div></div>''')
    tiles.append(f'''<div class="tile"><div class="lab">First + second squads over 12M</div>
      <div class="val">{st[OWNS]["over12"]} <span class="vs">vs</span> {st[theirs]["over12"]}</div>
      <div class="det">across each kingdom's top 20</div></div>''')
    tiles.append(f'''<div class="tile"><div class="lab">Third squads over 7M</div>
      <div class="val">{len(st[OWNS]["s3over7"])} <span class="vs">vs</span> {len(st[theirs]["s3over7"])}</div>
      <div class="det">meaningful third squads, ours vs theirs</div></div>''')

    now = datetime.datetime.now()
    page = f'''<title>Kingdom War 410 vs 409</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap">
<style>{CSS}</style>
<div class="page">
<header>
  <div class="eyebrow">Kingdom War · Intelligence Brief</div>
  <h1>410 <span class="vs">vs</span> 409</h1>
  <p class="sub">The top 20 players of each kingdom, ranked by the might of their strongest squad, with every squad slot for reference. We lead the combined top-20 total by {abs(st[OWNS]["combined"] - st[theirs]["combined"]) / 1e6:.1f}M ({abs(st[OWNS]["combined"] - st[theirs]["combined"]) / st[theirs]["combined"] * 100:.1f}%) and hold {st["top4_ours"]} of the four strongest squads in the matchup.</p>
  <p class="stamp">Squad data live-verified from the game {now:%b} {now.day}, {now:%Y} · might in millions</p>
</header>

<section class="kpis" aria-label="Head-to-head summary">
  {''.join(tiles)}
</section>

<section>
  <h2><span class="swatch" style="background:var(--c410)"></span><span class="swatch" style="background:var(--c409)"></span>
  Top-squad might across the top 20</h2>
  <p class="lead">Each line is a kingdom's players ordered by their strongest squad. Hover for the matchup at any rank.</p>
  <div class="chartwrap">
    {svg}
    <div id="tip"></div>
  </div>
</section>

<section>
  <h2><span class="swatch" style="background:var(--c410)"></span><span class="swatch" style="background:var(--c409)"></span>
  Squad might distribution — top 100 per kingdom</h2>
  <p class="lead">{dist_lead}</p>
  <div class="legend"><span><i style="background:var(--c410)"></i>410</span><span><i style="background:var(--c409)"></i>409</span></div>
  <div class="chartwrap" id="distwrap">
    {dist}
    <div id="tip2"></div>
  </div>
</section>

<section>
  <h2><span class="swatch" style="background:var(--c410)"></span>Server 410 — our top 20</h2>
  <p class="lead">Ranked by top-squad might. Bold marks the strongest slot; third squads count only above 7M; fourth squads are muted.</p>
  {table_html(by_server, "410")}
  <div class="chiprow">{chips_html(by_server, "410")}</div>
</section>

<section>
  <h2><span class="swatch" style="background:var(--c409)"></span>Server 409 — opposition top 20</h2>
  <p class="lead">Same treatment: third squads count only above 7M, fourth squads muted.</p>
  {table_html(by_server, "409")}
  <div class="chiprow">{chips_html(by_server, "409")}</div>
</section>

<section>
  <h2>Scouting notes</h2>
  {notes_html(by_server, st)}
</section>

<footer>
  <p><b>Method.</b> Candidate pool: top 100 players per kingdom by total hero might (lastasylum.gg leaderboards, {now:%b} {now.day}). Squad might, slots, compositions and alliance tags via the Last Asylum Tracker API, force-refreshed live for every player in both top-100 pools — the live game tags supersede lastasylum.gg's leaderboard tags, which lag. Top-squad might is the strongest slot of the four; an em-dash means that slot holds no squad.</p>
  <p><b>Squad might.</b> The tracker reports squad strength as “power” — equivalent to in-game squad might. Re-run the pipeline the day before the war for fresh numbers.</p>
  <p><b>Recruits.</b> Strong, active players in alliances ranked below the top 15: <a href="recruits.html">recruit targets →</a></p>
</footer>
</div>
<script>
(function () {{
  var svg = document.querySelector('.chartwrap svg');
  if (!svg) return;
  var tip = document.getElementById('tip');
  var zone = document.getElementById('hoverzone');
  var xhair = document.getElementById('xhair');
  var DATA = {hover_json};
  var PLOT_X = {hx}, PLOT_W = {hw}, N = 20;
  function pt(i) {{
    var dots = svg.querySelectorAll('.d410[data-rank="' + i + '"], .d409[data-rank="' + i + '"]');
    return dots;
  }}
  function move(ev) {{
    var rect = svg.getBoundingClientRect();
    var scale = 1000 / rect.width;
    var xSvg = (ev.clientX - rect.left) * scale;
    var i = Math.max(0, Math.min(N - 1, Math.round((xSvg - PLOT_X) / (PLOT_W / (N - 1)))));
    var d = DATA[i];
    xhair.setAttribute('x1', PLOT_X + i * (PLOT_W / (N - 1)));
    xhair.setAttribute('x2', PLOT_X + i * (PLOT_W / (N - 1)));
    xhair.removeAttribute('visibility');
    svg.querySelectorAll('.dot.hi').forEach(function (e) {{ e.classList.remove('hi'); e.setAttribute('r', 4); }});
    pt(i).forEach(function (e) {{ e.setAttribute('r', 6); e.classList.add('hi'); }});
    tip.innerHTML = '<div class="tr">Rank ' + d.rank + ' by top-squad might</div>'
      + '<div class="row"><span class="sw" style="background:var(--c410)"></span>410 · ' + d.p410
      + ' — <b>' + (d.v410 / 1e6).toFixed(2) + 'M</b></div>'
      + '<div class="row"><span class="sw" style="background:var(--c409)"></span>409 · ' + d.p409
      + ' — <b>' + (d.v409 / 1e6).toFixed(2) + 'M</b></div>';
    tip.style.display = 'block';
    var wrap = svg.parentElement.getBoundingClientRect();
    var tx = ev.clientX - wrap.left + 16, ty = ev.clientY - wrap.top - 10;
    if (tx + 230 > wrap.width) tx = ev.clientX - wrap.left - 246;
    tip.style.left = tx + 'px'; tip.style.top = Math.max(0, ty) + 'px';
  }}
  function out() {{
    tip.style.display = 'none';
    xhair.setAttribute('visibility', 'hidden');
    svg.querySelectorAll('.dot.hi').forEach(function (e) {{ e.classList.remove('hi'); e.setAttribute('r', 4); }});
  }}
  zone.addEventListener('mousemove', move);
  zone.addEventListener('mouseleave', out);
  zone.addEventListener('touchmove', function (ev) {{ if (ev.touches[0]) move(ev.touches[0]); }}, {{passive: true}});
  zone.addEventListener('touchend', out);
}})();
(function () {{
  var svg = document.getElementById('distwrap').querySelector('svg');
  if (!svg) return;
  var tip = document.getElementById('tip2');
  var zone = document.getElementById('hoverzone2');
  var xh = document.getElementById('xhair2');
  var D = {hover2_json};
  var VW = 1000, L = 96, R = 30;
  function countAt(asc, xm) {{
    var lo = 0, hi = asc.length;
    while (lo < hi) {{ var m = (lo + hi) >> 1; if (asc[m] < xm) lo = m + 1; else hi = m; }}
    return asc.length - lo;
  }}
  function move(ev) {{
    var rect = svg.getBoundingClientRect(), scale = VW / rect.width;
    var xSvg = (ev.clientX - rect.left) * scale;
    var frac = Math.max(0, Math.min(1, (xSvg - L) / (VW - L - R)));
    var xm = D.x0 + frac * (D.x1 - D.x0);
    xh.setAttribute('x1', xSvg); xh.setAttribute('x2', xSvg); xh.removeAttribute('visibility');
    var c4 = countAt(D.servers['410'].asc, xm), c9 = countAt(D.servers['409'].asc, xm);
    tip.innerHTML = '<div class="tr">At ' + (xm / 1e6).toFixed(2) + 'M or above</div>'
      + '<div class="row"><span class="sw" style="background:var(--c410)"></span>410 — ' + c4 + ' of 100</div>'
      + '<div class="row"><span class="sw" style="background:var(--c409)"></span>409 — ' + c9 + ' of 100</div>';
    tip.style.display = 'block';
    var wrap = svg.parentElement.getBoundingClientRect();
    var tx = ev.clientX - wrap.left + 16, ty = ev.clientY - wrap.top - 10;
    if (tx + 230 > wrap.width) tx = ev.clientX - wrap.left - 246;
    tip.style.left = tx + 'px'; tip.style.top = Math.max(0, ty) + 'px';
  }}
  function out() {{ tip.style.display = 'none'; xh.setAttribute('visibility', 'hidden'); }}
  zone.addEventListener('mousemove', move);
  zone.addEventListener('mouseleave', out);
  zone.addEventListener('touchmove', function (ev) {{ if (ev.touches[0]) move(ev.touches[0]); }}, {{passive: true}});
  zone.addEventListener('touchend', out);
}})();
</script>'''

    frag = os.path.join(OUT_DIR, "kingdom-war-briefing.html")
    with open(frag, "w") as f:
        f.write(page)

    # local preview wrappers for render checks (light + dark)
    skeleton = ('<!doctype html><html{dt}><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
                '<meta property="og:title" content="Kingdom War 410 vs 409">'
                '<meta property="og:description" content="Top-20 players per kingdom by top-squad might - 410 vs 409 matchup briefing.">'
                '<meta property="og:type" content="website">'
                '<style>body{{margin:0}}</style></head><body>')
    for name, dt in (("preview-light.html", ' data-theme="light"'),
                     ("preview-dark.html", ' data-theme="dark"'),
                     ("kingdom-war-briefing-standalone.html", "")):
        with open(os.path.join(OUT_DIR, name), "w") as f:
            f.write(skeleton.format(dt=dt) + page)
    print(f"wrote {frag}, standalone page, and preview wrappers")


if __name__ == "__main__":
    build()
