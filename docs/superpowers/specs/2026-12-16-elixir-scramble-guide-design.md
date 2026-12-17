# Elixir Scramble Role Guide — Design Spec

_Date: 2026-12-16 · Game: Last Asylum: Plague · Event: Elixir Scramble · Alliance: RIOT_

## Goal

A single self-contained page on the KenzieBabyLAP GitHub Pages site that lets an individual
RIOT player pick their **language** and **role**, then read exactly what their role does in the
30-minute Elixir Scramble battle. Roles are durable assignments, not named players. The strategy
overview is common to everyone and collapsed below the role sheet.

Guiding principle: **every player knows what to do at any point in the battle, even if nobody
communicates.**

## Page structure

File: `elixir-scramble.html` at the root of `~/workspace/last-asylum-kingdom-war/pages-site`
(published to `https://macks22.github.io/KenzieBabyLAP/elixir-scramble.html`).

### Sticky top bar
- Page title and two native `<select>` controls: **Language** (English for now) and **Role**
  (option groups: 🐺 Wolves W1–W6, 🐻 Bears B1–B4).
- Selection is persisted in the URL (`?role=W1&lang=en`) and `localStorage`. A lead can post a
  role-specific link in Discord and the player lands on their sheet. Invalid values fall back
  gracefully.
- With no role selected, show a short welcome ("Choose your role above") and two team cards
  listing what each role owns.

### Section 1 — Your Role (role-specific, re-rendered on dropdown change)
- **Role header:** animal, role code, role type (Anchor / Reaction / Castle assault), partner pair.
- **Your buildings:** cards showing building name, points/sec, buff, unlock time (00:00, 10:00,
  13:00 for camps), and this role's hold/capture instructions.
- **Your battle:** three phase rows (00:00–10:00, 10:00–13:00, 13:00–30:00) with 1–2 role-specific
  action bullets each, including relocation timing tips.
- **Who helps whom:** the matrix rows involving this role — who backs me up, who I back up,
  priority when two things are linked.
- **Field map:** inline SVG schematic with this role's objective(s) highlighted **and numbered**
  (`1` = opening objective at 00:00; `2` = objective that opens at 10:00 or later), all other
  buildings dimmed but still legible. Caption carries the legend and source note.
- **Standing reminder:** link the building for help · relocate to fight, not patrol · fight for
  points, not kills.

### Section 2 — Strategy Overview (common to all; collapsible `<details>` blocks, first open)
1. Battle at a glance — rules, timeline, scoring methods
2. Buildings & scoring — values table + compact bar chart, buffs
3. Map & role assignments — full map with all role badges + full pair table
4. Relocations & cooldowns
5. Help signal & response priority
6. Castle plan
7. Attendance & missing players
8. Depleted players & gathering
9. Sources & footnote

## Game facts (confirmed unless marked)

- 20 starting participants + up to 10 substitutes; 5-minute preparation; 30-minute battle.
- Timeline: 00:00 Alchemy Workshops ×2, Healing Tents ×4, Observatory, Migration Portal open;
  10:00 Elixir Castle, War Relics, Cursed Altar open; 13:00 herb gathering camps appear; 30:00
  battle ends, highest score wins.
- Scoring: building capture, building occupation (points/sec), Breach Points (Medkits from
  breached buildings, both alliances can collect), Camp Points (herbs from 13:00).
- Points/sec per building (community-reported, `*` footnote): Castle 48, Alchemy Workshop 30,
  Healing Tent 18, Observatory 6, War Relics 6, Cursed Altar 6, Migration Portal 6.
- Buffs (confirmed by Mack):
  - Observatory: +10% allied scoring.
  - Cursed Altar: −15% enemy hero atk, def, hp.
  - War Relics: +15% allied hero atk, def, hp.
  - Migration Portal: −50% relocation cooldown.
- Relocation: free but limited by a cooldown (reported ~2 min, 1 min with Portal); relocating
  recalls marching troops; if a base is burned to zero the player returns to the safe zone and
  must wait for relocation/teleport to return; players waiting in the safe zone can still send
  marches at nearby buildings.
