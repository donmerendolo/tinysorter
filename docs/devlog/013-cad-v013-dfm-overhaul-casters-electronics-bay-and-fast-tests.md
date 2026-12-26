# Devlog 013 · CAD v0.13 DFM overhaul, casters, `-X` electronics bay, unified `C2–C4`, stub D-shaft, hood visor and fast core tests

Date: 2026-12-26. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (four focused briefs: Brief 1, Brief 2, Brief 3A, Brief 3B).

**Summary.** CAD `v0.13` resolves the real-world DFM, assembly, ergonomic and safety defects spotted during human 3D-viewer review of `v0.12`, splits `pytest` into a fast core suite (`91` tests in `~80–88 s`) plus `@pytest.mark.release`, adds a specification-tree search bar to `viewer.html`, and unifies `C2–C4` across both presets with zero `C4` overhang. Key mechanical upgrades include positive inward stave retention, mouth-flush `baffle 12`, two symmetric rear `608` axial thrust rollers (`1.083×` speed ratio), a `12 mm` front rolling track with `M8` washers, circular `Ø598 mm` `bottom_deck`, `hub_step` raised `+14 mm` on `hub_spacer`, unified `M5 × 50` through-bolts on `motor_bracket`/`bearing_housing`/tensioner, a removable `belt_guard`, `32` symmetric corner brackets, default total-lock `Ø40 mm` casters on `2 × 6 mm` (`12 mm`) birch corner sandwiches (zero tapped aluminum), a `-X` universal `6 mm` electronics bay + cable pass-through slot, `+11.24 mm` `C4` flap clearance, stub commercial `Ø3 × 40 mm` D-shaft flap pivots (no filing, no jaws), downward-sloped anti-bounce `hood_visor`s, cable zip-tie slots/clips, and consumables (`zip ties`, `threadlocker`, `CA`). Independent verification: **`208 passed in 523.69s (0:08:43), 0 warnings`** before the G6 `export.py` fix, then clean rebuild + **`91 passed in 88.37s (0:01:28), 0 warnings`** core re-run (`209` total with `118` release tests), `report` exit `0`, **`25` DXFs** (`24/25` fit `400 × 300 mm`), `6` PNG review sheets inspected, headless Edge (`1280×900` & `390×844, dpr = 3`) clean (`0` errors, `0` external requests). Nothing has been physically built yet (`G7` pending).

## BOM comparison (`v0.12 → v0.13`, `2+1`, `28` bins, `[E]`)

All prices are estimates `[E]`. Certified external `24 V 120 W` PSU remains non-negotiable (`psu_cuts = 0`).

| | `c1_c4` v0.12 | `c1_c4` v0.13 | `stave_helical` v0.12 | `stave_helical` v0.13 |
|---|---:|---:|---:|---:|
| Exact count (`Used`) | `462.99 €` | **`501.28 €`** | `466.33 €` | **`508.25 €`** |
| With spares (`Order`) | `489.51 €` | **`525.84 €`** | `497.96 €` | **`542.85 €`** |
| EU packs and kits | `395.63 €` | **`435.44 €`** | `398.97 €` | **`442.41 €`** |
| With non-safety further cuts | `372.63 €` | **`412.44 €`** | `375.97 €` | **`419.41 €`** |
| Adult-only bench prototype *(never classroom)* | `354.63 €` | `394.44 €` | `357.97 €` | `401.41 €` |
| Fasteners used (incl. washers) | `411` | `555` | `568` | `740` |
| Small hardware, `Used / Order` | `443 / 735` | `591 / 900` | `612 / 960` | `793 / 1175` |
| PLA / PETG (g) | `151 / 555` (`706`) | `175 / 582` (`757`) | `151 / 573` (`724`) | `175 / 600` (`775`) |
| `2020` extrusion (m) | `10.5` | `10.594` | `10.5` | `10.594` |
| `3 mm` birch, net / gross (m²) | `1.946 / 4.44` | `2.034 / 4.56` | `2.232 / 5.04` | `2.262 / 5.04` |
| `6 mm` birch, net / gross (m²) | `0.309 / 0.48` | `0.472 / 0.72` | `0.551 / 1.20` | `0.713 / 1.56` |
| Feeder laser beds (`400 × 300`, incl. tools) | `0` | `1× 3 mm` | `6× 6 mm`, `5× 3 mm` | `7× 6 mm`, `5× 3 mm` |

