# 05 · Desktop compact feasibility, V2 STL slicing and `v0.18` review findings

Date: 2026-12-29. Phase: CAD / research. Consolidates the quantitative engineering audits, STL measurements, top-deck packaging sweeps, structural calculations, worst-case 3D-diagonal routing, Technic frame fit matrix, and rejected concepts from the `2026-12-27`–`2026-12-29` desktop redesign (`v0.18` → `v0.19`). Complements [ADR 0003](../adr/0003-desktop-compact-architecture.md) and [document 04](04-part-distributions-and-bin-sizing.md).

**Evidence tags**

- `[F]`: read directly in a file, published STL, catalog, or URL.
- `[C]`: calculated directly from repository geometry or public/aggregate data.
- `[E]`: engineering estimate (assumptions stated).
- `[M]`: physically measured (none yet in this document; bench tests **B1–B5** remain pending).

**Privacy rule.** All statistics derived from the private team LEGO sample remain strictly aggregate (`13` designs, `7,200` pieces, every published cell `>= 3` designs AND `>= 5` pieces); no filenames, design names, or per-design inventories appear here.

## 1. Summary of findings

| Topic | Finding | Action |
|---|---|---|
| Unmodified V2 `C3`/`C4` STLs | `1×15` beams (`119.2 × 7.8 × 7.4 mm`) clear faceted rotor grooves (`26.6–35.0 mm` vs `24.3 mm`) and `C4` fin spacing (`61.1° < 72°`) `[C]` | Keep V2 STLs untouched; validate `80 mm` drop in bench test **B1** |
| `v0.18` `C4`-to-chute drop bug | `opening()` exposed `29 mm` over Bin 1 / `sill_1`; `27%` of `C4` rotor rim hung over `sill_1`; CW exit velocity kicked parts toward `sill_1` `[C]` | Close `opening()` at `x_local = 199 mm`, unify straight-back `70 mm` chute, re-clock `C4` to `exit_local = -25°` (`100%` clean drop) |
| `1×15` beam capacity & bin bottlenecks | Private corpus holds `110` `1×15` beams across `13/13` designs (median `9`, max `19`) `[C]`; single-bin mikado cap `~12–18` (`3lvl`) / `~15–22` (`2lvl`) `[E]` | Assign 1 bin per single-design batch or 2 bins for multi-design runs |
| Chute angle vs `mini_helical` | `45°` breaks `400 × 300 mm` laser bed; `-20°` blocks a `200 mm @ 30°` barrel (`40–52 mm` overhang) `[C]` | Use **`chute_angle = +8°`** (`500 × 395 mm`, 2-half plate, `+15 mm` helical clearance) |
| Drum shelves & `shelf_hub` prying | Hanging `3 mm` birch + `2 × M3/half` gives `12.4 mm` lever arm (`6.1 MPa` crush) and `3–6 mm` weak-grain tip sag (`> 4 mm` clearance) `[C]` | Upgrade to **`6 mm` birch** + underneath `r = 58 mm` hub + `6 × M5` + top clamp ring (`~9×` safer) |
| Redundant `+X` base cross-bar | Carries `0 N` drum weight and `0` rubber feet; single-screw brackets resist torsion by friction only `[C]` | Delete `+X` lower Y cross-bar, 2 brackets, and 4 M5 screws |
| Tilted/angled bins & tangential chute | ABS-on-cardboard friction (`arctan(μ) ≈ 22°`) prevents sliding below `22°`; tangential top chute breaks lower-level alignment `[E]/[C]` | Reject both; keep flat shelves with smooth floors + press-fit `bin_clip` stops |
| Default preset | `desktop_3lvl` adds `+110–116 mm` height and `~+33 €` (`+8%`) BOM for `+50%` bins (`36` vs `24`) and clean length grading `[C]/[E]` | Promote `desktop_3lvl` to default preset; retain `desktop_2lvl` |
| `v0.19` Brief 2 shaft & sealed `flap_1` | Near-hinged `flap_1` closes Level 1 window shut (`2.26 mm` under `feeder_plate` overhang); `120 × 74 mm` entry (`116 mm` Y opening) passes a `1×15` beam flat at `0°` (`+9.4 / +4.6 mm`) and widens C4 vertical drop `Ø47.9 → Ø51.6 mm` `[C]` | Adopt unified near-hinged flaps & 2-piece bolted shell on both `desktop_3lvl` and `desktop_2lvl` |
| 3D-diagonal (`ext`) routing & frames | Routing by true 3D vertex diagonal makes `100.0%` of L3 (`5,675` pcs) and L2 (`601` pcs) orientation-proof; `5×7` frame passes, `5×11` is borderline in V2 `C3`/`C4`, `7×11` and `11×15` fail V2 `[C]` | Adopt `ext` thresholds in sorter software; verify `5×11` in **B1**, pull `7×11`/`11×15` by hand |

