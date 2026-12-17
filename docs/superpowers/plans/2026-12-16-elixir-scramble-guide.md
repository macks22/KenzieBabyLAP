# Elixir Scramble Role Guide Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and publish `elixir-scramble.html`, a single self-contained role guide page on the KenzieBabyLAP GitHub Pages site, matching the approved spec at `docs/superpowers/specs/2026-12-16-elixir-scramble-guide-design.md`.

**Architecture:** One static HTML file with inline CSS and JS. All visible copy lives in an inline `I18N` dictionary keyed by language (`en`); role metadata, response matrix, building data, and map coordinates live in JS tables. JS renders the role sheet (from the Language + Role selects) and the collapsible strategy overview. Map is inline SVG redrawn from the wiki Elixir Race layout. No external JS libraries; only Google Fonts.

**Tech Stack:** HTML5, CSS custom properties (light/dark tokens), vanilla JS (ES2017, no modules/bundler), inline SVG. Verification uses Node v16 + Python 3 + `mack-dataviz/render-png.sh` (headless Chrome + ImageMagick).

---

### Task 1: Page scaffold — tokens, header, containers

**Files:**
- Create: `elixir-scramble.html`
- Reference: `index.html:1-89` (existing site tokens, fonts, meta conventions)

- [ ] **Step 1: Create the HTML skeleton**

Write `elixir-scramble.html` with:
- `<head>`: charset, `viewport-fit=cover`, `<title>Elixir Scramble — Role Guide</title>`, OG title/description/type, Google Fonts link (Inter 400–700, Space Grotesk 500–700 — same URL as `index.html:3`), inline `<style>`.
- `:root` design tokens (light values) + `@media (prefers-color-scheme: dark)` / `:root[data-theme="dark"]` overrides. Include existing house tokens (`--bg:#fcfcfb`, `--surface:#f4f4f1`, `--ink:#0b0b0b`, `--ink-2:#52514e`, `--ink-3:#898781`, `--line:#e0dfd9`; dark `#1a1a19`, `#232322`, `#ffffff`, `#c3c2b7`, `#898781`, `#34332f`) plus team/category tokens:
  - `--wolves:#2a78d6` light / `#3987e5` dark
  - `--bears:#eb6834` light / `#d96a28` dark
  - `--castle:#7c5cd6` light / `#8a6fd8` dark
  - `--gather:#1f9e63` light / `#28a866` dark
  - `--wolves-tint` / `--bears-tint` / `--castle-tint` rgba tints (~0.08 light / ~0.16 dark)
- Body reset: `body{margin:0; background:var(--bg); color:var(--ink); font-family:var(--font-body); font-size:19px; line-height:1.5; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px));}`; `.page{max-width:980px; margin:0 auto; padding-block:24px 64px;}`.
- Sticky top bar `<header class="topbar">` with brand/title, `<select id="lang-select" aria-label="Language">` and `<select id="role-select" aria-label="Role">` inside a `.controls` div. Topbar uses `position:sticky; top:env(safe-area-inset-top,0px); z-index:20; background:var(--bg); border-bottom:1px solid var(--line);` and the inner bar gets the side gutter.
- `<main class="page">` containing `<section id="role-sheet" aria-live="polite"></section>` and `<section id="overview" class="overview" aria-label="Strategy overview"></section>`.
- Placeholder `<script>` at the end of `<body>`.

- [ ] **Step 2: Verify skeleton structure**

Run:
```bash
python3 -I - <<'EOF'
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(self): super().__init__(); self.ids=set(); self.void={'meta','link','br','img','input','hr'}
    def handle_starttag(self,t,a):
        d=dict(a)
        if 'id' in d: self.ids.add(d['id'])
p=P(); p.feed(open('elixir-scramble.html').read())
need={'lang-select','role-select','role-sheet','overview'}
assert need<=p.ids, need-p.ids
print('OK', sorted(need & p.ids))
EOF
```
Expected: `OK ['lang-select', 'overview', 'role-select', 'role-sheet']`

- [ ] **Step 3: Commit**

