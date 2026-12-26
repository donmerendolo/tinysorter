# Devlog 014 · CAD v0.14 modeled electronics, 5 viewer configs, universal plate, BOM 3D thumbnails and viewer mesh dedup

Date: 2026-12-26. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** CAD `v0.14` adds the electronics directly into the parametric 3D assembly via a new [`electronics.py`](../../cad/src/tinysorter_cad/electronics.py) module, exposing **5 orthogonal choices** (`None` + 4 real hardware configurations) in `viewer.html` while keeping `Feeder` at its 2 presets (`c1_c4`, `stave_helical`). All four active setups mount on one updated universal `electronics_plate_6mm.dxf` (`≥ 6.25 mm` minimum wood ligament; **incompatible with `v0.13` right-side holes**), `bom.html` upgrades 7 newly modeled rows from hand-drawn 2D icons to real shaded 3D vector thumbnails with exact in-machine locators and an **Electronics configurations `[E]`** comparison table, and canonical mesh deduplication shrinks `viewer.html` by **`44%`** (`7.71 MB → 4.29 MB` raw, `1.94 MB → 1.35 MB` gzip). Independent verification: **`222 passed in 578.71s (0:09:38), 0 warnings`** (`100` core in `113.75 s`), `report` exit `0`, **`25` DXFs**, `7` PNG review sheets inspected, headless Edge (`1280×900` & `390×844, dpr = 3`) clean (`0` errors, `0` external requests). Nothing has been physically built yet (`G7` pending).

## Five selectable electronics configurations (`viewer.html?electronics=...`)

The `Electronics` selector sits directly beneath `Feeder` and is independent of it (switching `Feeder` preserves `electronics`; switching `Electronics` preserves `Feeder`, drum/helical angles, flap pose, and camera). `?focus=` links targeting an electronics BOM row auto-switch to a configuration that includes the part on page load (`laptop_5axis` first).

| Key | Label | Host | Controller | Drivers & servos | Delta vs baseline `[E]` |
|---|---|---|---|---|---:|
| `none` | `None` | — | — | — | — |
| `laptop_5axis` *(default)* | `Laptop + 5-axis` | 14" laptop ref silhouette on `feeder_plate` *(unweighed, not in BOM)* | `1 ×` 5-axis mainboard (`110 × 85 mm`) | `5 ×` plug-in `TMC2209` + `PCA9685` | **`0.00 €`** *(baseline)* |
| `opi_5axis` | `Orange Pi 5 + 5-axis` | `Orange Pi 5` (`100 × 62 mm`, `94 × 56` M3) on plate | `1 ×` 5-axis mainboard (`110 × 85 mm`) | `5 ×` plug-in `TMC2209` + `PCA9685` | **`+195.68 €`** |
| `opi_dual_pico` | `OPi 5 + 2× SKR Pico` | `Orange Pi 5` (`100 × 62 mm`) on plate | `2 × BTT SKR Pico` (`56 × 85 mm`, vertical) | `8 ×` onboard `TMC2209` (`5` used), onboard servo pins | **`+222.18 €`** |
| `minipc_5axis` | `Mini-PC + 5-axis` | `N100 / NUC` mini-PC (`115 × 115 × 42 mm`) on VESA `100 × 100` | `1 ×` 5-axis mainboard (`110 × 85 mm`) | `5 ×` plug-in `TMC2209` + `PCA9685` | **`+240.00 €`** |

- **Shared across all 4 active configurations:** certified external **`Mean Well GST120A24` (`24 V 120 W`, `167 × 67 × 35 mm`, ~`0.60 kg`)** zip-tied with IEC C14 inlet facing `-Y` (`psu_cuts = 0`), 4-port USB hub (`95 × 42 × 18 mm`) zip-tied with ports facing `+Z` toward `WIRE_SLOT`, `24 → 5 V 5 A` buck converter (`62 × 36 × 18 mm`) zip-tied at `(335, 132)`, and `3 × OV9732` USB camera modules (`38 × 38 × 1.6 mm` PCB, `Ø14 × 18 mm` lens pointing `-Z`, **`168 mm` lens to rotor**) centered in the `C2–C4` rings.
- **Universal `electronics_plate_6mm.dxf` (`396.1 × 296.1 mm`):** single-plate mounting for VESA `75/100`, Raspberry Pi 5 (`58 × 49`), Orange Pi 5 (`94 × 56`), 5-axis mainboard (`102 × 76` at `(296, 216)`), dual vertical SKR Pico (`49 × 76` at `(259, 216)` & `(333, 216)`), PCA9685 (`56 × 19` at `(256, 132)`), and zip-tie slots for PSU, USB hub, buck converter, and wire looms — **`≥ 6.25 mm`** minimum birch ligament between any two cuts.
- **Hardware & CAD hygiene:** every board mounts on **`8 mm` nylon M3 standoffs** (`pcb_standoff`, `0.08 €`, in `SPARED`; `8` pcs in `laptop_5axis`: `4` mainboard + `4` PCA9685) with **`M3 × 20` cap screws**, washers, and nuts (`M4` VESA screws come with the mini-PC, keeping machine BOM strictly `M3/M5/M8`). All modeled solids remain single-material leaves with zero helical threads.