- Footnote retained on the page: scoring rates, cooldown length, and battlefield building-link
  support are community-reported and should be confirmed in-game.

## Battlefield map

Source: Last Asylum wiki "Elixir Race: battlefield map"
(`https://wiki-last-asylum.com/api/media/file/elixir-race-map-en.webp`), which matches the
transcript's coordinates. Redraw as inline SVG in the site's house style (do not embed the image).

Positions (approximate, schematic):
- Observatory — upper left-center; War Relics — upper center; **Top Healing Tent A** — top right;
  **Top Healing Tent B** — right middle; Elixir Castle — center; West Alchemy Workshop — left;
  East Alchemy Workshop — right; **Bottom Healing Tent A** — left middle; Cursed Altar — lower
  center; **Bottom Healing Tent B** — lower left; Migration Portal — lower right-center.
- Alliance spawns/entrances — left middle (West) and right middle (East).
- Herb camps (13:00, from transcript): between War Relics and top Healing Tents; between Cursed
  Altar and bottom Healing Tents.
- Medkits/Breach Points are dynamic; shown only as a legend note, not fixed map marks.

## Team structure and roles

10 roles, each a pair of 2 players. Roles are fixed regardless of spawn location.

### 🐺 Wolves — critical objective control (12 players, 6 pairs)
Stronger combat players.

| Role | Type | Opening (00:00) | From 10:00 |
|---|---|---|---|
| W1 | Anchor | Migration Portal | Hold Portal |
| W2 | Anchor | Observatory | Hold Observatory |
| W3 | Anchor | West Alchemy Workshop | Hold Workshop |
| W4 | Anchor | East Alchemy Workshop | Hold Workshop |
| W5 | Reaction → Castle | Primary responder: Observatory, West Workshop (backup: Portal, East Workshop) | Relocate to Elixir Castle and attack; avoid relocations from ~09:00 to be ready |
| W6 | Reaction → roamer | Primary responder: Migration Portal, East Workshop (backup: Observatory, West Workshop) | Roaming reaction: primary for Portal, Observatory, both Workshops, both tent pairs; Castle backup on link |

### 🐻 Bears — secondary battlefield control (8 players, 4 pairs)
Balanced mix of experienced and developing players; also primary herb gatherers.

| Role | Type | Opening (00:00) | From 10:00 |
|---|---|---|---|
| B1 | Anchor | Top 2 Healing Tents (one player per tent; partners support each other) | Hold + gather |
| B2 | Anchor | Bottom 2 Healing Tents (one player per tent; partners support each other) | Hold + gather |
| B3 | Reaction → Relics | Primary responder: B1 top tents (backup: B4) | Capture and hold War Relics; assist top tents only if Relics secure; gather nearby camp at 13:00 when safe |
| B4 | Reaction → Altar | Primary responder: B2 bottom tents (backup: B3) | Capture and hold Cursed Altar; assist bottom tents only if Altar secure; gather nearby camp at 13:00 when safe |

## Response matrix

Opening (00:00–10:00):

| Building / objective | Anchor | Primary responder | Backup |
|---|---|---|---|
| Migration Portal | W1 | W6 | W5 |
| Observatory | W2 | W5 | W6 |
| West Alchemy Workshop | W3 | W5 | W6 |
| East Alchemy Workshop | W4 | W6 | W5 |
| Top Healing Tents | B1 | B3 | B4 |
| Bottom Healing Tents | B2 | B4 | B3 |

After 10:00:
- W5 attacks Castle and stays on it; does not respond to anchor links.
- W6 is primary responder for all Wolves anchor buildings and both Bears tent pairs; Castle
  backup only when W5 links the Castle.
- B3 holds War Relics, B4 holds Cursed Altar as anchors after capture; they assist their adjacent
  tent pair only while their own building is secure.