```bash
git add elixir-scramble.html
git commit -m "Add Elixir Scramble role guide scaffold"
```

---

### Task 2: Data model and English copy (`ROLES`, `BUILDINGS`, `RESPONSE`, `I18N.en`)

**Files:**
- Modify: `elixir-scramble.html` (`<script>`)

- [ ] **Step 1: Add core data tables**

Inside the script, define:
```js
const BUILDINGS = {
  castle:    { name:'Elixir Castle', points:48, opens:'10:00', kind:'castle' },
  workshopW: { name:'West Alchemy Workshop', points:30, opens:'00:00', kind:'wolves' },
  workshopE: { name:'East Alchemy Workshop', points:30, opens:'00:00', kind:'wolves' },
  tentTopA:  { name:'Top Healing Tent', points:18, opens:'00:00', kind:'bears' },
  tentTopB:  { name:'Top Healing Tent', points:18, opens:'00:00', kind:'bears' },
  tentBotA:  { name:'Bottom Healing Tent', points:18, opens:'00:00', kind:'bears' },
  tentBotB:  { name:'Bottom Healing Tent', points:18, opens:'00:00', kind:'bears' },
  observatory:{ name:'Observatory', points:6, opens:'00:00', kind:'wolves' },
  relics:    { name:'War Relics', points:6, opens:'10:00', kind:'bears' },
  altar:     { name:'Cursed Altar', points:6, opens:'10:00', kind:'bears' },
  portal:    { name:'Migration Portal', points:6, opens:'00:00', kind:'wolves' }
};
const TEAM_OF = { W1:'wolves', W2:'wolves', W3:'wolves', W4:'wolves', W5:'wolves', W6:'wolves',
                  B1:'bears', B2:'bears', B3:'bears', B4:'bears' };
const ROLE_ORDER = ['W1','W2','W3','W4','W5','W6','B1','B2','B3','B4'];
const RESPONSE = [
  // phase 'opening' rows (00:00–10:00) and 'mid' rows (10:00+)
  {phase:'opening', building:'portal', label:'Migration Portal', anchor:'W1', primary:'W6', backup:'W5'},
  {phase:'opening', building:'observatory', label:'Observatory', anchor:'W2', primary:'W5', backup:'W6'},
  {phase:'opening', building:'workshopW', label:'West Workshop', anchor:'W3', primary:'W5', backup:'W6'},
  {phase:'opening', building:'workshopE', label:'East Workshop', anchor:'W4', primary:'W6', backup:'W5'},
  {phase:'opening', building:'tentsTop', label:'Top Healing Tents', anchor:'B1', primary:'B3', backup:'B4'},
  {phase:'opening', building:'tentsBot', label:'Bottom Healing Tents', anchor:'B2', primary:'B4', backup:'B3'},
  {phase:'mid', building:'portal', label:'Migration Portal', anchor:'W1', primary:'W6', backup:'W5 (if free)'},
  {phase:'mid', building:'observatory', label:'Observatory', anchor:'W2', primary:'W6', backup:'W5 (if free)'},
  {phase:'mid', building:'workshopW', label:'West Workshop', anchor:'W3', primary:'W6', backup:'W5 (if free)'},
  {phase:'mid', building:'workshopE', label:'East Workshop', anchor:'W4', primary:'W6', backup:'W5 (if free)'},
  {phase:'mid', building:'castle', label:'Elixir Castle', anchor:'W5', primary:'W5', backup:'W6 (on link)'},
  {phase:'mid', building:'relics', label:'War Relics', anchor:'B3', primary:'B3 (hold)', backup:'W6'},
  {phase:'mid', building:'altar', label:'Cursed Altar', anchor:'B4', primary:'B4 (hold)', backup:'W6'},
  {phase:'mid', building:'tentsTop', label:'Top Healing Tents', anchor:'B1', primary:'W6', backup:'B3 if Relics secure'},
  {phase:'mid', building:'tentsBot', label:'Bottom Healing Tents', anchor:'B2', primary:'W6', backup:'B4 if Altar secure'}
];
```
Also define `ROLE_MAP` per role mapping building ids to badge numbers `1` (opening) and `2` (10:00+ objective), e.g. `W5:{highlights:[{b:'observatory',n:1},{b:'workshopW',n:1},{b:'castle',n:2}]}`, `B3:{highlights:[{b:'tentsTop',n:1},{b:'relics',n:2}]}`, etc. (For tent pairs, map highlights both tent markers; use map node ids `tentTopA`/`tentTopB`.)