- **What drove the `+38–42 €` (`Used`) / `+40–43 €` (packs) delta vs `v0.12`:** 4 total-lock `Ø40 mm` PU swivel casters, `+8` opposing corner brackets (`24 → 32`, upgraded EU corner kit), new birch DXF sheets (`electronics_plate_6mm`, `caster_plates_6mm`, `cartridge_mouth_ring`), `M8` flat washers (`15` on `stave_helical`), unified `M5 × 50` bolts, `bearing_shim`, `belt_guard`, `cable_clip_2020`, and `Consumables` (`+7.00 €`: zip ties, medium blue threadlocker, cyanoacrylate).
- **3+1 delta:** **`+32.87 €`** (`36` bins; `v0.12` was `+32.62 €`).
- **Laser sheets:** **`25` DXFs** (`24/25` fit `400 × 300 mm`; only `bottom_deck_6mm.dxf` is `598.1 × 598.1 mm`). `c1_c4` now also includes the 10 `feeder_plate` holes and `drill_template_3mm.dxf`. (G6 audit caught and fixed `export.py` skipping all 13 machine DXFs on clean builds because `feeder_sheets(PRESETS["c1_c4"])` became truthy once `drill_template_3mm` was added.)

## What changed across the four briefs

### Brief 1 · Fast core tests & viewer search (`0.13.0`)
- Bumped package version `0.12.0 → 0.13.0` (`pyproject.toml` + `uv.lock`).
- Split `pytest` into a default fast core (`-m 'not release'`) and `@pytest.mark.release` (slow full-matrix, `3+1`, alternate-config, STEP, report, and full BOM-picture checks), pruned `12` redundant/constant-echo tests, added `tests/conftest.py` worker sharing, and added an exact OBB pre-filter (`_Meet`) in `analysis.py` (`0` missed overlaps vs brute force across `1,238` pairs).
- Added `#treeSearch` specification-tree search box in `viewer.html` (case-insensitive, space matches `_`, expands matching branches, `Enter` selects & centers first hit, `Esc` clears search while keeping selection, mobile `font-size: 16px` to prevent zoom).

### Brief 2 · Helical cartridge DFM, unified `C2–C4` layout & drum
- **Inward stave retention:** added `cartridge_mouth_ring` near the mouth alongside rear retention so moving any of the 8 staves radially inward by `0.5 mm` hits **`15.0 mm³`** of solid birch at both ends.
- **Mouth-flush last baffle:** extended `baffle 12` to **`0.344 mm`** from `LENGTH = 280.0 mm` (was `7.0 mm`), keeping its `21 mm` tab slot `10.2 mm` inside the rim.
- **Two symmetric rear `608` axial thrust rollers:** removed cantilevered `thrust_post` and the single `4.50×`-scrubbing near-axis roller; mounted two `608` rollers at **`r = 87.9 mm, ±47°`** on perpendicular `thrust_arm` boards bolted to `yoke_low` (speed ratio **`1.083×`**, gravity lift-off preserved).
- **`12 mm` front rolling track & `M8` washers:** doubled `cartridge_flange` to `12 mm` (`8.0 mm` full tire contact, `2.5 / 1.5 mm` axial margins, `2.5 mm` clear of gear teeth; `drive_pinion` shoulder overlaps `~9.2 mm`); tire-to-yoke clearances widened to **`2.6 mm`** (rear) and **`11 mm`** (front); added **`15 × m8_washer`** across all 5 M8 axles in CAD and BOM.
- **Tabbed cradle & zip-tie slots:** added 2 flush through-tabs per stringer into closed slots of `feeder_subplate_6mm.dxf`, plus rounded `5 × 2.5 mm` zip-tie slot pairs (`≥ 7.5 mm` wood ligament) on stringers, `c2_stand`, and `c3_stand`.
- **Unified `C2–C4` layout (zero `C4` overhang):** `C2` (`−20.9, 16.6`, exit `70°`, travel `241°`/`235°`), `C3` (`47.7, 204.8`, exit `−26°`, travel `276°`), and `C4` (`227.9, 116.9`, exit `−87°`, travel `241°`) now sit at identical `(X, Y, Z)` positions in both presets (`feeder_plate` X-span `−140.9..347.9 mm`, strictly inside `−330..352 mm`), preserving a **`189 mm`** empty full-depth right-side (`−X`) laptop strip.
- **Drum:** circular **`Ø598 mm`** `bottom_deck` (`598.1 mm` w/ kerf), and `hub_step` raised `+14 mm` (`z = 14..17 mm`) on a `11.4 g` support-free `hub_spacer` (`4.2 mm` min wall) clamped by `M3 × 30` screws into existing collar nuts (`6.5 mm` overlap even when lifting a bin `10.5 mm`).