Priority order when one pair cannot answer everything:
**Migration Portal → Workshops → Observatory → Castle → War Relics / Cursed Altar → Healing
Tents → opportunistic captures.** If the primary responder is on cooldown or already in a fight,
the backup responds. Re-linking a building means "send the backup."

Castle escape valve: if the Castle is not secured by 13:00, or W5 is burned out/exhausted, W5
stops contesting and becomes a second roaming reaction pair alongside W6. Never feed a lost
Castle.

## Standing doctrine

- **Communication:** one signal — link the building in chat when help is needed; link again for
  backup. No translated instructions or acknowledgments needed.
- **Relocations:** anchors relocate once and hold; reaction pairs relocate directly to the
  contested objective, fight together, stay put afterward until the next justified relocation;
  never patrol, never chase; preserve cooldowns for high-priority fights and the Castle opening;
  displaced players support home-side objectives from the safe zone while waiting.
- **Concede rule:** anchor fails to hold → link. Anchor + responder still cannot win → stop
  attacking, don't feed troops; stay nearby if safe, capture nearby unoccupied buildings or
  gather; return when the enemy leaves or is vulnerable. Fight for points, not kills.
- **Gathering:** Bears actively gather from the two camps from 13:00 near their assigned
  objectives; Wolves gather with spare squads only when combat readiness is not compromised.
  Collect nearby Medkits/Breach Points opportunistically.
- **Depleted/exhausted:** combat ready → normal duties; depleted → avoid major fights, hold or
  capture undefended buildings, gather, collect Medkits; exhausted → gather from nearest camp
  (if troops remain). Resume normal duties if combat strength recovers. Deliberate bait tactics
  are excluded from the initial strategy.

## Attendance & missing players

- **One partner missing:** hold the primary objective alone, skip secondary duties, link for help
  earlier. A tent anchor holds only the closer/home-side tent. An unpaired odd player reinforces
  the nearest active pair.
- **Role missing entirely:** abandon coverage in reverse priority order — Healing Tents first
  (enemy-side/farther-from-spawn pair before the home-side pair), then dedicated War Relics /
  Cursed Altar anchors, then the Castle assault. Always preserve at least one reaction pair, the
  Migration Portal, both Workshops and the Observatory.
- **12 players:** core is W1–W6 (six Wolves pairs). Below 12: drop W5 / skip Castle, then
  Observatory, then concentrate on Portal + Workshops + one reaction pair.

## Technical design

- Single self-contained HTML file (inline CSS/JS; only external request is Google Fonts Inter +
  Space Grotesk, matching existing pages). Light/dark CSS tokens via `prefers-color-scheme` and
  `data-theme`, mobile-first (players open from Discord on phones), print styles for the role
  sheet. OG title/description/type meta for Discord link cards.
- Inline `ROLES` metadata table and `I18N` dictionary keyed by language (`en` initially). Role
  dropdown is driven by `ROLES`; all visible strings, including role sheets and overview, come
  from `I18N`. Adding Russian/German later = add one dictionary + `<option>`.
- URL + localStorage persistence for `lang` and `role`. Native `<select>`s; `aria-live` on the
  role sheet container; honor `prefers-reduced-motion`.
- Map: inline SVG schematic redrawn from the wiki layout with role-selected highlights and
  numbered badges (1 = opening, 2 = 10:00-plus objective); dimmed other buildings. Full-map
  variant in the overview showing all role badges. Work follows the `mack-dataviz` skill and
  `artifact-design` guidance.
- Overview `<details>` sections with the first open; no JS framework, minimal JS for rendering.

## Publishing & repo changes

- Add `elixir-scramble.html` at repo root of `~/workspace/last-asylum-kingdom-war/pages-site`.
- Add a line for the new page in `README.md`.
- Commit and push to `main`; verify the GitHub Pages URL with `curl` (~30–60 s rebuild).
- Spec file kept under `docs/superpowers/specs/`.

## Out of scope (first version)

- Non-English translations (structure supports them).
- Named player assignments.
- Printable poster set beyond print CSS for the page.
- In-game verification of community-reported numbers and building-link support.
