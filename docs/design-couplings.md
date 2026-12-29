# Design Couplings · tinysorter (`v0.20` Phase 1)

This document separates **Given rules** (deliberate project inputs set upfront in [ADR 0003](adr/0003-desktop-compact-architecture.md)) from **Discovered design couplings** (inherent physical or geometric relationships uncovered by modeling and measuring the problem under those rules).

Unlike a fixed checklist, design couplings **evolve whenever a better framing breaks an assumption**—and they do **not** map 1:1 to unit tests. Inherent couplings are notoriously hard to spot *in the moment* while zoomed into local detail because recognizing them requires stepping back to a wider system view—a general property of complex problem-solving, not only mechanical engineering. Automated checks live across two complementary suites:
- `cad/tests/test_invariants.py` — project-agnostic engineering invariants (no overlaps, keep-out respect, clearance sweeps, unobstructed passages, negative guardrails, export/viewer checks).
- `cad/tests/test_project.py` — project-specific checks verifying the current architecture's given rules and testable consequences of the couplings below.

**Evidence tags:** `[F]` file/URL cited · `[C]` calculated · `[E]` estimate · `[M]` physically measured (overrides others; none yet).

## 1. Given rules (inputs we set upfront)

These come from product, safety, and workshop choices—not from geometry discovery:

- **Passive-drum kinematics:** zero cables, sensors, or actuators rotate; continuous `360°` drum rotation with no hard stop ([ADR 0003](adr/0003-desktop-compact-architecture.md)).
- **Untouched V2 singulation:** Sorter V2 `C3` and `C4` STLs remain unmodified (envelopes only in CAD; `C3 → C4`, `200.5 mm` center distance, configurable `80`/`100 mm` `c3_drop`).
- **Power supply safety:** certified external `24 V 120 W` PSU stays completely unmodified (`psu_cuts == 0`, never on any cost-cut list).
- **Desktop & fabrication envelopes:** compact desktop footprint (`<= 512 × 395 mm`), `feeder_plate` splittable onto `<= 400 × 300 mm` laser beds, printed envelopes `<= 220 × 220 mm`, straight-cut whole-mm `2020` extrusion (zero drilling/tapping).
- **Compute & control budget:** `<= 4` stepper motors (`1 × BTT SKR Pico`), `<= 2` fixed servos (`1` native pin on `2lvl`, `PCA9685` on `3lvl`), `2` USB cameras, existing laptop beside the machine.

## 2. Discovered design couplings & how they evolved