### Brief 3A · Frame, drive, casters & `-X` electronics bay
- **Unified `M5 × 50` through-bolts (`7` pcs):** `motor_bracket` (`4 × M5 × 50` through `43.5 mm` PETG layers; smooth cove fillet up to the print bed; `141 g`, `4.17 mm` min wall), `bearing_housing` (`2 × M5 × 50` through `41 mm` pillar + new `3 mm` birch `bearing_shim`; heads `51 mm` above `level_1` bins), and reinforced pull tensioner yoke (`5.0 mm` min wall, `7 mm` web, `M5` washers under head and nut, straight Allen-key access across `−9 / 0 / +9 mm`).
- **Removable `belt_guard`:** starts at `r = 305.5 mm` (`5.5 mm` clear of the `Ø600` ring sweep), `4.0 mm` above `gt2_belt` across `±9 mm` shift, `0 mm²` overhang.
- **`32` corner brackets (`+8` opposing):** symmetric opposing brackets on `base_cross_beam`, `gantry_beam`, and `chute_post` (`64` T-slot screws).
- **Default total-lock `Ø40 mm` PU swivel casters:** mounted on `2 × 6 mm` (`12 mm`) glued+bolted birch corner sandwich plates (`caster_plates_6mm.dxf`, `370.8 × 145.3 mm`, `> 6×` bending margin in a `100 N` lateral curb bump), eliminating all 4 tapped M5 post bores (**zero tapped/drilled aluminum**). `feet = 68 mm` (`56 mm` caster + `12 mm` sandwich).
- **`-X` universal electronics bay & cable routing:** `396.1 × 296.1 mm` `electronics_plate_6mm.dxf` (`z = 410..706 mm`, `125 mm` clear of the upper drum, `≥ 5 mm` wood ligaments) with VESA `75 × 75` / `100 × 100`, Raspberry Pi / SKR Pico (`58 × 49` & `76 × 49`), Orange Pi 5 (`94 × 56`), and PSU/USB-hub zip-tie slots; rounded cable pass-through slot in `feeder_plate` (behind the laptop deck); `8 × cable_clip_2020`; tie ears on `motor_bracket` and `as5600_holder`. `hub_assembly_gauge_3mm.dxf` (`300.2 × 260.3 mm`) packs all gauges and shims.

### Brief 3B · Chute, stub D-shaft, hood visor, consumables & build
- **`+11 mm` clearance under `C4`:** raised `feeder_plate` to `718 / 727 mm` (`under_plate / top`). Closed `flap_1` tip sits at `z = 715.76 mm`: **`2.24 mm`** below the plate (`< 3.2 mm` thinnest plate) and **`11.24 mm`** below `C4` (was `0.24 mm`). `chute_upper` runs flush under the plate (`398.0 mm`), and the plate cutout is **`91 × 91 mm`** (flush with chute bore).
- **Stub commercial pivots (zero filing, zero jaws):** `Ø3 × 40 mm` commercial stainless D-shaft (`+Y` servo side, `20 mm` into blind D-socket in `flap_panel`) + `Ø3 × 20 mm` commercial stainless dowel pin (`−Y` free side, `10.3 mm` inside flap, retained inward by collar). Zero internal screws/nuts/slits in `flap_panel`; `0 mm²` overhang.
- **Anti-bounce `hood_visor`:** added downward-sloped `3 mm` birch deflectors on both mouths extending inward to `r = 95 mm` (`6.2 mm` above bins, `≥ 20 mm` below `hub_ledge` above; `hood_mouth` bumped `65 → 66.5 mm` keeping **`55.1 mm` throat** and `Ø48 mm` sphere passing clean).
- **Chute zip-tie management:** 3 external ears with `5 × 2.5 mm` slot pairs on the chute plus 2 ears per `chute_bracket` (all clear of flaps, `0 mm²` overhang).
- **Consumables & polish:** added `zip ties 2.5 × 100 mm` (`2.00 €`), `medium blue threadlocker` (`3.00 €`), and `cyanoacrylate adhesive` (`2.00 €`) to `bom.py`, updated `Wood glue` note for corner caster sandwiches, fixed `thumbs.py` (`4` gauges note, caster assembly thumbnail, `m5_locknut` scale), and refreshed `render.py` heights & closeups for all `v0.13` parts.

