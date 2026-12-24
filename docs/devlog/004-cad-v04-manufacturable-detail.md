# Devlog 004 · CAD v0.4 manufacturable detail

Date: 2026-12-24. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** Every redline from the owner's `v0.3` review is implemented in [`cad/`](../../cad/README.md) (`0.4.0`): laser-cut 3 mm birch plywood chute and modular mouths (`40°` lip, downward shingle, `Ø3 mm` rod in `Ø7 mm` seats, external `16 mm` RC pushrod linkage), worst-case front-loaded bin tipping checks (all `≥ 14.8 mm` margin at `22°`), solid `Ø8 × 2.5 mm` shaft-end magnet cap with a self-registering two-part AS5600 holder, `5.0 mm` printed housing/bracket walls, `±9 mm` NEMA 23 belt-tensioning slots, 12 rib-tab-keyed bottom locating ring segments, a reusable laser-cut hub assembly gauge, and strictly single-material leaf nodes. Automated tests rose from `91` to **`120`** and laser DXFs from `2` to **`8`**. Nothing has been physically built yet (`G7` pending).

## What we did

1. **Clean single-material submodel hierarchy.** Restructured `frame`, `shaft_and_drive`, `drum`, `chute`, and `feeder` so every manufactured or bought part is its own named single-material leaf in CAD, GLB, STEP AP242, and `viewer.html`, guarded by `test_no_mixed_material_leaf_nodes` (allowing only indivisible purchased/bonded units such as `nema23`, `as5600_module`, `servo_*`, `roller_nema17`, `friction_roller`, and `C*_nema17`).
2. **Laser-cut 3 mm chute and modular closed mouths.** Rebuilt the `90 × 90 mm` chute as 4 tab-and-slot flat panels positively bolted to both the top `feeder_plate` (printed hanging angles) and the rear `chute_post` (still removable without loosening the frame after taking bins off and dropping 32 mm). Replaced the printed mouths with 5-panel flat tab-and-slot laser-cut **3 mm birch plywood** sub-assemblies (`0` printed mouth parts; remove flap-open, bottom-up, via four nuts).
3. **Steeper downward-shingled lip, anti-jam flap edges and RC pushrod.** Raised `lip_slope` from `30°` to **`40.0°`** (open flap slides at **`41.6°`** and laps `3 mm` over the top edge of the lip, stepping downward). Tightened flap side gaps to **`0.5 mm`** with a **`1.7 mm` deep anti-wedge rebate** behind the narrow lands (PTFE / UHMW-PE `0.13–0.25 mm` slide tape specified—never rubber). Replaced the `Ø2.4 mm` pin and coaxial servo with a **`Ø3 mm` through steel rod** in **flanged bushings seated in `Ø7 mm` bores** (also accepting `683ZZ` bearings) driven by an **external `16 mm` RC pushrod linkage** (animated in `viewer.html`).
4. **Worst-case front-loaded bin tipping tests.** Added `front_25` (quarter load packed against the slanted front wall), `front_50` (half load packed forward), and `front_100` (brim-full with a flat top) alongside the normal full and empty cases, and rendered all CoG markers on `detail_bin_and_hub.png`. Kept the **`22°`** slant: every scenario clears **`14.8 mm`** margin on a flat table.
5. **Shaft head, self-registering AS5600 holder and thicker walls.** Replaced the fragile core-hole spigot with a solid **`magnet_cap`** embracing the 2020 shaft end and holding a **`Ø8 × 2.5 mm` diametric magnet**. Kept `bearing_housing` and `as5600_holder` as two separate parts, now mated by a **`2 mm` round register** locking both center and the **`1.5 mm` magnet gap** without measuring (remove four M3 screws and lift through the side window). Thickened minimum walls on `bearing_housing` and `motor_bracket` to **`5.0 mm`**.
6. **NEMA 23 belt-tensioning slots.** Added **`±9 mm` elongated M5 slots** along the diagonal belt axis plus a **`2 mm`-deep `Ø38.1 + 0.6 mm` pilot recess** (a full through-slot would cut away the plate under the two bolts lying on the belt axis). Verified clearance at both travel extremes.
7. **Self-registering bottom deck locators & reusable assembly gauge.** Replaced the 24 un-keyed glued `bin_cleat` strips with **12 interlocking `3 mm` ring segments** (6 inner + 6 outer, exported as 3+3 twice in `bottom_deck_locators_3mm.dxf`) keyed by tabs rising from the 12 `deck_ribs` through slots in `bottom_deck_6mm.dxf`—impossible to assemble crooked while keeping bottom bin floors 100% hole-free. Added **`hub_assembly_gauge_3mm.dxf`** (reusable level comb + first-level spacer, `0 g` added to the drum).
8. **Automated house-rule enforcement.** Added `test_fasteners_have_no_helical_threads` checking over 100 modeled nominal fasteners (smooth cylinders, cones, and hex prisms only).