## 2. Unmodified V2 `C3`/`C4` STL slicing and the `C4`-to-chute drop bug

### Real STL measurements `[F]/[C]`

Slicing the published Sorter V2 STLs (`stator-323b2d1f94a5.stl` and `rotor-finned-b8986ea64a9d.stl`) gives:

| Dimension | Measured value | Notes |
|---|---|---|
| Stator outer envelope | `Ø240.0 × 69.0 mm` (`Z = [-19.0, +50.0]`) | Inner wall `r = 117.0 mm` |
| Stator exit wall gap | `44°` (`270°..313°` in STL frame) | Chord: **`87.7 mm`** at `r = 117 mm`, **`74.9 mm`** at `r = 100 mm` |
| Stator floor cutout | Complete floor opening across `~280°..310°` | Transitions sharply at `275°` (`r = 108 mm`) and `315°` (`r = 113.5 mm`) |
| Finned rotor (`C4`) | `Ø205.0 × 51.5 mm` (`r_max = 102.5 mm`) | Five fins `72°` apart (`127 mm` chord at `r = 108 mm`) |

For straight `1×15` Technic beams (`119.2 × 7.8 × 7.4 mm`):

- Resting tangentially against the `r = 117.0 mm` stator wall requires `24.3 mm` of radial groove (`r_mid_inner = 92.7 mm`). The faceted rotor cone leaves `26.6–35.0 mm` clear at `z = 6–9 mm` (`21.4–24.0 mm` right at `z = 3 mm`) `[C]`.
- One `1×15` beam spans `61.1°`, fitting between adjacent `C4` fins (`72°`) `[C]`.
- Unmodified V2 STLs therefore accept `1×15` beams radially and angularly; the remaining physical risks are the `80 mm` inter-channel drop (`119 > 80 mm`) and the `C3` output guide, both targeted by bench test **B1** (where the laser-cut `C3` stand can be raised to `100 mm` without touching any V2 STL).

### Root cause of the `v0.18` drop-hole misrouting bug `[C]`

In `v0.18`, `ball_path` in `cad/src/tinysorter_cad/analysis.py` dropped test spheres strictly down the center of the chute shaft (`x = 221.5 / 231.5 mm`) instead of from `C4`'s real `44°` exit arc. Vertical raytracing and arc projection exposed three compounding defects:

1. **Unshielded opening over Level 1:** `opening()` began at `x = 170.0 mm`, whereas the vertical chute shaft (`chute_near + chute_wall`) only began at `x = 199.0 mm`. Between `x = 170.0` and `175.2 mm` parts dropped straight into Bin 1; between `x = 175.2` and `199.0 mm` (`23.8 mm`) they hit fixed `sill_1`, which **always routes to Level 1 even when `flap_1` is closed** for Levels 2 or 3.
2. **Diagonal `C4` overhang onto `sill_1`:** with `C4` at `exit_angle = 318.6°`, its `44°` exit arc swept `X = [182.1, 246.5] mm` (`r = 102.5..117.0 mm`). **`27%`** of the rotor rim hung directly above `sill_1` (`x < 199.0 mm`). In `desktop_2lvl`, the `45 mm` shaft depth (`X = [199, 244] mm`) left only **`22–58%`** clean drop without edge clipping for `20–30 mm` parts (`49–67%` in `desktop_3lvl`).
3. **Adverse tangential velocity:** rotating clockwise at `318.6°`, `C4` imparted `vx = -0.66` (`-X`), actively throwing parts **toward `sill_1`** across the `68.4 mm` fall.

### Resolution for `v0.19` `[C]`