- [ ] **Step 2: Add `I18N.en`**

Structure:
```js
const I18N = {
  en: {
    lang: 'English',
    ui: { title, subtitle, chooseRole, langLabel, roleLabel, welcomeTitle, welcomeBody, teams:{...},
          labels:{yourBuildings, yourBattle, whoHelps, mapCaption, legend1, legend2, ...} },
    roles: { W1: { type, teamLabel, buildings:[{id, pts, buff, note}], phases:[{time, actions:[...]}], notes:[...] }, ... 10 roles },
    overview: { heading, sections: [ {id, title, html/markup data ...} ] }
  }
};
```
Include the full role copy from the spec tables: every role has `type` (Anchor pair / Reaction pair / Castle assault / Roaming reaction), `buildings` (id, points label, buff, note), `phases` (three entries with time labels `00:00–10:00`, `10:00–13:00`, `13:00–30:00` and 1–2 actions each), and `standing` reminder.

Overview sections 1–8 must include: battle timeline/scoring methods, buildings & buffs, role assignments table rows (from data), relocation doctrine, help signal + priority order, Castle plan, attendance rules, depleted/gathering rules, sources/footnote. Map source credit: "Map layout redrawn from the Last Asylum wiki Elixir Race map."

- [ ] **Step 3: Add syntax/data validation guard at end of script**

```js
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { BUILDINGS, ROLE_ORDER, RESPONSE, ROLE_MAP, I18N };
}
```
Wrap DOM init in `if (typeof document !== 'undefined') { ... }`.

- [ ] **Step 4: Run Node validation**

Extract the inline script to `/tmp/es-check.js` with Python and run a Node assertion:
```bash
python3 -I - <<'EOF'
import re
html=open('elixir-scramble.html').read()
scripts=re.findall(r'<script>(.*?)</script>', html, re.S)
open('/tmp/es-check.js','w').write(scripts[-1])
EOF
node - <<'EOF'
const fs=require('fs');
const src=fs.readFileSync('/tmp/es-check.js','utf8');
// strip the document init block not needed; evaluate with module shim
const m={exports:{}};
new Function('module','exports',src)(m,m.exports);
const {ROLE_ORDER,RESPONSE,ROLE_MAP,I18N}=m.exports;
if(ROLE_ORDER.length!==10) throw new Error('roles');
for(const r of ROLE_ORDER){
  const d=I18N.en.roles[r];
  if(!d||!d.type||!d.phases||d.phases.length!==3) throw new Error('bad role '+r);
  if(!ROLE_MAP[r]||!ROLE_MAP[r].highlights.length) throw new Error('bad map '+r);
  for(const h of ROLE_MAP[r].highlights) if(!h.b||![1,2].includes(h.n)) throw new Error('bad highlight '+r);
}
if(RESPONSE.length<14) throw new Error('response rows');
console.log('OK roles', ROLE_ORDER.length, 'response rows', RESPONSE.length);
EOF
```
Expected: `OK roles 10 response rows 15`

- [ ] **Step 5: Commit**

```bash
git add elixir-scramble.html
git commit -m "Add Elixir Scramble role data, response matrix, and English copy"
```

---

### Task 3: Render role sheet, selectors, persistence, welcome state

**Files:**
- Modify: `elixir-scramble.html` (script + CSS)

- [ ] **Step 1: Implement selectors and persistence**