## BOM comparison (`v0.13 → v0.14`, `2+1`, `28` bins, `[E]`, `laptop_5axis` baseline)

All prices are estimates `[E]`. Certified external `24 V 120 W` PSU remains non-negotiable (`psu_cuts = 0`).

| | `c1_c4` v0.13 | `c1_c4` v0.14 | `stave_helical` v0.13 | `stave_helical` v0.14 |
|---|---:|---:|---:|---:|
| Exact count (`Used`) | `501.28 €` | **`502.64 €`** | `508.25 €` | **`509.61 €`** |
| With spares (`Order`) | `525.84 €` | **`527.39 €`** | `542.85 €` | **`544.15 €`** |
| EU packs and kits | `435.44 €` | **`436.80 €`** | `442.41 €` | **`443.33 €`** |
| With non-safety further cuts | `412.44 €` | **`413.80 €`** | `419.41 €` | **`420.33 €`** |
| Adult-only bench prototype *(never classroom)* | `394.44 €` | `395.80 €` | `401.41 €` | `402.33 €` |
| Fasteners used (incl. standoffs & washers) | `555` | `587` | `740` | `772` |
| Small hardware, `Used / Order` | `591 / 900` | `631 / 925` | `793 / 1175` | `833 / 1195` |
| PLA / PETG (g) | `175 / 582` (`757`) | `175 / 582` (`757`) | `175 / 600` (`775`) | `175 / 600` (`775`) |
| `2020` extrusion (m) | `10.594` | `10.594` | `10.594` | `10.594` |

- **Category delta (`v0.13 → v0.14`):** strictly **`Fasteners +1.36 €`** (`51.09 → 52.45 €` on `c1_c4`; `59.25 → 60.61 €` on `stave_helical`) from `8 × pcb_standoff` + `8 × M3 × 20` + `16 × M3` washers + `8 × M3` nuts (`+32` pcs).
- **3+1 delta:** **`+32.87 €`** (unchanged).
- **BOM thumbnails (`thumbs.py`):** removed `e_board`, `e_tmc2209`, `e_pca9685`, `e_psu`, `e_buck`, `e_usb`, and `v2_camera` from hand-drawn `ICONS`; each now renders a shaded 3D vector thumbnail and exact in-machine locator with working **"Highlight in 3D viewer"** CTA. `e_mains` and `e_wire` stay `not in 3D CAD` with zones aligned to the real C14 inlet and `electronics_plate`/`cable_clip_2020`.
- **Host cost estimates `[E]`:** Orange Pi 5 `195 €`, BTT SKR Pico `30 €`, Mini-PC `240 €` (based on EU retail listings; re-quote before buying).

## Mass, CoG, tipping & clearances (`tinysorter-cad report` + exact B-rep checks)

`laptop_ref` is excluded from `mass_props` and BOM (reference silhouette only, like `human_1600mm`).

| Metric | `c1_c4` v0.13 | `c1_c4` v0.14 | `stave_helical` v0.13 | `stave_helical` v0.14 |
|---|---:|---:|---:|---:|
| Empty mass (kg) | `22.35` | **`23.20`** | `23.26` | **`24.11`** |
| Empty CoG (mm) | `[19.4, −1.0, 474.2]` | **`[8.5, −6.6, 475.6]`** | `[24.0, −5.5, 484.8]` | **`[13.3, −10.7, 485.9]`** |
| Empty edge margin / push | — | `258.5 mm` / `47.8 N` | — | `253.7 mm` / `52.5 N` |
| Worst-column edge margin / push | `243.6 mm` / `44.5 N` | **`254.3 mm` / `48.2 N`** | `239.2 mm` / `49.0 N` | **`249.7 mm` / `53.0 N`** |

Adding the `0.85 kg` mounted electronics on `-X` counterbalances the `+X` chute, improving worst-case tipping margin by **`+10.5 to +10.7 mm`** and push resistance by **`+3.7 to +4.0 N`**.