- **Unified straight-back rectangular `70 mm` chute** (`chute_far = 269.0 mm`, clear shaft `X_local = [199.0, 264.0] mm` = `65 mm` deep on both `desktop_2lvl` and `desktop_3lvl`). Removing the `20 mm` rear-wall jog narrows only in `Y` (`70×110 → 70×50 mm` on `2lvl`; `70×110 → 70×70 → 70×50 mm` on `3lvl`), adding `+40%` lower shaft area, keeping `+24.1 mm` vertical clearance under closed `flap_1` on `2lvl` (`+49.8 mm` under `hinge(2)` on `3lvl`), and letting both split shells lie flat on the print bed at any split height.
- **Close `opening()` at `x_local = 199.0 mm`:** eliminates all direct drop onto Bin 1 or `sill_1` when `flap_1` is closed. Passing a `64 mm` ball under the solid `feeder_plate` edge at `x_local = 199.0 mm` raises `under_plate` by **`+21 mm`** (`2lvl`: `314 → 335 mm`; `3lvl`: `424 → 445 mm`, plus `+6 / +9 mm` for `6 mm` drum shelves).
- **Re-clock `C4` to `exit_local = -25.0°`:** puts **`100%`** of `C4`'s real `44°` stator exit arc (`r = 102.5..117.0 mm`) inside `X_local = [211.9, 258.8] mm` (`+12.9 mm` clear of `sill_1`, `+5.2 mm` clear of closed `flap_1`, `+7.4 mm` clear of `±Y` walls). At `chute_angle = +8°` with `C4` shifted `+1 mm` (`(143, +53)` chute-local), the arc sits at `X_local = [212.9, 259.8] mm` (`+13.9 mm` / `+4.2 mm` / `+7.4 mm`).
- **Brief 2 refinement (`120 × 74 mm` shaft & sealed near-hinged `flap_1`, final `v0.19`):**
  - Moving `flap_1`'s hinge to the near wall (`x_local = 204.2 mm`, identical to `flap_2`) closes the Level 1 window shut with zero open gap above `sill_1`, leaves the outer back wall completely solid, and unifies `LINKAGE[1] == LINKAGE[2]`.
  - Deepening the uniform shaft to `chute_depth = 74.0 mm` (`chute_far = 273.0 mm`, `65.8 mm` behind closed `flap_1`'s barrel) and widening `chute_entry` to `120.0 mm` (`120 × 74 → 70 × 74 → 50 × 74 mm`) gives `frame.opening()` an `opening_inset = 7.0 mm` (`x_local = 206.0 mm`, shielding closed `flap_1`'s top tip `2.26 mm` under `feeder_plate`) and a `116.0 mm` Y opening. A `1×15` Technic beam (`119.2 × 8.0 × 7.4 mm`) exiting `C4` tangentially (`57.6 × 111.4 mm`) now drops flat at `0°` nose-down tilt with `+9.4 mm` X and `+4.6 mm` Y spare `[C]`.
  - Straight-down vertical ball clearance beneath `C4`'s finned rotor improves from **`Ø47.9 mm`** (`Brief 1` geometry) to **`Ø51.6 mm`** (`Brief 2` geometry) `[C]`. The chute shell splits cleanly into two bolted prints (`chute_top` + `chute_lower`) on **both** `desktop_3lvl` and `desktop_2lvl` (with a `40 mm` outer-wall print-foot skirt on `2lvl` so the ramp edge never starts in mid-air), restoring `HEIGHTS[2]` Level 1 front rim to `39.0 mm`.
- **Model the true `44°` exit notch** in `channels.py` rather than the `88 × 88 mm` world-aligned square cutout, and enforce 100% shaft containment via an automated test.

## 3. Per-bin bulk-volume bottlenecks and `1×15` beam capacity

### Aggregate long-beam counts in the private robotics sample (`13` designs) `[C]`

| Part (`Rebrickable ID`) | Total across `13` designs | Designs containing it | Min / Median / Mean / Max per design |
|---|---:|---:|---:|
| **`1×15` beam (`32278`)** | **`110`** | `13 / 13` | `1` / **`9`** / `8.5` / **`19`** |
| `1×13` beam (`41239`) | `70` | `13 / 13` | `1` / `4` / `5.4` / `12` |
| `1×11` beam (`32525`) | `97` | `12 / 13` | `0` / `5` / `7.5` / `19` |

*(Combined with `document 04`, these three straight beams account for `277` of the `300` pieces `> 80 mm` in the corpus; `1×15` beams alone represent `10.6%` of corpus bulk volume `[E]`.)*

### Single-bin bulk-volume bottleneck `[C]`

Evaluating feedable (`≤ 120 mm`) unique-part bulk volumes against `25°`-heap bin volumes (`desktop_2lvl`: `0.55 / 0.33 L`; `desktop_3lvl`: `0.48 / 0.33 / 0.25 L`):

- Across all cohorts (`FLL Challenge`, `SPIKE Prime + Exp.`, `Technic 2022–26`, `System 2022–26`, and the aggregated private robotics corpus), the tightest single-bin bottleneck is `32526` (`3×5` L-beam, `12.6%` of feedable robotics volume): **`40` pcs (`2.6 L` mixed LEGO)** in `desktop_2lvl` and **`30` pcs (`2.0 L` mix)** in `desktop_3lvl`.
- None of the public kits or `1,000`-piece mixes overflow a single bin within one batch.
- The `v0.18` `mini_helical` (`0.87 L` to lip, `~1.2–1.5 L` tumbling ≈ `300–500` pcs) stays below that `2.0–2.6 L` bottleneck so a single hopper load never overflows any bin.

### Realistic `1×15` beam capacity in Level 1 (`45°` wedge) `[E]`