## `v0.3 → v0.4` comparison (`tinysorter-cad report`)

| Metric | `v0.3` | `v0.4` |
|---|---:|---:|
| `level_pitch` | 165 mm | **184 mm** (+19 mm) |
| `feeder_plate` height | 783 mm | **832 mm** (+49 mm) |
| Loading height (`c1_c4` / `helical`) | 1,288 / 792 mm | **1,337 / 841 mm** (+49 mm) |
| Overall plan (`c1_c4` / `helical`) | `686 × 668` / `693 × 692 mm` | unchanged |
| Mouth lip slope / open flap slope | `30.0°` / `42.1°` | **`40.0°` / `41.6°`** (`3 mm` downward shingle) |
| Upper mouth throat (`Ø48 mm` sphere passes) | `50.4 mm` | `50.2 mm` |
| Upper `45°` bin slant / volume (normal heap) | `22°` / `0.52 L` | unchanged (`0.475 L` brim-full flat top) |
| Flat-table tipping margin, normal full / empty | `18.8` / `19.5 mm` | unchanged (`17.5°` / `18.9°` tip angle) |
| Front-loaded tipping margin: `25%` / `50%` / `100%` flat | not checked | **`14.8` / `15.8` / `17.4 mm`** (`15.9°` / `17.4°` / `17.0°`) |
| Chute & closed mouths | plain walls + FDM hoods | **100% laser-cut 3 mm birch plywood** |
| Flap pivot & servo drive | `Ø2.4 mm` pin, coaxial servo | **`Ø3 mm` steel rod, `Ø7 mm` seats, `16 mm` RC pushrod** |
| AS5600 magnet & holder | `Ø6` core spigot, block | **`Ø8 × 2.5` cap, `2 mm` round register on housing** |
| Min wall: `bearing_housing` / `motor_bracket` / `top_collar` | `~2` / `~2` / `3.79 mm` | **`5.0` / `5.0` / `3.79 mm`** |
| Belt-tensioning slot stroke | fixed holes | **`±9.0 mm`** (`2 mm` pilot recess) |
| Bottom bin location | 24 loose glued cleats | **12 rib-tab-keyed ring segments** (hole-free floors) |
| Empty mass (`c1_c4` / `helical`) | `21.95` / `25.13 kg` | **`22.44` / `25.62 kg`** (loaded drum `13.70 kg`, `0.449 kg·m²`) |
| NEMA 23 margin (`2 s` / `3 s`) & 10 mm GT2 (`2 s`) | `3.5×` / `6.8×` · `1.63×` | `3.5×` / `6.8×` · **`26.9 / 43.7 N` (`1.63×`)** |
| Laser DXFs | 2 | **8** |
| Automated `pytest` checks | 91 | **120** |

**DXF inventory (`cad/out/`):** `bin_45deg_3mm.dxf` (`261.7 × 270.0 mm`, cut ×24), `bin_30deg_bottom_3mm.dxf` (`354.7 × 273.2 mm`, ×12), `chute_3mm.dxf` (`421.1 × 645.2 mm`, ×1), `hood_3mm.dxf` (`374.3 × 200.2 mm`, ×2), `hood_top_3mm.dxf` (`367.6 × 173.4 mm`, ×1), `bottom_deck_locators_3mm.dxf` (`288.7 × 291.2 mm`, ×2), `bottom_deck_6mm.dxf` (`595.0 × 870.2 mm`, ×1), and `hub_assembly_gauge_3mm.dxf` (`105.8 × 217.2 mm`, ×1).

## What we measured

No physical hardware tests yet (`G7` pending). Digital verification on `v0.4`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **120 passed**, 129 deprecation warnings (`186.81 s`) | 0 failures | Yes |
| Interference across drum angles, open/closed flaps, linkage & ±9 mm motor stroke | `0` overlaps | `0` | Yes |
| `Ø48 mm` solid sphere, upper levels (rolling & ballistic) + blocked control | Clears (`50.2 mm` throat); control fails | Zero overlap | Yes |
| `test_no_mixed_material_leaf_nodes` & `test_fasteners_have_no_helical_threads` | Passed (`>100` smooth fasteners) | 0 mixed / 0 helical | Yes |
| All 4 rendered PNG sheets inspected visually | Verified after final geometry change | No missing/floating/inverted parts | Yes |

## What we decided

