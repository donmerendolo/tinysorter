# Devlog 011 · CAD v0.11 all-birch shingle staves (A vs B), 6 mm stands, swap sub-plate and drill template

Date: 2026-12-25. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** CAD `v0.11` removes brittle clear acrylic staves (all eight staves in `3 mm` birch, saving `5 €`), eliminates all `8× stave_lug`s via a one-piece `22.5°` twist-lock bayonet `cartridge_flange` engaging exterior stave notches on `cartridge_gear_hoop`, adds downward-shingled overlapping baffles (`3.4 mm` step at crest / `13 mm` at wall, `25°` slope, `12` `baffle_riser`s closing the under-lap wedge, max `2 mm` crest slit `< 3.2 mm` plate), and models **both Option A (`short_stave_fixed`) and Option B (`short_stave_removable`)** side by side alongside `c1_c4` and `short_rolled_helical` (four presets total). It upgrades C2/C3 stands to **`6 mm` birch** (`feeder_stands_6mm.dxf`, still a single `398 × 296 mm` sheet for `+0.80 €`), adds a **removable `6 mm` `feeder_subplate_6mm.dxf`** (`226 × 184 mm`, four fixed `M5` bolts on a `180 × 130 mm` rectangle, verified compatible with adapting V2's `C1` at `200.5 mm` from `C2`), and adds a **2-half, 3-key interlocking `3 mm` `drill_template_3mm.dxf`** (`398 × 299 mm`, aligning all ten `feeder_plate` holes within `0.01 mm` on the `97 × 97 mm` chute cutout). Total: **`34` DXFs** (`33/34` fit `400 × 300 mm`), `bom.html` **`1.39 MB`** (`285 KB` gzipped), `viewer.html` **`6.21 MB`** (`1.65 MB` gzipped), `bom.json` **`184 KB`** (`28 KB` gzipped), `--no-dev` build `2m 17s`, and **`248 passed, 0 warnings`** (`821.99 s`). Nothing has been physically built yet (`G7` pending).

## Four-preset comparison (`2+1`, shared `658 mm` `feeder_plate`)

Every machine shares the same `10.53 m` of 2020 extrusion, `0.51 m²` of sawn boards, `drum_mass_loaded_kg = 11.78 kg` (`0.424 kg·m²` inertia, `1.71×` belt margin at `2 s` / `25.6 N`), and certified external `24 V 120 W` PSU (non-negotiable). "Feeder EUR" is what a machine costs above the rows all four share.

| | `c1_c4` | A · `short_stave_fixed` | B · `short_stave_removable` | `short_rolled_helical` |
|---|---|---|---|---|
| Barrel | — | `280 mm`, 8 birch staves | `280 mm` (`283` w/ cap), 8 birch staves | `280 mm`, rolled sheet + 3 combs |
| Closed end | — | Fixed `6 mm` slotted disc | Dual octagonal rings + removable `3 mm` cap | Fixed `6 mm` disc |
| Axial hoop lock | — | `22.5°` bayonet flange | `22.5°` bayonet flange | Lugs on combs |
| Loading height (mm) | `1,163` | **`764`** (seat) | **`764`** (seat) | **`764`** (seat) |
| Bounding box (mm) | `686 × 668 × 1,163` | `698 × 668 × 1,065` | `699 × 668 × 1,065` | `698 × 668 × 1,069` |
| Empty machine mass (kg) | `21.12` | `21.86` (cart. `0.59`) | `21.85` (cart. `0.58`) | `21.73` (cart. `0.47`) |
| Empty tipping push (N) | `51.8` (`290.6 mm`) | `59.4` (`295.1 mm`) | `59.4` (`295.2 mm`) | `59.0` (`296.0 mm`) |
| Hopper capacity | **`8.5 L`** | `2.2 L` (`2.8 L` to lip) | `2.2 L` (`2.8 L` to lip) | `2.2 L` (`2.8 L` to lip) |
| Feeder share of price `[E]` | `35.85 €` | **`34.91 €`** | `36.39 €` | `38.74 €` |
| New feeder prints | `0 g` | `37 g` | `37 g` | `37 g` |
| V2 prints `[E]` | `3,300 g` | `1,550 g` | `1,550 g` | `1,550 g` |
| Feeder laser beds (`400 × 300`) | `0` | `5× 6 mm`, `5× 3 mm` | `5× 6 mm`, `6× 3 mm` | `5× 6 mm`, `3× 3 mm`, `2× 1 mm` PP |
| Travel round C2 / C3 / C4 | `255° / 255° / 279°` | **`260° / 250° / 270°`** | **`260° / 250° / 270°`** | `259° / 250° / 270°` |
| Gear drive (`84T/20T`, `m = 2.5`) | — | `2.3 N`, `8.0×` hold, `0.24 N·m` | `2.3 N`, `8.0×` hold, `0.24 N·m` | `2.2 N`, `7.0×` hold, `0.23 N·m` |
| NEMA 17 torque margin | — | `3.19×` (`0.063 N·m`) | `3.19×` (`0.063 N·m`) | `3.28×` (`0.061 N·m`) |
| Fasteners (T-nut sep.) | `332` | `430` | `438` | `408` |
| **Total, per piece `[E]`** | `475.41 €` | **`474.47 €`** | `475.95 €` | `478.30 €` |
| **Total, EU packs/kits `[E]`** | `417.05 €` | **`416.11 €`** | `417.59 €` | `419.94 €` |
| **After optional cuts `[E]`** | `381.05 €` | **`380.11 €`** | `381.59 €` | `383.94 €` |

- **3+1 delta:** **`+32.36 €`** (`+32 € [E]`), unchanged.
- **Laser-cut pack upgrade:** `feeder_stands_6mm.dxf` (`398 × 296 mm`, `10` parts, `2.00 €` vs `1.20 €` for `3 mm`), `feeder_subplate_6mm.dxf` (`226 × 184 mm`, `1` part, `2.00 €`), `drill_template_3mm.dxf` (`398 × 299 mm`, `5` parts, `1.20 €`, tool cut once).

## Drill template & V2 `C1` sub-plate compatibility

- **`drill_template_3mm.dxf`:** two dovetail-joined halves + three halved keys registering positively inside the `97 × 97 mm` chute opening. All ten `feeder_plate` holes (`4× Ø5.2` sub-plate on `180 × 130 mm` rectangle, `3× Ø3.4` C2 stand, `3× Ø3.4` C3 stand) match the CAD model within `0.01 mm`. Key clearance can rotate the whole template by up to `0.14°` (`~0.8 mm` at the farthest hole), moving all ten holes together as a rigid pattern.
- **Sub-plate & V2 `C1` check:** `feeder_subplate_6mm` clears the C2 stand by `8 mm` and the chute opening by `19 mm`. A V2 `C1` mounted over the same zone (`200.5 mm` from rotated `C2`, centered at `(116.1, −178.9) mm`, bearing `320.8°`) fits cleanly:

| From V2 `C1` | To | Clearance |
|---|---|---:|
| Body (`r = 120 mm`) | C2 with camera | **`2.5 mm`** (same as stock V2) |
| Body | Top 2020 beams (in plan) | `11.1 mm` |
| Body and legs | C3 and C4 | `≥ 40.0 mm` |
| Legs (`r = 100 mm` circle) | Chute opening | `38.7 mm` |
| Legs | C2 and its stand | Circle free over `285°`; V2's 3 legs fit with `≥ 40.0 mm` |

C1 needs its own `6 mm` sub-plate sharing those same four `M5` holes (not yet drawn).

## Verification checks (G6)

No physical hardware tests yet (`G7` pending). Digital verification on `v0.11`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **`248 passed, 0 warnings`** (`821.99 s`) | 0 failures, 0 warnings | Yes |
| `uv run tinysorter-cad report` (independent G6 re-run) | Exit `0` (`1m 41s`), all 4 presets verified | Exit `0` | Yes |
| `build --frozen --no-dev` (executor) | Exit `0` (`2m 17s`), `34` DXFs, `4` GLBs | `< 10 min`, 0 dev imports | Yes |
| `render` solo (executor) | Exit `0` (`2m 59s`), `8` PNGs | No crash | Yes |
| All `8` PNG sheets inspected visually (G6) | `compare_helical.png`, `detail_feeder_plate.png`, 4 overviews, 2 details clean | No floating/inverted parts | Yes |
| `bom.html` / `viewer.html` / `bom.json` sizes | `1.39 MB` (`285 KB` gz) / `6.21 MB` (`1.65 MB` gz) / `184 KB` (`28 KB` gz) | `bom.html ≤ 2.5 MB` | Yes |
| `mp_context="spawn"` & runtime deps | `4/4` pools; `["build123d>=0.15.0"]` only | Clean CI parity | Yes |
| Non-negotiable PSU guard | `psu_cuts=0`, `adult_cuts=1` across all 4 presets | `0` PSU reuse/cut options | Yes |
| Leak & external URL scan | `0` new leaks, `0` URLs in `cad/`, `0` broken links | `0` hits | Yes |
| Headless Edge checks (executor) | Desktop & mobile `bom.html` + zoom modal + `viewer.html?focus=` OK | 0 JS/WebGL errors | Yes |

## Deviations & open notes

1. **Shingle baffle step:** `3.4 mm` at the inner crest, increasing to `13 mm` at the outer wall — with flat boards, a `3.4 mm` wall step would create an upward `~3 mm` catch lip at the crest.
2. **Under-lap wedge & crest slit:** `12` small loose `baffle_riser` pieces per barrel close the wedge beneath each lap. A slit of up to `2 mm` remains at the crest (still below the `3.2 mm` thickness of the thinnest LEGO plate).
3. **Baffle angle:** raised from `16°` to `25°` to accommodate the shingle geometry over the `280 mm` length.
4. **Option B extra ring:** `short_stave_removable` adds `cartridge_rear_lock` so the back-cap screws do not leave only `1.4 mm` of wood at the stave ends.
5. **Option B total length:** the removable `3 mm` cap sits behind the `280 mm` barrel, bringing total cartridge length to `283 mm`.
6. **Drill template keys:** initial 2-crossed-key design still allowed rotation; caught by test and replaced with **3 halved keys** locking translation and rotation.
7. **Viewer focus links:** `?focus=` now also accepts raw part names (e.g. `cartridge_back_cap`); loose tools such as `drill_template_3mm` highlight the host part they are used on (`feeder_plate`).
8. **Not drawn:** V2 C1's custom `6 mm` sub-plate on the four shared `M5` holes.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (shared assumptions & `[E]` estimates documented in `bom.py` & `cad/README.md`) |
| G2 · Calculation | Passed (independent `248` `pytest` checks, `0` warnings & `report` verified) |
| G3 · Disagreements | Passed (shingle crest/wall step, `2 mm` crest slit, `25°` slope, `0.14°` template play & `283 mm` Option B length reported) |
| G4 · Hygiene | Passed (`0` new leaks, `0` URLs, `0` broken links, stale `v0.10` `cad/out/` files removed) |
| G5 · Reference intact | Passed (`6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` `4/4`, runtime deps unchanged, PSU rule intact, all `8` PNGs inspected) |
| G7 · Physical test | Pending |

## Next steps

1. Owner reviews **Option A (`short_stave_fixed`)** vs **Option B (`short_stave_removable`)** in [GitHub Pages](https://donmerendolo.github.io/tinysorter/viewer.html) / [interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html) and selects the winner.
2. **CAD `v0.12`:** retire the unchosen stave option, add **flat M3/M5 washers** (wide DIN 9021 / DIN 125 on NEMA 23 slots and wood/PETG cap-screw joints), and add **`Used` vs `Order` spare-pack quantities** (rounded commercial packs for T-nuts, brackets, nuts, washers, bushings, and bearings) in `bom.html` and CSV export.
3. Run Stage 0/1 physical checks from [Prototyping 01](../prototyping/01-v06-bench-tests-and-first-cuts.md) (first hoop backlash, real C2 camera ring clearance, kerf calibration, and flap clamp cycle test).