- Usable Level 1 bin geometry: `138 mm` radial depth, `28 mm` inner width (only `3` beams side-by-side at the back) widening to `85 mm` mid-bin and `143 mm` front width, with `30 mm` (`3lvl`) / `36 mm` (`2lvl`) front rim (`0.46 L` / `0.52 L` at `25°` heap).
- Compared to hand-stacking (`~45–55` / `~55–65` beams), random free-fall "mikado" packing of slender rods (`L/d ≈ 15.7`) achieves only `~20–30%` fill efficiency (`~13–23` / `~15–26` by volume).
- The binding limit is **tipped-stick height**: above **`~12–18` beams (`3lvl`)** or **`~15–22` (`2lvl`)**, a beam falling nose-down onto the heap can protrude past the `30–36 mm` front rim and catch the chute lip (`+4 mm` clearance) as the drum rotates. One typical design (median `9` beams) fits a single bin; multi-design batches simply assign 2 of the 8 top bins to `1×15`. Physical measurement is queued with **B3**.

## 4. Top-deck packaging, chute angle and 3D tilted-barrel trade-offs

All sweeps enforce exact 3D tilted cylinder projections (body + `gear_tip` + rear bolt), `Z` clearance against `C4`'s stator (`z = 0..69 mm`) and lamp ring (`z = 178..208 mm`), standard clockwise rotation (`>= 180°` travel) on both `C3` and `C4`, and a **`<= 400 × 300 mm` laser bed** (2-piece `feeder_plate` requires `Y <= 395 mm`).

| Chute layout | Frame `X × Y` (area) | `feeder_plate` pieces | Largest barrel fitting inside plate | Outcome |
|---|---:|---|---|---|
| Edge (`0°`, `v0.19` `-X +20`) | `490 × 395 mm` (`19.4 dm²`) | `2` halves | `185 / 69.5 / 26.5°` (`+4.2 mm` margin); `200 / 72 / 30°` overhangs `5.4 mm` | Viable, tight |
| Corner (`45°`) | `~453 × 453 mm` (`20.5 dm²`) | **`4` quadrants** (`> 400 mm`) | Plenty of corner room, still capped by `220 mm` print bed | Rejected (`+5%` area, 4-piece plate) |
| Back-left corner (`-20°`) | `500 × 395 mm` (`19.8 dm²`) | `2` halves | **`148 mm` max** (`0.63 L`); `200–210 mm @ 30–31°` overhangs **`40.5–51.8 mm`** | **Rejected** *(pre-edit catch by Claude Opus 5.6)* |
| **Front-shifted (`+8°`)** | **`500 × 395 mm` (`19.8 dm²`)** | **`2` halves** (`SEAM = 32`) | **`200 × Ø144 mm @ 30°`** (`+15.0 mm` to chute opening; all 4 bolts on `feeder_plate_right`) | **Selected for `v0.19`** |

Why `-20°` failed: straight-line corner reach (`~217 mm`) ignored the barrel's width (`> 145 mm`) and `30°` tilt — a `205 mm @ 30.5°` barrel spans `~250 mm` in plan. Flipping the chute angle to **`+8°`** (same `+Y` side as `C4` and `C3`, keeping `C4` `+5.1 mm` inside the `+Y` frame edge) frees the entire `-Y` half of the `500 × 395 mm` deck so the enlarged `200 mm @ 30°` helical sits cleanly inside the frame with zero overhang and standard clockwise rotation on both `C3` (`~300°`) and `C4` (`~211°`).

## 5. Structural mechanics: drum shelves, hub prying and base frame

### Hanging `3 mm` shelf (`v0.18`) vs `6 mm` shelf + underneath `r = 58 mm` hub (`v0.19`) `[C]`

Load case per half-shelf: `10 N` (`~1.0 kg` brim-full bins + shelf, centroid `y = 105 mm`) plus an abuse case of `20 N` (`2.0 kg`) hand pressure at the rim (`y = 185 mm`) while pulling out a cardboard bin. Effective root width `120 mm` (deflection), `M3` DIN 125 washer bearing area `29.4 mm²`, `M5` washer bearing area `54.8 mm²`, birch perpendicular-to-grain crush limit `~6–8 MPa`.

| Configuration | Lever arm / Moment (`+2 kg` rim) | Peak bolt tension | Washer bearing stress | Tip sag @ `r = 190 mm` (strong `10` / weak `1.5 GPa`) |
|---|---:|---:|---:|---:|
| `v0.18`: `3 mm` hanging, `2 × M3/half @ r = 32` | `12.4 mm` / `4.44 N·m` | **`179 N`** | **`6.1 MPa`** *(crush limit)* | `1.00–9.34` / **`6.69–62.25 mm`** *(> `4 mm` lip gap!)* |
| `v0.19`: `6 mm` supported on `r = 55–58 mm` hub, `3 × M5/half @ r = 45–48` | `M = 2.95–3.10 N·m` | **`39–46 N`** | **`0.7–0.8 MPa`** | `0.05–0.73` / **`0.36–4.88 mm`** |