| Decision | Who | ADR |
|---|---|---|
| Keep `22°` upper bin slant (even worst-case `25%` front load holds `14.8 mm`; `20°` would add ~13 mm pitch/level) | Executor, audited by orchestrator | [0002](../adr/0002-inverted-drum-architecture.md) |
| Accept `level_pitch = 184 mm` (`+19 mm`) and `1,337 / 841 mm` heights for the `40°` 3 mm wood mouth + `Ø48` clearance | Executor, audited by orchestrator | 0002 |
| Make closed mouths 100% flat laser-cut `3 mm` birch plywood (0 printed mouth parts) | Owner + executor | 0002 |
| Use a `2 mm` pilot recess instead of a through-slot on `motor_bracket` so the two on-axis bolts keep full backing | Executor | 0002 |

## What we corrected

| Issue | What verification showed | Caught by |
|---|---|---|
| `180 mm` pitch choked the mouth throat | Left only `48.9 mm`; raised to **`184 mm`** (`50.2 mm` throat) | Sphere passability test |
| Mouth removal clash | Cannot slide off with flap closed or lower mouth fitted; working sequence is **flap open, bottom level first** | Removal test |
| Motor pilot through-slot | Would merge into the two on-axis M5 slots; switched to a **`2 mm` deep recess** | Bracket geometry check |
| Sensor holder thin web | Only `1 mm` beside board screws; moved screw bosses | Wall-thickness check |
| Locating ring neck clearance | Sat `0.05 mm` from bottom bin fronts; shortened necks | Clearance test |
| `1.6 m` reference human visible by default | Re-hidden by default and guarded by a tree test | Visual viewer check |
| Misplaced render callouts & stale README figures | Fixed callouts, changed removed-mouth view to level 3, aligned 4 README numbers with `report()` | Visual PNG & doc audit |
| Benign regex hit in leak scan | `"tool:\nslide"` matched `[A-Za-z]:\\` (`l:\n` false positive after `\n` check) — confirmed zero local paths | G4 leak scan |

## What required a human

- All seven `v0.4` engineering redlines came directly from the owner's review of `v0.3` renders (favorable-only CoG, `30°` lip stall risk, 24 loose glued cleats, mixed-material tree nodes, shaft-end magnet plug, thin-panel gap, motor belt slots).

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (scaled GT2 rating and assumed front-load repose angle flagged explicitly) |
| G2 · Calculation | Passed (`tinysorter-cad report`, 120 `pytest` checks independently re-run) |
| G3 · Disagreements | Passed (documented `22°` vs `20°` slant trade-off, `2 mm` pilot recess vs through-slot, `0.475 L` brim-full vs `0.52 L` heap) |
| G4 · Hygiene | Passed (zero local paths, names, emails, private filenames, unexpected URLs, or broken relative links) |
| G5 · Reference intact | Passed (6 `reference/` repos clean; `private/` 13 files & `step/` 10 files untouched; `cad/out/` gitignored) |
| G6 · Audit | Passed (orchestrator ran `pytest`, `report`, hygiene scan, `git diff --stat`, and inspected all 4 PNG sheets) |
| G7 · Physical test | Pending |

## What remains open

- **`Ø48 mm` throat margin:** only `~2 mm` to spare—validate with real bulky parts first.
- **Plywood humidity & flap attachment:** `0.5 mm` side gap moves with humidity (slide tape reduces it further), and only two spring pins plus glue hold the flap to its `Ø3 mm` rod—cycle-test for slip and play.
- **Magnet cap thin wall:** `3.0 mm` (no explicit minimum was specified in the brief).
- **Motor stall vs belt:** `94.2 N` stall pull exceeds the `43.7 N` scaled GT2 rating—limit TMC2209 current and acceleration.
- **Laser bed sizes:** `chute_3mm.dxf` (`421 × 645 mm`) and `bottom_deck_6mm.dxf` (`595 × 870 mm`) exceed `400 × 300 mm` hobby beds (order, route, or cut on a larger bed). The other 6 DXFs fit `400 × 300 mm`.
- **Kerf calibration & chute service:** cut one bin first to tune `kerf` and `joint_fit`; removing the chute requires bins off, unbolting plate/post fasteners, dropping `32 mm`, and sliding sideways.

## Next steps

1. Inspect `cad/out/viewer.html` (single-material specification tree, animated RC linkage, self-registering AS5600, keyed deck rings).
2. Begin physical bench tests (**`D1–D3`**, hardened **`P5`** camera test) and cut one test bin to calibrate laser kerf.
3. Resolve remaining non-CAD open questions in [ADR 0002](../adr/0002-inverted-drum-architecture.md#open-questions) (control board, license, shop setup).
