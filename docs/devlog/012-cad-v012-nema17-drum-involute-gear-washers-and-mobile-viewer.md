# Devlog 012 · CAD v0.12 NEMA 17 drum, 20° involute gear, thrust roller, washers/spares BOM, helical slider and mobile viewer fix

Date: 2026-12-25. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** CAD `v0.12` consolidates the model to **two presets** (`c1_c4` and `stave_helical`, retiring `short_stave_fixed` and `short_rolled_helical`), swaps the drum drive from NEMA 23 to **NEMA 17** so one EU 5-pack covers all five steppers (`−22 €` base motor cost, `2.37×` margin at `180° / 3 s` on `2+1`), upgrades the cartridge drive to a standard **`20°` involute spur gear (`ε = 1.69`, `1.74 mm` pinion tip) with a smooth `Ø210` rolling track**, removes `discharge_guide` and the 12 loose `baffle_riser` wedges (switching to `17.77°` butt-mitred baffles stepped down `1.5 mm` at the wall), and adds a **rear `608` axial thrust roller** (`5.3 N`) keeping one-handed lift-off unobstructed. It also raises the GT2 belt `+1.5 mm`, closes the `as5600_holder` roof with captive M3 nuts, thickens thin walls and relaxes FDM/wood fits, adds **flat M3/M5 washers (CAD + BOM)** plus **`Used` vs `Order` spare-pack quantities**, enables `pytest -n auto --dist worksteal` with subsystem markers, and lands three owner follow-ups: a **fix for the high-DPI mobile `Hide`/`Controls` runaway canvas bug**, a **single `GitHub` repo link** across the Pages HTML files, and a **`Helical angle` (`0°–360°`) slider** turning the barrel and meshed pinion at the exact `−84:20` ratio. Independent verification: **`200 passed in 638.65s (0:10:38), 0 warnings`**, `report` exit `0`, headless Edge at `390×844` (`dpr = 3`) & `1280×900` clean (`0` errors, `0` external requests). Nothing has been physically built yet (`G7` pending).

## BOM comparison (`2+1`, `28` bins, `[E]`)

All prices are estimates `[E]`. Certified external `24 V 120 W` PSU remains non-negotiable (`psu_cuts = 0`, `adult_cuts = 1`).

| | `c1_c4` v0.11 | `c1_c4` v0.12 | `short_stave_removable` v0.11 | `stave_helical` v0.12 |
|---|---:|---:|---:|---:|
| Exact count (`Used`) | `475.41 €` | **`462.99 €`** | `475.95 €` | **`466.33 €`** |
| With spares (`Order`) | — | **`489.51 €`** | — | **`497.96 €`** |
| EU packs and kits | `417.05 €` | **`395.63 €`** | `417.59 €` | **`398.97 €`** |
| With non-safety further cuts | `381.05 €` | **`372.63 €`** | `381.59 €` | **`375.97 €`** |
| Adult-only bench prototype *(never classroom)* | `363.05 €` | `354.63 €` | `363.59 €` | `357.97 €` |
| Fasteners used (incl. washers in v0.12) | `332` | `411` | `438` | `568` |
| Small hardware, `Used / Order` | — | `443 / 735` | — | `612 / 960` |
| PLA / PETG (g) | `128 / 590` | `151 / 555` (`706`) | `128 / 627` | `151 / 573` (`724`) |
| `3 mm` birch, net / gross (m²) | `1.95 / 4.44` | `1.946 / 4.44` | `2.25 / 5.16` | `2.232 / 5.04` |
| `6 mm` birch, net / gross (m²) | `0.31 / 0.48` | `0.309 / 0.48` | `0.54 / 1.08` | `0.551 / 1.20` |
| Feeder laser beds (`400 × 300`, incl. tools) | `0` | `0` | `5× 6 mm`, `6× 3 mm` | `6× 6 mm`, `5× 3 mm` |