- The `v0.18` flat dovetail seam (`0.15 mm` laser play) transmits **zero bending moment**, so the opposite half-shelf cannot counterbalance the loaded side.
- Flipping `shelf_hub` underneath the shelf (where `17.5–53 mm` is clear below each shelf), upgrading shelves to **`6 mm` birch** (`8×` stiffer, eliminating `3 mm` birch completely from the machine), integrating the `r = 58 mm` flange onto `bottom_journal`, and adding a top printed `shelf_clamp_ring` bridging `y = 0` cuts bolt stress **`~9×`** and brings brim-full sag safely inside `rim_clearance = 4.0 mm` even on the weak veneer axis.

### Redundant `+X` base cross-bar `[C]`

In `v0.18`, the lower `+X` `2020` cross-beam carried **`0 N`** of drum load (all weight passes through the central `x = 0` `base_cross_beam` into the `±Y` longitudinal beams) and **`0`** rubber feet (all 4 sit on the `±Y` beams). It added only minor torsional racking resistance via single-bolt corner-bracket friction. Deleting it saves `355 mm` of `2020`, `2` corner brackets, and `4` M5 screws, leaving an unobstructed floor beneath the chute.

### Drive and bearing ratios `[F]/[C]`

- `StepperOnline 17HS15-1684S-PG5` uses a real **`5.18:1`** planetary ratio `[F]` (firmware must use `5.18`, not `5.0`).
- Reflected load-to-rotor inertia drops `25×` from `11,359:1–23,665:1` (`1:1` direct drive) to **`374:1–452:1`** (`v0.18` `desktop_2lvl` / `desktop_3lvl`), delivering **`7.59×` / `6.67×`** dynamic torque margin (`180°` in `3 s`) on `2 × 6204-ZZ` bearings (`6,550 N` static rating vs `~36–46 N` drum load).

## 6. Evaluated and rejected concepts

| Concept | Verdict | Engineering rationale |
|---|---|---|
| Lightly tilted bins (`5°–10°` radial slope) | **Reject** | Static friction of ABS LEGO on corrugated cardboard is `μ ≈ 0.35–0.45` (`arctan(μ) ≈ 19°–24°`) `[E]`. Any slope below `~22°` does **not** slide pieces to the back; `>= 22°` wastes `~60 mm` height per level (`+180 mm` on `3lvl`) and complicates bin geometry for zero benefit. |
| Laterally angled bins (self-aligning beams) | **Reject** | Same friction trap (`~22°` threshold), cuts usable bin area in a wedge plan, and beams still bridge sideways during random free-fall. |
| Off-axis tangential top chute for Level 1 | **Reject** | The shared vertical shaft must feed narrow `30°` / `22.5°` lower bins (`8 mm` mouth margin); aiming Level 1 off-axis breaks lower-level alignment or forces a complex curved diverter, while radial `45°` bins already clear `1×15` beams by `~18–22 mm` `[C]`. |
| Dedicated status OLED (`0.96"–1.3"` I2C) | **Defer (optional)** | Hardware costs only `2–7 €` `[E]`, but Phase 1 already requires a laptop beside the machine showing full UI/counts at `0 €`. Worth adding only later if running standalone classroom demos without looking at the laptop. |
| Motedis internal brackets (`Innenwinkel`) | **Defer (optional)** | Viable torsionally because bolted birch diaphragms brace the frame `[F]`, but bars must be ordered individually to omit the front-top `+X` beam and include shaft/inner cuts. |
| **`desktop_3lvl` as default preset** | **Adopt** | Adds `~+33 €` (`+8%` BOM) and `+110 mm` height over `desktop_2lvl` for **`+50%` bins (`36` vs `24`)** and clean 3-tier grading (`≤ 40`, `41–64`, `65–120 mm`). Keep `desktop_2lvl` as a secondary compact preset. |

## 7. Fast exact-confirmed CAD verification (`10×` speedup) `[C]`

Full implementation details live in [Devlog 018](../devlog/018-cad-v018-desktop-compact-10x-tests-single-beam-viewer-and-bom.md) and [`AGENTS.md`](../../AGENTS.md):

- Warm default `uv --directory cad run pytest -q` dropped from **`90.45 s` → `8.74–9.84 s`** (`0` warnings, `0` geometry changes, `0` report diffs, runtime `dependencies = ["build123d>=0.15.0"]` untouched).
- Architecture: compact `BinTools` shared-`TShape` SHA-256 build cache (`109 MB → 8.51 MB`, `max_bb_diff ≤ 1.14e-13`), dev-only `manifold3d` interference prefilter confirmed by exact OCCT `common_volume` (clean fallback when absent), vectorized exact point-to-triangle prefilter in `ball_passage`, exact cylindrical `(r, z)` annulus filter in `StaticSet.check_rotation` (`55,845 → 99` pairs on `3lvl`), `BRepExtrema_DistShapeShape` on raw `TopoDS_Compound`s, and `BRepLProp_SLProps` in `min_wall`.
- Reaching `< 1 s` wall time from CLI is impossible without a persistent Python daemon because importing `build123d`/`OCP` DLLs + `pytest` carries a fixed `~4.0–4.5 s` startup cost on Windows `[C]`.