| Clearance check | Measured |
|---|---|
| `electronics_plate` `+X` face to `Ø360` upper drum | **`124 mm`** |
| `electronics_plate` bottom edge above `Ø600` bottom ring | **`162 mm`** |
| Exact 3D clearance to swept `Ø360` drum (`laptop_5axis` / `opi_5axis` / `minipc_5axis`) | **`92.3 mm`** *(X-gaps: `89 mm` PSU, `80 mm` Mini-PC)* |
| Exact 3D clearance to swept `Ø360` drum (`opi_dual_pico`) | **`102.4 mm`** |
| `OV9732` lens tip to rotor | **`168 mm`** (`Ø80 mm` ball into `C2` still passes) |
| Laptop screen (`105°`) to `C2` stator | **`4 mm`** (base overhangs plate edge `94 mm`) |
| `electronics_plate_6mm.dxf` minimum wood ligament | **`≥ 6.25 mm`** |

## Output file sizes (raw / gzip level 9)

| File | v0.13 raw | v0.14 raw | v0.14 gzip |
|---|---:|---:|---:|
| `viewer.html` | `7,706,088 B` | **`4,292,371 B`** *(−44.3%)* | **`1,353,632 B`** *(−30.4%)* |
| `bom.html` | `1,287,755 B` | **`1,355,267 B`** | `297,061 B` |
| `bom.json` | `111,695 B` | **`114,642 B`** | `18,325 B` |
| `index.html` | `6,069 B` | `6,069 B` | `1,803 B` |
| `tinysorter_c1_c4.glb` | `8,434,404 B` | `9,098,772 B` | `917,561 B` |
| `tinysorter_stave_helical.glb` | `13,317,348 B` | `13,984,260 B` | `1,627,762 B` |

Canonical mesh deduplication (`s.located(Location())` in `_walker()`) stores identical parts — such as screws, nuts, washers, standoffs, and identical bin panels — once in `MESHES` even with different world poses, shrinking `viewer.html` by **`3.41 MB` raw** even while adding 5 electronics scenes.

## Deviations & before-building checks

1. **Laptop overhang (`electronics.py`):** placing the open 14" laptop at the brief's coordinates (`X ∈ [-365, -145]`) collided its `105°` screen with the `C2` stator. Moving it `59 mm` outward (`X ∈ [-424, -204]`) clears `C2` by **`4 mm`**, leaves `WIRE_SLOT` open, and keeps its CoG `52 mm` inside the plate edge — but its base overhangs **`94 mm`** past the plate (`~7 N` on the front edge tips it). **Use a rubber mat or place the laptop on a side table.** The `682 mm` bounding box excludes `laptop_ref`.
2. **`?focus=` auto-switching (`viewer.html`):** switches to a configuration containing the focused part on initial load. Manually switching afterward to a configuration without that part displays `"No '<part>' in this machine"`, as expected.
3. **`5 A` buck headroom:** one `24 → 5 V 5 A` converter is tight for an `Orange Pi 5` (up to `4 A` peak) plus two `MG995` servos. Measure voltage sag under load, or give the SBC its own buck converter.
4. **Mini-PC power brick & camera mounts:** the mini-PC uses its own unmodeled external brick (one extra mains plug). Camera PCBs float centered inside V2's camera ring envelopes because the real mounts belong to V2's printed channel rings.
5. **Plate compatibility:** a `v0.13` `electronics_plate_6mm.dxf` lacks the updated right-side `102 × 76 mm` / dual-Pico / PCA9685 / buck-slot layout and **does not fit `v0.14`**. Verify `Orange Pi 5` (`94 × 56 mm`) and your chosen mainboard holes against real hardware before cutting.
6. **G6 doc cleanup:** corrected three stale figures in `cad/README.md` (`419 → 420 €`, `132 → 141 g` `motor_bracket`, `M5 × 40 → M5 × 50` tensioner screw).

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`[E]` tags on host/board pricing; datasheet dimensions for GST120A24, SKR 3, PCA9685, OV9732) |
| G2 · Calculation | Passed (independent **`222 passed in 578.71s (0:09:38), 0 warnings`**, `100` core in `113.75 s`, `report` exit `0`, exact radial clearances verified via `task-2013`) |
| G3 · Disagreements | Passed (laptop `C2` collision resolved `+59 mm` outward; `5 A` buck & `v0.13` plate caveats flagged openly) |
| G4 · Hygiene | Passed (`0` leaks, only approved `REPO_URL` in HTML, `bom.json` URL-free, `25/25` DXFs) |
| G5 · Reference intact | Passed (`6/6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` `4/4`, runtime deps `["build123d>=0.15.0"]` only, `psu_cuts=0`, all `7` PNG review sheets + `tinysorter-v014.png` visually inspected, Edge `1280×900` & `390×844 dpr=3` clean, `3` stale `cad/README.md` figures fixed) |
| G7 · Physical test | Pending |