- **Washers (`Used / Order`):** `m3_washer` DIN 125 `50 / 100` (`c1_c4`) and `88 / 150` (`stave_helical`); `m3_penny` DIN 9021 wide `4 / 5` (both); `m5_washer` DIN 125 `29 / 50` (`c1_c4`) and `37 / 50` (`stave_helical`).
- **EU pack highlights (`c1_c4`):** `5 × NEMA 17, EU warehouse` (`20.00 €` instead of `45.00 €` single-item), `5-axis mainboard + 5 × TMC2209` (`26.00 €` vs `30.50 €`), `3 × OV9732 + hub` (`24.00 €` vs `34.50 €`), `2 × poplar 3 mm 1220×2440` (`24.00 €` vs `38.40 €`), `2020 corner kit` (`12.00 €` vs `24.96 €`). The obsolete `"NEMA 17 instead of NEMA 23"` entry is removed from `FURTHER`.
- **3+1 delta:** **`+32.62 €`** (`36` bins; `+0.26 €` vs `v0.11`'s `+32.36 €` from added washers).
- **Laser sheets:** **`22` DXFs** (`21/22` fit `400 × 300 mm`; only `bottom_deck_6mm.dxf` is `579.7 × 579.7 mm`).

## Mechanical upgrades measured on solids (`report_v012.json`)

| Metric | Value | Notes |
|---|---|---|
| Drum NEMA 17 margin, `2+1` (`11.83 kg`, `0.424 kg·m²`) | **`2.37×`** (`3 s`) / `1.23×` (`2 s`) | `0.40 N·m` holding, `0.20 N·m` dynamic, `9.4:1` |
| Drum NEMA 17 margin, `3+1` | **`2.27×`** (`3 s`) / `1.17×` (`2 s`) | Same `5`-motor pack |
| GT2 belt pull (`10 mm`, `43.7 N` rated) | `13.2 N` (`3 s`, `3.3×`) · `31.4 N` (limit) · `62.8 N` (full hold) | **Limit TMC2209 current to ~65%** |
| Stock belt shift | `960-2GT-10`: `+1.63 mm` · `950-2GT-10`: `−3.43 mm` | `±9 mm` slot travel |
| Belt Z-clearances / wheel upper rim | `2.5 mm` base · `3.5 mm` ribs · **`1.7 mm`** rim | Was `0.55 mm` rim; deck raised `+2 mm` |
| `motor_bracket` / `tensioner_slide` mass & wall | `132 g` (`4.17 mm`) / `3.84 mm` | Was `171 g` (NEMA 23) |
| `20°` involute gear (`m = 2.5`, `84T / 20T`, `6` cuts/flank) | **`ε = 1.69`**, pinion tip **`1.74 mm`** | Was `14.5°`, `ε = 1.08`, `1.24 mm` tip |
| Smooth rolling track & feeder motor | `Ø210 mm`, **`3.6×`** margin (`0.056 N·m`), `2.0 N` tooth force | Hold-down margin `6.3×`; `drive_pinion` **`18 g`** (only feeder print) |
| Rear `608` axial thrust roller (`thrust_post`) | **`5.3 N`**, `5.5 mm` off center | Rolls without scrubbing; one-handed vertical lift-off kept |
| Butt-mitred baffles (zero loose risers) | `13` boards, `17.77°`, `1.5 mm` wall step | `1.05–1.31 mm` slits (`< 3.2 mm`); `4.6 mm` higher at inner crest |
| Empty mass / tipping push (`c1_c4` / `stave_helical`) | `20.61 kg` (`49.1 N`) / `21.41 kg` (`56.5 N`) | `Ø80 mm` ball clears C2 ring by `0.10 mm` |
| Thinnest walls & ligaments | `shaft_coupler` `4.78` · `shaft_collar` `3.57` · `bearing_housing` `5.5` · `magnet_cap` `2.47` · `as5600_holder` roof `3.0` · bottom-bin slot `3.60` · chute pivot `~3.65 mm` | `as5600_holder` gets `M2×6` + captive `M3` nuts on `45°` seats |
| Realistic FDM/wood fits | `6807`: `0.125 mm/side` · magnet: `Ø8.20` · spigot: `0.15 mm/side` · `2020` bores: `20.4` · hoop play: `0.25–0.30` · dry/glued joints: `0.08 / 0.15 mm` | Enforced in `pytest` |

- **Rear end clarity:** `detail_cartridge_and_drive.png` adds an exploded rear-end view and bayonet close-up showing `cartridge_rear_hoop` (`6 mm`, octagonal bore), `cartridge_rear_lock` (`3 mm`, 8 inward teeth locked into stave corner notches at `22.5°`), `4` odd `M3×12` screws keeping hoop+lock together permanently, `4` even `M3×16` screws holding the removable `3 mm` `cartridge_back_cap`, and the rear `608` thrust roller.
- **Spare mounting holes:** unused `Ø3.2 mm` M3 hole patterns added on `yoke_high`, both `stringer`s, `feeder_subplate`, and upper chute walls (`≥ 3.0 mm` ligaments).

## Three follow-up fixes landed in `v0.12`

1. **Mobile `Hide` → `Controls` runaway canvas bug (`viewer.html`):** on `≤ 640 px` screens, `body` uses `flex-direction: column-reverse`, `#view` lacked `min-height: 0; overflow: hidden`, and `<canvas id="c">` sat in normal flex flow while `resize()` set its backing buffer to `clientHeight * dpr` (`3×` on phones). Reopening `#panel` triggered a Flexbox `min-height: auto` → `ResizeObserver` feedback loop pushing the model upward off-screen. Fixed by clipping `#view`, setting `canvas { position: absolute; inset: 0 }`, clamping backing dimensions to `MAX_VIEWPORT_DIMS`, observing `#view` instead of `#c`, and calling `draw()` on toggle. Verified in headless Edge at **`390×844`, `dpr = 3`**: four consecutive toggles stayed locked at `844 / 2532` (collapsed) and `464 / 1392` (expanded), `viewTop = 0`.
2. **GitHub repository link across Pages HTML:** added `<a href="https://github.com/donmerendolo/tinysorter">GitHub</a>` to `index.html`, `bom.html`, and `viewer.html`. `bom.json` stays URL-free, and tests verify that this single anchor is the **only** external URL while blocking all external scripts, styles, fetches, and assets.
3. **`Helical angle` slider (`0°–360°`, `?helix=`):** visible on `stave_helical` only. `export.py` exports exact machine-world rotation axes for `helical_cartridge` (`+1.0×`) and `drive_pinion` + `m3_grub_8` + captured `m3_nut_1` (`−4.2× = −84/20`), and `viewer.html` applies Rodrigues rotation matrices around both axes. A new regression test verifies solid centers at `turn = 37.5°` match `short_helical(STAVE, turn=37.5)` within `0.1 mm`.

## Output file sizes (raw / gzip)

| File | v0.11 raw | v0.12 raw | v0.12 gzip |
|---|---:|---:|---:|
| `bom.html` | `1,388,660 B` | **`1,167,058 B`** | `249,898 B` |
| `bom.json` | `184,372 B` | **`98,461 B`** | `15,230 B` |
| `viewer.html` | `6,214,626 B` | **`6,162,532 B`** | `1,599,405 B` |
| `index.html` | `7,497 B` | **`5,657 B`** | `1,750 B` |
| `tinysorter_c1_c4.glb` | `7,395,216 B` | `8,448,424 B` | `802,480 B` |
| `tinysorter_stave_helical.glb` | `10,665,348 B` | `13,174,452 B` | `1,426,106 B` |

## Deviations & build risks

1. **`COLLAR_BOLTS`** sits at `±16.1 mm` (not `±16.5 mm`, which left a `2.7 mm` wall).
2. **Stepped baffles:** `17.77°` lean with `−1.5 mm` step at the wall leaves the next board `4.6 mm` *higher* at the inner crest (unavoidable with flat boards).
3. **`drive_pinion`** weighs `18 g` rather than `~14 g`.
4. **Rear thrust roller** sits `5.5 mm` off cap center to roll instead of scrub.
5. **Deck & lowest level** raised `+2 mm` to clear the raised GT2 belt.
6. **Flap clamp `M3×5`** fills `1.6 mm` of the `2.4 mm` nut (as in `v0.11`); `M3×6` would protrude `0.2 mm` into the chute.
7. **Remaining thin spots:** `0.94 mm` where M2 pilots exit the sensor holder's cone, `1.17 mm` at the wheel's M5 countersinks, and `1.5 mm` on the flap's front wall.
8. **Build risks:** limit drum **TMC2209 current to ~65%** (`62.8 N` full holding pull vs `43.7 N` rated GT2 belt); design speed is **`3 s` / `180°`** (`2 s` leaves minimal reserve); without `discharge_guide`, pieces exiting `> 40°` off center from the cartridge mouth could miss C2.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`[E]` estimates & limits documented in `bom.py` & `cad/README.md`) |
| G2 · Calculation | Passed (independent **`200 passed in 638.65s, 0 warnings`** & `report` exit `0`) |
| G3 · Disagreements | Passed (all 7 deviations + 3 build risks recorded openly) |
| G4 · Hygiene | Passed (`0` leaks, `0` unapproved URLs, `0` broken links; `bom.html` `1.17 MB ≤ 2.5 MB`) |
| G5 · Reference intact | Passed (`6/6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` `4/4`, runtime deps `["build123d>=0.15.0"]` only, `psu_cuts=0`, `6` PNGs reviewed, Edge `dpr=3` verified) |
| G7 · Physical test | Pending |

## Next steps

1. Verify GitHub Pages deployment serving `v0.12.0` on mobile (confirm `Hide`/`Controls`, `Helical angle` slider, `Center` button, double-tap recenter, and `GitHub` link).
2. Run Stage 0/1 physical bench tests from [Prototyping 01](../prototyping/01-v06-bench-tests-and-first-cuts.md) (kerf calibration, `20°` gear hoop backlash, real C2 camera ring clearance, mouth discharge angle without guide, and NEMA 17 drum `3 s` indexing at ~65% current).