- Populate `#lang-select` from `Object.keys(I18N)` and `#role-select` with placeholder `Choose your role…` plus `<optgroup>` Wolves (W1–W6) / Bears (B1–B4) showing role code + short title from `I18N[lang].roles`.
- Read initial state from `URLSearchParams(location.search)` (`lang`, `role`), fallback to `localStorage` wrapped in try/catch, fallback `lang='en'`, no role. Validate values; ignore invalid.
- On change: update `URLSearchParams` via `history.replaceState`, save to localStorage in try/catch, re-render.

- [ ] **Step 2: Implement role sheet renderer**

`renderRole(code, lang)`:
- If no role: render welcome (`ui.welcomeTitle`, `ui.welcomeBody`, two team cards listing roles).
- Else render role header (team color stripe, role code, type, "2 players"), building cards (name, pts/s, buff, unlock, note), three phase rows, filtered response table (rows where role appears in `anchor`/`primary`/`backup` fields or label matches — show phase, building, anchor/primary/backup with the current role bolded), map placeholder `<div id="role-map">` filled by `renderMap(code, 'role')`, standing reminder list.
- Use a small helper `el(tag, attrs, children)` with textContent for all copy (no innerHTML from data except trusted static templates). Escape not needed when using DOM methods.
- Set `document.documentElement.lang = lang`.

- [ ] **Step 3: CSS for role sheet**

Style header, building cards (border + tinted surface by team), phase rows (time chip + bullets), response table (`.tablewrap` overflow-x auto), standing reminder. Type scale per mack-dataviz doc column: role code/title ~32px, section titles 22px, body 19–20px, tertiary floor 16px. Focus-visible outline on selects.

- [ ] **Step 4: Verify in Node + Chrome**

Run the extraction check from Task 2 plus a quick DOM-free logic test for `filterResponse(role)` by exporting it too. Expected pass. Then render with `~/.claude/skills/mack-dataviz/render-png.sh -s 1200x1800 elixir-scramble.html /tmp/es-desktop.png` (test with `?role=W5` via a temporary copy or set localStorage in temp HTML) and view the PNG with Read to check layout; check a phone width at 440px via temp copy with `width` forced or viewport meta (Chrome window 440x2400).

- [ ] **Step 5: Commit**

```bash
git add elixir-scramble.html
git commit -m "Render role sheets with language and role selectors"
```

---

### Task 4: Inline SVG battlefield map

**Files:**
- Modify: `elixir-scramble.html` (script + CSS)

- [ ] **Step 1: Define map geometry**

Add `MAP_NODES` with normalized coordinates (viewBox `0 0 760 720`): Observatory (~235,115), tentTopA (~500,115), relic (~385,195), workshopW (~150,285), tentTopB (~625,290), castle (~385,370), tentBotA (~150,425), tentBotB (~250,610), altar (~385,530), portal (~500,610), workshopE (~625,455); spawns West (40,370) / East (720,370); camps `{id:'campTop', x:450,y:155}`, `{id:'campBot', x:290,y:575}`. Add `MAP_LABELS` and badges. Every node has `role` owner (`W1` etc.), `kind` (wolves/bears/castle/gather), short + full label.

- [ ] **Step 2: Implement `renderMap(roleCode, mode)`**

- Inline SVG with `viewBox="0 0 760 720"`, `role="img"`, `aria-label` from caption. Include background grid/border, spawn shapes, camp markers (dashed green, "13:00"), building node rounded rects with name + role badge.
- `mode==='role'`: for selected role, highlight nodes whose ids are in `ROLE_MAP[role].highlights`; draw numbered circle badge (1 or 2) at top corner; add strong stroke + full opacity; all other buildings class `dim` (opacity .35, muted text). Number badges use `var(--wolves)`/`var(--bears)`/`var(--castle)` accordingly. If a highlight covers two tent nodes, both get the same number. Caption + legend below SVG explaining 1 = opening objective, 2 = objective that opens at 10:00 (or later role); plus source note. Add HTML note for roles with extra phase-2 duties (e.g., W6 roam note) from role copy.
- `mode==='overview'`: all nodes full opacity with owner role badge; no numbers. Same geometry. IDs/classes prefixed/scoped per figure so two SVGs don't collide (use inline attributes instead of shared CSS classes where possible; unique ids `map-role-*`, `map-full-*`).