## 8. Worst-case 3D-diagonal (`ext`) chute routing and Technic frame STL fit matrix

### 3D-diagonal (`ext`) routing audit `[C]`

Testing every part's worst-case rigid orientation (true vertex-to-vertex 3D bounding diagonal `ext`, rather than longest bbox axis `L`) across the aggregated private robotics corpus (`13` designs, `7,200` pieces, aggregate only) and public reference kits (`SPIKE Prime` `1,137` pcs; `FLL Challenge` `7,418` pcs):

| Corpus | Excluded pieces after `80–120 mm` thin beams/axles pass **B1** | Dominant excluded parts |
|---|---:|---|
| Private robotics sample (`7,200` pcs) | **`6` pcs (`0.08%`)** — `5` wide `80–120 mm` + `1` `> 120 mm` | Rare oversized frames/panels/plates (`294` thin `80–120 mm` beams & axles = `98.0%` of `> 80 mm`) |
| `SPIKE Prime` (`1,137` pcs) | **`2.55%`** | `7×11` / `11×15` / `11×11` quarter-circle frames, `11L` panels, `32L` axles, `2×16` plates |
| `FLL Challenge` (`7,418` pcs) | **`1.94%`** | Same oversized frames, long panels, `32L` axles, and `2×16` plates |

Routing by true 3D diagonal `ext` (`ext ≤ 40 mm → L3`, `40 < ext ≤ 64 mm → L2`, `ext > 64 mm → L1`) eliminates orientation-dependent bridging:

- **`100.0%` of L3 (`5,675` pcs)** and **`100.0%` of L2 (`601` pcs)** fit at **every** 3D orientation `[C]`.
- `299` `3×5` L-beams (`32526`, `ext = 43.7 mm`) shift automatically from L3 into the roomier `30°` L2 bins `[C]`.
- `41` `5×7` Technic frames (`64179`, `56 × 40 × 8 mm`, `ext = 66.0 mm`) shift out of L2 (where they carried a `0.5 mm` bridge risk) into L1 `45°` bins (`ext = 66.0 < 74 mm` chute depth, flat at any angle) `[C]`.

### Technic frame V2 STL fit matrix `[C]`

Checked directly against the sliced unmodified V2 `C3`/`C4` STLs (`C3` output guide inner clearance `r = 67.8 mm`, `C4` hub `r = 36.0 mm`, `C4` `5`-fin gap `68°` net, `C4` inner exit chord `74.9 mm` at `r = 100 mm`) and the `v0.19` `desktop_3lvl` chute/L1 bin:

| Frame (`Rebrickable ID`, size mm) | `C3` radial `d_in` vs `67.8 mm` | `C4` angular span vs `68°` | `C4` exit chord vs `74.9 mm` | L1 `45°` bin spare | Verdict |
|---|---:|---:|---:|---:|---|
| **`5×7`** (`64179`, `56 × 40 × 8`) | `73.6 mm` (pass) | `41.7°` (pass) | `56.0 mm` (pass) | `+67 mm` | **Pass all** |
| **`5×11`** (`64178`, `87.2 × 40 × 8`) | `68.4 mm` (grazes `C3` guide) | `65.5°` (tight) | `87.2 > 74.9 mm` (nose-first only) | `+35 mm` | **Borderline in V2** — validate in **B1** |
| **`7×11`** (`39794`, `88 × 56 × 8`) | `52.4 mm` (**fail**) | `80.0°` (**straddles 2 fins**) | `88.0 > 74.9 mm` | — | **Incompatible** with V2 / `mini_helical` — pull by hand |
| **`11×15`** (`39790`, `120 × 88 × 8`) | `12.4 mm` (**hits `r = 36` hub**) | `156.6°` (**2.3 sectors**) | `120.0 > 74.9 mm` | `−59.4 mm` (**too wide**) | **Incompatible everywhere** — pull by hand |

## 9. V2 stator/drive STL audit and spacious `Ø430 mm` (`R = 215 mm`) scaling (`v0.24`)

### Real V2 drive-train STL measurements `[F]/[C]`