## Physics measured on solids (`tinysorter-cad report`)

| Metric | `c1_c4` | `stave_helical` |
|---|---:|---:|
| Footprint / bounding box (mm) | `682 × 660 × 1232` | `682 × 660 × 1141.8` |
| `feeder_plate` top / loading height (mm) | `727` / `1232` | `727` / `833.3` |
| Empty mass / tipping push at plate top | `22.35 kg` / `44.1 N` | `23.26 kg` / `48.6 N` |
| Drum mass empty / loaded / inertia (`2+1`) | `5.79 / 11.91 kg` / `0.428 kg·m²` | `5.79 / 11.91 kg` / `0.428 kg·m²` |
| Drum NEMA 17 margin, `2+1` (`3 s` / `2 s`) | **`2.36×`** / `1.22×` | **`2.36×`** / `1.22×` |
| Drum NEMA 17 margin, `3+1` (`3 s` / `2 s`) | **`2.26×`** / `1.16×` | **`2.26×`** / `1.16×` |
| GT2 belt pull (`3 s` / limit / full hold) | `13.3 N` (`3.28×`) / `31.4 N` / `62.8 N` | `13.3 N` (`3.28×`) / `31.4 N` / `62.8 N` |
| Stock belt shift (`950-2GT-10` / `960-2GT-10`) | `−3.43 / +1.63 mm` | `−3.43 / +1.63 mm` |
| Feeder gear & NEMA 17 margin (`20°`, `ε = 1.69`) | — | **`3.46×`**, `2.1 N` tooth force, `5.6 N` thrust |
| Hood throat / stream-to-divider gap | `55.1 mm` / `1.95 mm` | `55.1 mm` / `1.95 mm` |
| `45°` bin worst-case front tipping margin | `14.8 mm` (`15.9°`) | `14.8 mm` (`15.9°`) |

## Output file sizes (raw / gzip)

| File | v0.12 raw | v0.13 raw | v0.13 gzip |
|---|---:|---:|---:|
| `bom.html` | `1,167,058 B` | **`1,287,755 B`** | `281,805 B` |
| `bom.json` | `98,461 B` | **`111,695 B`** | `17,323 B` |
| `viewer.html` | `6,162,532 B` | **`7,706,088 B`** | `1,940,903 B` |
| `index.html` | `5,657 B` | **`6,069 B`** | `1,802 B` |
| `tinysorter_c1_c4.glb` | `8,448,424 B` | `8,434,404 B` | `855,972 B` |
| `tinysorter_stave_helical.glb` | `13,174,452 B` | `13,317,348 B` | `1,567,704 B` |

## Key DXF sheet sizes (`≤ 400 × 300 mm` except `bottom_deck_6mm`)

| DXF | Size (mm) | DXF | Size (mm) |
|---|---:|---|---:|
| `chute_upper_3mm` | `398.2 × 237.8` | `electronics_plate_6mm` | `396.1 × 296.1` |
| `chute_lower_3mm` | `398.2 × 280.7` | `caster_plates_6mm` | `370.8 × 145.3` |
| `hood_3mm` | `338.3 × 297.1` | `hub_assembly_gauge_3mm` | `300.2 × 260.3` |
| `hood_top_3mm` | `383.0 × 297.2` | `drill_template_3mm` | `397.3 × 294.1` |
| `feeder_stands_6mm` | `397.9 × 296.4` | `bottom_deck_6mm` | `598.1 × 598.1` |