| # | Coupling | Initial framing | Discovery | Reframed / current form (`v0.20`) | Off-model / systemic note |
|---:|---|---|---|---|---|
| **1** | **Chute width ↔ bin angle & drum radius** | Single constant chute width bounded by the narrowest lower bin angle (`22.5°` → `50 mm`). | A stepped cross-section separates levels vertically (`flap_1` seals L1 before narrowing). | **Width at level `k` depends only on `bin_angle(k)` and `drum_radius`**, opening Level 1 to `120 mm` while Level 3 remains `50 mm` `[C]`. | Enables `1×15` beams flat at Level 1 without widening the bottom `16`-bin level. |
| **2** | **Chute angle ↔ `mini_helical` 3D tilted projection & laser bed** | Corner reach looked symmetric in 1D (`~217 mm`). | 3D tilted barrel width (`> 145 mm`) at `30°` spans `~250 mm` in plan: `45°` forces 4 plate quadrants (`> 400 mm` bed); `-20°` overhangs `40.5–51.8 mm` `[C]`. | **`chute_angle = +8°`** frees the `-Y` deck so a `Ø148 × 200 mm @ 30°` barrel fits inside `500 × 395 mm` (2-half plate) with `+7.8 mm` Y margin `[C]`. | Keeps `C3` (`294°`) and `C4` (`213°`) clockwise travel comfortably above `170°`/`200°`. |
| **3** | **Vertical pitch ↔ `ramp_deg`, bin rims & ball passage** | Arbitrary shelf spacing. | Once `ramp_deg = 38°`, front rims, and `Ø64 / Ø40 mm` test balls are chosen, every inter-level pitch and `under_plate` follows mathematically `[C]`. | `level_z(k)` and `under_plate` derive bottom-up with `ceil()` whole-mm heights (`480 mm` / `364 mm` plate top). | Raising pitch directly raises `C3` loading height and post cut lengths (`464` / `348 mm`). |
| **4** | **Sealed near-hinged `flap_1` ↔ shaft depth & `under_plate`** | Rear-hinged `flap_1` hung flat on the back wall. | Leaving the Level 1 window open lets falling parts bounce into Bin 1; hinging at the near wall occupies `8.2 mm` of shaft depth `[C]`. | **`chute_depth = 74 mm`** preserves `65.8 mm` clear shaft behind closed `flap_1`'s barrel for `Ø64 mm` balls, while `feeder_plate` overhangs `flap_1`'s top tip (`2.26 mm` gap) `[C]`. | Unifies `flap_1` and `flap_2` kinematics (`LINKAGE[1] == LINKAGE[2]`). |
| **5** | **`C4` finned rotor ↔ straight-down drop & `1×15` beam exit** | Assumed `Ø64 mm` chute implied `Ø64 mm` throughput from `C4`. | Slicing the real `44°` stator notch (`exit_arc`) showed `C4`'s rotor caps straight-down drop at **`Ø51.6 mm`** (`Ø47.9` before widening) `[C]`. Phase-1 `detail_chute` probe visuals also show `C4`'s stator rim overhanging the top-right corner of the `67 × 116 mm` hole relative to a centered `1×15` probe. | All `100%` of the `44°` exit arc lands inside the shaft; `1×15` beams exit **nose-first** along the notch rather than dropping straight down centered in place `[C]`. | Validates why **B1** must test real beam drops physically before locking Phase 3. |
| **6** | **ABS-on-cardboard friction ↔ bin floor slope** | Slight `5°–10°` tilt might slide pieces to the back. | Static friction `μ ≈ 0.35–0.45` sets `arctan(μ) ≈ 19°–24°` `[E]`; below `~22°` parts do not slide, and `>= 22°` costs `~60 mm` height/level. | **Flat shelves** with smooth bin floors and no wasted vertical stack. | Eliminates wedge-shaped printed risers and simplifies bin ergonomics. |
| **7** | **3D vertex diagonal (`ext`) & V2 clearances ↔ routing & frame ceiling** | Routing by longest bbox axis `L` assumes favorable orientation. | Worst-case 3D diagonal `ext` (`≤ 40`, `41–64`, `> 64 mm`) shifts `3×5` L-beams to L2 and `5×7` frames to L1 (`100%` orientation-proof) `[C]`. V2 `C3` guide (`r = 67.8 mm`) & `C4` `68°` fin gap pass `5×7`, leave `5×11` borderline, and reject `7×11` / `11×15` `[C]`. | Use `ext` thresholds in sorter software; test `5×11` in **B1**, pull `7×11` / `11×15` by hand. | Purely software/operational—requires zero CAD changes. |
| **8** | **`Ø380 mm` loaded inertia ↔ direct drive vs `5:1` gearbox** | `1:1` NEMA 17 appeared simplest. | `1:1` creates `> 11,000:1` inertia mismatch (low resonance, `6 mm` full-step rim jump) `[C]`. | Coaxial **`5:1` planetary `PG5`** (`5.18:1` actual ratio `[F]`) cuts reflected inertia `25×` (`394–494:1`), delivers `6.3–7.3×` running margin, and `1.19 mm` full-step resolution `[C]`. | Firmware must use `5.18:1`, not nominal `5.0:1`. |

## Reframing log

| Date | Coupling | How understanding changed |
|---|---|---|
| 2026-12-27 | `#1` | Moved from constant narrow chute (`50 mm`) to stepped per-level chute decoupling bin angles across levels. |
| 2026-12-28 | `#2`, `#4`, `#5` | Reframed corner reach in 3D (`-20° → +8°`), replaced open rear-hinged `flap_1` with sealed near-hinged `flap_1` + `74 mm` depth, and exposed `C4`'s true `Ø51.6 mm` vertical bottleneck. |
| 2026-12-29 | Structure | Separated **Given rules** (ADR) from **Discovered design couplings** (this doc), dropping the artificial 1:1 coupling-to-test mapping; renamed `test_hard_constraints.py` → `test_project.py`. |