- [ ] **Step 3: Check and render**

Node check: every highlight building id exists in `MAP_NODES`. Render desktop + phone screenshots with role W5/B3 selected, inspect for label overlap/clipping (house style: no overlapping text, 16px floor). Fix. Run palette validator for categorical colors used: `node /private/tmp/claude-502/bundled-skills/2.1.339/de1ddb73dc91e8a206f2e781e9a5e892/dataviz/scripts/validate_palette.js "#2a78d6,#eb6834,#7c5cd6" --mode light` and dark equivalent.

- [ ] **Step 4: Commit**

```bash
git add elixir-scramble.html
git commit -m "Add inline SVG battlefield map with numbered role highlights"
```

---

### Task 5: Strategy overview (collapsible sections)

**Files:**
- Modify: `elixir-scramble.html` (script + CSS)

- [ ] **Step 1: Render overview DOM**

Build `<details>` blocks from I18N overview data; first has `open`. Section list per spec: Battle at a glance; Buildings & scoring; Map & role assignments; Relocations & cooldowns; Help signal & response priority; Castle plan; Attendance & missing players; Depleted players & gathering; Sources & footnote.
- Building chart: accessible HTML/SVG horizontal bars of points/sec per building with values labeled outside marks in ink tokens, one series (use building category color blue/orange/purple; legend for categories), include `<table>` view with all buildings and buffs. Bars sorted descending; zero baseline; no label collisions; hover not required (static doc chart) but include `<title>` tooltips on bars.
- Full map (`renderMap(null,'overview')`) + role assignment table + full response matrix tables (opening and after 10).
- Footnote `*` on scoring rates; source credit for map.

- [ ] **Step 2: Verify**

Node check that all overview section ids exist and details elements are produced; run render at desktop width and inspect. Ensure first overview details is open.

- [ ] **Step 3: Commit**

```bash
git add elixir-scramble.html
git commit -m "Add collapsible strategy overview to Elixir Scramble guide"
```

---

### Task 6: Responsive, print, accessibility polish + visual verification

**Files:**
- Modify: `elixir-scramble.html` (CSS + minor JS)

- [ ] **Step 1: Polish**

- At `max-width: 560px`: stack controls, reduce heading sizes, role sheet single column, ensure no horizontal page overflow (`overflow-x` only inside `.tablewrap` / map wrapper). Map wrapper `overflow-x:auto`; SVG `min-width:520px; width:100%; height:auto`.
- `:focus-visible` outlines, `prefers-reduced-motion` disables transitions.
- Print styles: hide topbar selects, show role sheet, overview maybe hidden or expanded; avoid page breaks inside cards.
- OG meta verification.

- [ ] **Step 2: Final visual pass**

Render screenshots (desktop light role W1, desktop dark optional, phone width) via `render-png.sh`, view with Read, fix any collisions/overflow. Check role switching in headless? At least validate JS syntax: `node --check /tmp/es-check.js`. Validate HTML ids again.

- [ ] **Step 3: Commit**

```bash
git add elixir-scramble.html
git commit -m "Polish responsive, print, and accessibility styles"
```

---

### Task 7: README, merge, publish, verify live

**Files:**
- Modify: `README.md` (repo layout table + live site links)

- [ ] **Step 1: Update README**

Add `elixir-scramble.html` to repo layout table and live-site line:
`Elixir Scramble role guide: https://macks22.github.io/KenzieBabyLAP/elixir-scramble.html`.

- [ ] **Step 2: Commit on branch and merge to main**

```bash
git add README.md && git commit -m "Document Elixir Scramble role guide"
git checkout main && git merge elixir-scramble-guide
git push origin main
```

- [ ] **Step 3: Verify live page**

Wait ~30–60 s, then:
```bash
curl -sI https://macks22.github.io/KenzieBabyLAP/elixir-scramble.html | head -5
curl -s https://macks22.github.io/KenzieBabyLAP/elixir-scramble.html | grep -c "role-select"
```
Expected: HTTP 200 and grep count ≥ 1. Report URL to user.