Direct slicing of the unmodified V2 drive STLs (`stator-323b2d1f94a5.stl`, `nema-bracket-8b2bea87360e.stl`, `output-gear-69ae2f998fe3.stl`, `idler-gear-dd13e9269f08.stl`, `input-gear-3587940de2e8.stl`) exposed a stale `v0.8` placeholder in `cad/src/tinysorter_cad/channels.py` (`C3` at `r = 55 mm`, `C4` at `r = 150 mm, 203.4°`) that had falsely created a `C4_motor ↔ C3_column` forbidden travel band at `226°–248°`:

| Component | Measured STL value | Implication |
|---|---|---|
| `stator` open bottom center | `r_min = 103.00 mm` | Hollow underneath across all `360°`; `4.0 mm` radial gap around `130T` gear |
| `stator` outer dovetails | `11` grooves every `25.7°` (`28.4°..285.5°` from exit) | `C3` stand columns can mount at any 3 grooves clear of `C4` & helix |
| `stator` lower skirt cutout | `224°–266°` (`Z = -16..-4 mm`, beside exit `270°–313°`) | Fixes stock V2 motor at **`(r = 141.4 mm, exit − 46.6°)`** |
| `output-gear` (`130T`) | `Ø198.0 mm`, `Z = [-11.0, -3.0] mm` | External teeth meshing with `24T` idler |
| `idler-gear` (`24T`) | Center `(-39.5, -109.3)`, `r = 116.2 mm`, `Z = [-11.0, -3.0] mm` | Passes through the `224°–266°` skirt cutout |
| `input-gear` (`12T`) | Center `(-60.0, -128.1)`, `r = 141.4 mm`, `Z = [-9.5, 11.4] mm` | `exit − 46.6°` |
| `nema-bracket` | `210.7 × 255.9 × 34.8 mm` | Exceeds `220 × 220 mm` bed; does **not** touch LEGO flow |

On `C4`, stock `exit − 46.6°` places the `NEMA 17` directly over the chute mouth (`distance_to(hole) == 0`, proven by `test_untouched_v2_channels_c3_c4_and_travel`). Keeping V2 `stator` and `rotor` STLs untouched (zero singulation change) and replacing only the bracket with compact `< 220 mm` Phase-3 mounts frees both channels: `C3_nema17` tucks under `C3` (`r = 55 mm`, inside the `80 mm` stand, columns at real dovetails `1, 6, 10`), and `C4_nema17` sits above the plate at **`+165°`** on the stock `141.4 mm` gear radius (`151.9 mm` from the mouth, `85.6 mm` from plate edge; `0.4 mm` stator↔motor gap noted for Phase-3 bracket review) `[C]`.

### Drum radius scaling: restoring `8 × 45°` Level 1 without `1×15` dead zones `[C]`

Sweeping `drum_outer_radius` for all-yaw (`0°–90°`) flat `1×15` beam fit, un-rotated landing from `C4`, `5×7` frame fit in Level 2 (`12 × 30°`), and `NEMA 17 PG5` inertia/torque scaling (`v0.23` `R = 190 mm` baseline = `1.00×`):

| Drum `R` / `Ø` (mm) | `400×300` 2-half bed? | Best L1 (`n × angle`) | `1×15` min room (`0°–90°`) | `1×15` live land (`−100° / −110°`) | `5×7` in L2 | Scaled `vol` / `J` / `PG5` |
|---|---:|---|---:|---:|---:|---|
| `190` / `Ø380` | Yes (`Y = 395`) | `6 × 60°` (`34 / 22` bins) | `+8.1 mm` | `+6.7 / +6.4 mm` | `−0.1 mm` | `1.00× / 1.00× / 6.3×` |
| `190` / `Ø380` | Yes (`Y = 395`) | `8 × 45°` (`36 / 24` bins) | **`−0.8 mm`** *(dead `55°–75°`)* | `−4.2 / −8.6 mm` | `−0.1 mm` | `1.00× / 1.00× / 6.3×` |
| `195` / `Ø390` | Yes (`Y = 400`) | `7 × 51.4°` (`35 / 23` bins) | `+6.4 mm` | `+5.0 / +0.2 mm` | `+0.9 mm` | `1.06× / 1.11× / 5.7×` |
| `210` / `Ø420` | No (`Y >= 430`) | `8 × 45°` (`36 / 24` bins) | `+4.7 mm` | `+3.1 / −0.9 mm` | `+3.9 mm` | `1.23× / 1.49× / 4.2×` |
| **`215` / `Ø430` (`v0.24`)** | **4 quadrants** (`215²`) | **`8 × 45°` (`36 / 24` bins)** | **`+6.05 mm`** *(`@65°`)* | **`+4.76 / +4.77 mm`** *(`v0.24`)* | **`+4.88 mm`** | **`1.29× / 1.64× / 4.15×`** *(exact)* |

## 10. Raised bin fronts, honest drop-zone cone payload & radial `+Y` `C4` geometry (`v0.25`)

### Honest drop-zone cone vs old wall-hugging wedge `[C]`