## Workflow metrics (`v0.12` monolith vs `v0.13` 4-brief split)

| Run | Active duration | Items | Outcome |
|---|---:|---:|---|
| `v0.12` monolithic (Runs 1–3) | `104.3 min` | `283` | `3×` compactions; `638.7 s` default `pytest` |
| `v0.13` Brief 1 (Runs 1–2, 1 user stop/resume) | `89.1 min` | `180` | `70` core tests in `83.4 s` |
| `v0.13` Brief 2 | `89.5 min` | `128` | `78` core tests in `78.6 s` |
| `v0.13` Brief 3A | `44.3 min` | `94` | `84` core tests in `81.5 s` |
| `v0.13` Brief 3B (Runs 1–3) | `33.9 min` *(38.7 m wall)* | `164` | `90` core tests (`~102 s`), `208` full (`523.7 s`); post-G6 fix: `91` core (`88.4 s`, `209` total) |

Splitting the work into focused briefs eliminated `v0.12`'s upfront repo-dump compaction thrash, cut default `pytest` feedback **`7.2×`** (`638.7 s → 88.4 s`), and cut the full `208`-test matrix **`18%`** (`638.7 s → 523.7 s`).

## Deviations & first-prototype checks

1. **Free-side `Ø3 × 20 mm` dowel pin (`chute.py`):** the `rod_collar` stops inward travel, while only a light press fit stops outward travel (a captive M3 nut would leave `0.25 mm` wall). **Check this press fit on the first printed flap.**
2. **Orange Pi 5 hole pattern (`electronics_plate_6mm.dxf`):** `94 × 56 mm` comes from secondary references. **Verify against a real board before cutting.**
3. **Motor belt lift (`frame.py`):** raised `belt_lift` `+1 mm` so `M5 × 50` clears the slot floor; motor shaft covers `9` of `10 mm` of belt width.
4. **Pulley outer side:** `belt_guard` shields the exposed belt triangle between the ring and `motor_bracket`; the outer side of the pulley stays open for tensioner-key access, recessed behind the yoke and bracket legs.
5. **Drum current limit:** still cap TMC2209 current to **`~65%`** (`31.4 N` limit vs `43.7 N` rated GT2 belt).
6. **Casters & `X_min`:** `feet = 68 mm` (`56 mm` caster + `12 mm` sandwich); caster bolts seat directly on the steel caster plate with washers under locknuts only. `stave_helical` right edge reaches `X_min = −140.9 mm` (`189 mm` free laptop strip on `−X`).
7. **Mouth & visor:** `hood_mouth` bumped `65 → 66.5 mm` so `hood_visor` preserves `55.1 mm` throat; visor outer edge meets `hood_roof` at `~168–170 mm` above bin base.
8. **Optional `FURTHER` tapping note:** retained solely as an explicit advanced option requiring an M5 tap (default build has zero tapped holes).

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`[E]` estimates, secondary Orange Pi pattern & limits noted) |
| G2 · Calculation | Passed (independent `208 passed in 523.69s (0:08:43), 0 warnings`, then post-G6 fix **`91 passed in 88.37s (0:01:28), 0 warnings`** core / `209` total & `report` exit `0`) |
| G3 · Disagreements | Passed (all 8 deviations & bench checks documented openly) |
| G4 · Hygiene | Passed (`0` leaks, `0` unapproved URLs, `bom.json` URL-free, `bom.html` `1.29 MB`) |
| G5 · Reference intact | Passed (`6/6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (**caught & fixed `export.py` omitting 13 machine DXFs on clean builds → `25/25` fresh DXFs**; `spawn` `4/4`, runtime deps `["build123d>=0.15.0"]` only, `psu_cuts=0`, `bores=()` on posts, `6` PNGs + `tinysorter-v013.png` inspected, Edge `1280×900` & `390×844 dpr=3` clean) |
| G7 · Physical test | Pending |