In `v0.24`, `bins.py:payload()` modeled a wedge rising straight back from `low_from` to `wall_height - 8 mm` against the rear wall. That assumed LEGO tumbles rearward uphill past the drop point. In `v0.25`, `payload()` models a symmetric **3D cone** at `repose_deg = 25°` centered halfway between the inner back wall (`bin_back_radius + cardboard`) and `low_from` (`middle = 109–119 mm`), capped at `front_height - 4 mm` outside `low_from` and `wall_height - 8 mm` everywhere, alongside `flat_litres()` (strictly horizontal fill to `front_height - 4 mm`):

| Preset / level | `v0.24` fronts (mm) | `v0.24` old wedge (L) | `v0.24` drop cone (L) | `v0.24` flat (L) | `v0.25` fronts (mm) | **`v0.25` drop cone (L)** | **`v0.25` flat (L)** |
|---|---:|---:|---:|---:|---:|---:|---:|
| `3lvl` L1 (`45°`, wall `92`) | `34` | `0.63` | `0.45` | `0.39` | **`50`** | **`0.68`** | **`0.62`** |
| `3lvl` L2 (`30°`, wall `78`) | `34` | `0.41` | `0.34` | `0.24` | **`50`** | **`0.48`** | **`0.39`** |
| `3lvl` L3 (`22.5°`, wall `78`) | `35` | `0.31` | `0.27` | `0.18` | **`50`** | **`0.36`** | **`0.28`** |
| `2lvl` L1 (`45°`, wall `98`) | `39` | `0.70` | `0.52` | `0.46` | **`54`** | **`0.73`** | **`0.68`** |
| `2lvl` L2 (`22.5°`, wall `85`) | `53` | `0.41` | `0.39` | `0.30` | **`54`** | **`0.39`** | **`0.31`** |

- **Cone peak sensitivity:** placing the cone center further forward at `x = 130 mm` lowers symmetric cone volumes to `0.58 / 0.45 / 0.35 L` (`3lvl`) and `0.63 / 0.37 L` (`2lvl`) — roughly `−15%` on Level 1. Measure the real drop-zone center during **B1/B3**.
- **`front_height` ↔ `220 mm` bed ceiling:** shelf pitch follows ball passage above `front_height` (not `wall_height`), so trimming `wall_height` saves `0 mm`. Raising `3lvl` fronts `34/34/35 → 50/50/50 mm` adds **`+47 mm`** total height (`785.4 → 832.4 mm`, loading `659 → 706 mm`) and pushes `chute_lower` from `199.5` to **`215.5 mm`** (`<= 220 mm`; raising L2 front past `~52 mm` breaches `220 mm`). `2lvl` (`39/53 → 54/54 mm`) adds **`+16 mm`** (`667.4 → 683.4 mm`, `chute_halves = 189.0 / 58.5 mm`).

### Radial `+Y` `C4` vs tangential `v0.24` (`[C]`)

Moving `C4` to the **`+Y` side** (`c4_at = (203, 143.5)`, `c4_exit = -78°`, `chute_angle = -4°`, `c3_bearing = 176°`, `helical_heading = 108°`) with an asymmetric `600 × 525 mm` frame (`frame_x = (−245, 355)`, `frame_y = (−240, 285)`) aligns CW `1×15` beam ejection nearly radially (`12°` off Bin 1's midline) instead of sideways across the bin:

| Metric | `v0.24` (tangential `C4`, `−20°`) | **`v0.25` (radial `+Y` `C4`, `−78°`)** |
|---|---:|---:|
| `landing_along_exit_tangent` (mm) | `4.76` | **`10.51`** (`+5.75 mm`) |
| `beam_to_cheek_mm` (tangent / crosswise) | `~1.4 / 3.5` *(recomputed)* | **`21.94 / 3.50`** |
| `c4_mouth_blocked_pct` | `22.8%` | **`20.7%`** |
| `vertical_ball` under `C4` (mm) | `Ø121.3` | **`Ø120.0`** |
| `C3 / C4` travel | `290° / 245°` | **`272° / 258°`** |
| `plate_border` (mm) | `30.6` | **`51.5`** |
| `tipping` margin `3lvl / 2lvl` (mm) | `214.4 / 212.4` | **`245.0 / 241.6`** |
| `PG5` running margin `3lvl / 2lvl` | `4.15× / 5.01×` | **`3.67× / 4.88×`** |

Note: at `helical_heading = 120°`, the helix cradle overhangs the chute mouth; moving to **`108°`** keeps the full 7-solid helix `8.2 mm` clear of the opening (`23.7 mm` from plate edge). Crosswise tumbled `1×15` beams falling beside `C4` clear the outer wall by `1.5 mm`, and flat radial beams clear the raised `hood_low` visor by `1.5 mm`.
