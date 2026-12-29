# Devlog 021 · CAD v0.21 corner chute, shifted post, core-mounted PG5 and 215 mm helix

Date: 2026-12-29. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (Brief 1).

**Summary.** Driven by owner review of `v0.20` on mobile and an Axiomatic decoupling question (*"what if we move the aluminum bar?"*), **`v0.21.0`** decouples both the `(+X, +Y)` corner post and the drum `nema17_pg5` motor: shifting the post to `x = 105.5 mm` under a continuous `480 mm` cantilevered `+Y` `top_beam` opens the corner for a **`+24°` chute** (`-Y` servos), while inverting `PG5` beneath the flat `feeder_plate` into the hollow `Ø84 mm` drum core clears `C4_nema17` in `Z` at `+0 mm` height. Straight-down drop under `C4` grows **`Ø51.6 → Ø57.7 mm`** (`+6.1 mm`), the single-piece helix grows **`200 → 215 mm` (`1.27 → 1.49 L`, `+17.3%`)**, drum-side chute teeth are removed, and the lower back wall tapers `15°` inward. All seven release gates, `inspect --clashes`, visual review, and a fresh `no-dev` venv parity check pass with `0` warnings.

## What we did

1. **Shifted `(+X, +Y)` post & cantilevered `+Y` `top_beam` (`params.py`, `analysis.py`, `layout.py`).**
   - Moved the `(+X, +Y)` post inward along `+Y` to `x = 105.5 mm` (`444 / 328 mm` whole-mm cut) beneath a continuous `480 mm` `+Y` `top_beam` (`167 mm` cantilever over the corner chute) and shortened the `+Y` `base_beam` to `293 mm` (zero floor bar beneath the chute).
   - Updated `tipping()` to measure distance from CoG to the exact 4-foot convex polygon rather than the old symmetric rectangle; added `corner_clear` check to `check-layout`.
2. **Core-mounted inverted `nema17_pg5` (`params.py`, `frame.py`, `drum.py`).**
   - Widened `gantry` from `32 → 38 mm` (`7 mm`/side around `PG5`); hung `nema17_pg5`, `drive_coupler`, and upper `6204` inside a stationary `upper_mount` turret inside the `Ø84 mm` hollow drum core (`6.0 mm` radial clearance to L1 bins, `51 / 57 mm` above `shelf_1`).
   - Removed the `Ø28` top-deck coupler hole from `feeder_plate`, leaving `(0, 0)` flat and unobstructed for `C4_nema17` (`6.0 mm` above `PG5`).
   - Shortened `shaft_2020` to `301 / 185 mm` (whole-mm cuts).
3. **Corner chute (`+24°`), larger uncovered `C4` throat & `215 mm` `mini_helical` (`params.py`, `zones.py`, `channels.py`, `mini_helical.py`).**
   - Rotated chute into the corner at **`+24°`** (`5.86 mm` under the `+Y` top beam; `25°` left only `1.9 mm`) and flipped `keepout_servos` to the **`-Y` side**.
   - Widened `chute_entry` to `124 mm` (`67 × 120 mm` hole, still `4 mm`/side inside L1 `45°` bin mouth) and pulled `C4` inward to `(124, 25)` at `c4_exit = -14°`, `c3_bearing = 214°` (`C3` mast `180°`, `C4` mast `135°`).
   - Grew `HELIX_LENGTH` `200 → 215 mm` (parallel to the back edge, `1.49 L` to lip, `<= 220 mm` single-piece printable, `+0 mm` machine height).
4. **Clean chute body (`chute.py`).**
   - Kept clean functional width steps (`124 → 70 → 50 mm`), removed the protruding drum-side beaks and square overhang teeth, replaced the boxy hood with a sleek angled deflector wedge, and leaned the outer back wall inward `15°` below the lowest flap.
5. **Tests, renders & docs (`render.py`, `test_project.py`, `cad/README.md`, `pyproject.toml`).**
   - Bumped `cad/pyproject.toml` to `0.21.0`; added 2 new tests in `test_project.py` (`test_shifted_post_makes_way_for_the_chute`, `test_drive_hangs_in_the_core_of_the_drum`); regenerated `cad/out/` (`build` + `render`) and copied `hero_desktop_3lvl.png` to `docs/images/tinysorter-v021.png`.

## What we measured · SBCE trade-off table (`v0.20 → v0.21`, `[C]`)

| Metric | `v0.20` | `v0.21` | Delta / note |
|---|---:|---:|---|
| Footprint × height `3lvl` / `2lvl` (mm) | `500 × 395 × 776.4 / 660.4` | `500 × 395 × 776.4 / 660.4` | `+0.0 mm` |
| Chute angle / feeder plate hole (mm) | `+8°` / `67 × 116` | **`+24°`** / **`67 × 120`** | Freed `-Y` deck, wider throat |
| Straight-down vertical ball under `C4` | `Ø51.61 mm` | **`Ø57.71 mm`** | **`+6.10 mm`** |
| `1×15` beam entry margin `X / Y` (mm) | `4.69 / 2.29` | `15.20 / 1.20` | Still enters flat |
| Smallest `C4` exit-arc margin (mm) | `6.90` | **`0.92`** | Tight — verify on print (**B1**) |
| Mini-helical barrel / `litres_to_the_lip` | `200 mm / 1.27 L` | **`215 mm / 1.49 L`** | **`+17.3%`**, still `<= 220 mm` |
| `C3 / C4` clockwise travel (deg) | `294° / 213°` | `285° / 204°` | Above `170° / 200°` |
| Tipping margin `3lvl / 2lvl` (mm) | `187.4 / 186.8` *(rect)* | **`162.7 / 165.5`** *(real quad)* | `33.7 / 40.7 N` push |
| `bin_litres` `3lvl` / `2lvl` (L) | `0.44/0.30/0.22` & `0.50/0.30` | `0.43/0.30/0.22` & `0.50/0.30` | `−0.01 L` on L1 (`3lvl`) |
| Modeled envelope mass `3lvl / 2lvl` (kg) | `10.08 / 9.07` | `10.14 / 9.13` | `+0.06 kg` |
| Drum `PG5` margin `3lvl / 2lvl` (run / hold) | `6.27× / 12.54×` & `7.33× / 14.67×` | `6.27× / 12.54×` & `7.34× / 14.68×` | Unchanged |
| Helical drive margin / least roller load | `7.42×` / `2.3 N` | `7.05×` / `2.4 N` | Still `>> 2.5×` |
| `shaft_2020` cut `3lvl / 2lvl` (mm) | `361 / 245` | `301 / 185` | Whole-mm cuts |
| Shifted post `3lvl / 2lvl` / `+Y` top / `+Y` base (mm) | — | `444 / 328` / `480` / `293` | Straight whole-mm `2020` |
| `feeder_plate_halves_mm` (mm) | `[249.5, 395, 6]` & `[250.5, 395, 6]` | `[255.5, 395, 6]` & `[244.5, 395, 6]` | Both `<= 400 × 300 mm` |
| Largest chute half / barrel (mm) | `198.5` / `200.0` | `198.5` / `215.0` | All `<= 220 mm` |
| `viewer.html` / GLBs (`3lvl` / `2lvl`) | `380 KB` / `1.08` / `0.93 MB` | `386 KB` / `1.09` / `0.95 MB` | Single offline WebGL 2 file |

### New clearances `[C]`

| Pair | Clearance (mm) |
|---|---:|
| Shifted post ↔ drum | `11.56` |
| Shifted post ↔ chute | `50.18` |
| Chute ↔ cantilevered `+Y` `top_beam` | `5.86` |
| Plate opening corner ↔ `+X` outer edge | `8.70` |
| `upper_mount` turret ↔ L1 bins | `6.0` |
| `upper_mount` turret ↔ `shelf_1` (`3lvl / 2lvl`) | `51.0 / 57.0` |
| `nema17_pg5` ↔ each `gantry_beam` | `7.0` |
| `nema17_pg5` ↔ `C4_nema17` (across `6 mm` plate) | `6.0` |
| `215 mm` helix barrel ↔ `C3`/`C4` (at `80` & `100 mm` drop) | `6.22` |

## What we decided

| Decision | Who | Record |
|---|---|---|
| Move `(+X, +Y)` post inward to `x = 105.5 mm`, cantilever `+Y` `top_beam` (`480 mm`), rotate chute to `+24°` (`-Y` servos) | Owner + Orchestrator | [`docs/design-couplings.md`](../design-couplings.md) `#2` |
| Invert `nema17_pg5` into the hollow `Ø84 mm` drum core under flat `feeder_plate` to decouple `C4_nema17` in `Z` | Owner + Orchestrator | [`docs/design-couplings.md`](../design-couplings.md) `#9` |
| Keep functional chute width steps, delete drum-side teeth, taper lower outer back wall `15°`, grow helix `200 → 215 mm` | Owner | `cad/src/tinysorter_cad/chute.py`, `mini_helical.py` |

## What we corrected / noted

- **`chute_angle` stayed at `+24°`** (`25°` left only `1.9 mm` under the `+Y` top beam).
- **`flap_1` shortened `~0.25 mm`** so the `124 mm` entry would not raise `feeder_plate` by `1 mm`.
- **Tight margins to print-check in B1:** `0.92 mm` exit-arc margin to the opening edge and `1.2 mm` flat `1×15` beam margin.
- **Lower cheek containment:** sloped cheeks at levels 2 and 3 carry slightly less side wall at upper corners.
- **`PG5` access & heat (deferred to Phase 2):** enclosed inside `upper_mount` flush under `feeder_plate` with `C4_nema17` `6 mm` above it — logged in [`docs/backlog.md`](../backlog.md).
- **Firmware bin-1 angles shifted:** `1.5° / 9° / 12.75°` (from `−14.5° / −7° / −3.25°`).

## What required a human

- Spotting the chute/post clash immediately in the `v0.20` mobile viewer.
- Asking the Axiomatic decoupling question (*"what if we move the aluminum bar?"*) rather than accepting the fixed corner post.
- Distinguishing acceptable functional width steps from pointless drum-side teeth.

## Verification gates (independent G6)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0` in **`0.57 s`** (`ok: true`, incl. `corner_clear`) | Yes |
| `ruff` | `uv --directory cad run ruff check src tests` | `exit=0` in **`0.33 s`** (`0` errors) | Yes |
| Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | **`55 passed, 3 deselected in 11.97s`** (`0` warnings) | Yes |
| Warm default `pytest` | `uv --directory cad run pytest -q` | **`55 passed, 3 deselected in 5.47s`** (`<= 10.0 s` pytest execution time, `0` warnings) | Yes |
| Full release `pytest` | `uv --directory cad run pytest -q -m ""` | **`58 passed in 24.69s`** (`0` warnings) | Yes |
| Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | **`30 passed, 28 deselected in 18.22s`** (`0` warnings) | Yes |
| `report` & `inspect --clashes` | Both presets (`desktop_3lvl`, `desktop_2lvl`) | `report exit=0`; `unexpected: 0` on both presets (only declared `5280 mm³` wiring/plate crossing) | Yes |
| Fresh `no-dev` venv | Temp venv (`build123d>=0.15.0` only): `check-layout`, `diff`, `inspect --bbox`, `build`, `report`, `snap` error check | **`NODEV_V21 c1=0 c2=0 c3=0 c4=0 c5=0 snap_err=1 diffs=0`** (byte-exact parity with `cad/out/`) | Yes |
| Visual review | Inspected `hero_desktop_3lvl.png`, `overview_desktop_3lvl.png`, `detail_chute_desktop_3lvl.png`, `detail_chute_desktop_2lvl.png`, `detail_feeder.png`, plus sectioned `PG5` core `snap` (`17 kB`) | Clean; corner chute, shifted post, inverted `PG5`, and `215 mm` helix all clear | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Kaizen / *Soikufu* suggestions from Opus (pending owner triage)

1. **`diff`:** match `cuts_2020` rows by part and length rather than list index *(Orchestrator rec: **Accept**)*.
2. **`inspect --clearance`:** accept multiple pairs per call to avoid reloading the kernel *(Orchestrator rec: **Accept**)*.
3. **`snap`:** (a) accept group names such as `keepout_servos` *(Orchestrator rec: **Accept**)*; (b) offer multi-view output *(Orchestrator rec: **Park** in `backlog.md` until needed)*.
4. **Maintained feeder optimiser / `sweep`:** pure-Python search tool for `C3`/`C4`/helix poses *(Orchestrator rec: **Park** in `backlog.md` until next concept sweep)*.
5. **`check-layout`:** add barrel-to-`C3`-rim gap and `C3`/`C4` travel *(Orchestrator rec: **Accept**)*.
6. **Speed budget clarification:** state whether `10 s` means `pytest`'s reported execution time or wall-clock command time *(**Accepted & applied** in `AGENTS.md`)*.
7. **Scripted `no-dev` check:** wrap fresh venv verification in one repeatable command *(Orchestrator rec: **Accept**)*.

## What remains open

- Owner review of the live `v0.21` `viewer.html` and triage of the Kaizen suggestions above.
- Physical bench tests **B1–B5** (especially `1×15` / `5×11` drops and `0.92 mm` / `1.2 mm` margins).
- Phase-2 decision for core-mounted `PG5` cooling/bolt access and cantilevered `+Y` beam bracket stiffness.

## Next steps

1. Review `v0.21` in `viewer.html` (and confirm whether to keep `+24°` corner chute + core `PG5` as the new baseline).
2. Triage Kaizen items `#1–#5` and `#7` (optional small tooling brief vs park).

## Brief 2 addendum · Dropped `+Y` cantilever, `127.5 cm²` corner mouth, `Ø68.3 mm` drop & 5 Kaizen upgrades

Date: 2026-12-29. Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (Brief 2).

**Summary.** After the owner spotted on mobile (`1000190917.png`) that Brief 1's cantilevered `+Y` `top_beam` still blocked the corner over unused plywood, Brief 2 dropped the cantilever entirely (`480 → 293 mm`, all 4 posts full height `464 / 348 mm`) and gave the executor real optimization freedom over chute angle, mouth cross-section, and feeder poses (`chute_angle = +26°`, `chute_entry = 126 mm`, chamfered `91 × 150 mm` / `127.5 cm²` corner mouth trimming the dead plywood corner). Straight-down drop under `C4` rose **`Ø57.7 → Ø68.3 mm`** (`> Ø64 mm` chute below!) and exit-arc margin rose **`0.92 → 5.92 mm`** at `+0 cm²` footprint (`500 × 395 mm`) and `+0 mm` height (`776.4 / 660.4 mm`). Brief 2 also shipped **5 accepted Kaizen tooling upgrades** and was paired with the offline interactive [`docs/tools/layout-explorer.html`](../tools/layout-explorer.html) playground (published to GitHub Pages).

### SBCE trade-off table (`v0.21` Brief 1 → Brief 2, `[C]`)

| Metric | `v0.21` Brief 1 | `v0.21` Brief 2 | Delta / note |
|---|---:|---:|---|
| Footprint × height `3lvl / 2lvl` (mm) | `500 × 395 × 776.4 / 660.4` | `500 × 395 × 776.4 / 660.4` | `+0 cm²`, `+0 mm` |
| `+Y` `top_beam` / shifted post `3lvl / 2lvl` (mm) | `480` (cantilever) / `444 / 328` | **`293`** (no cantilever) / **`464 / 348`** | All 4 posts full height |
| Chute angle / shaft entry width (mm) | `+24°` / `124` | **`+26°`** / **`126`** | Maximizes mouth inside `500 × 395` |
| Plate hole (mm, area) | `67 × 120` (`80.4 cm²`) | **`91 × 150` chamfered (`127.5 cm²`)** | **`+59%`**, dead ply corner trimmed |
| Straight-down vertical ball under `C4` | `Ø57.71 mm` | **`Ø68.27 mm`** | **`+10.56 mm`**, clears `Ø64` chute |
| Tightest `C4` exit-arc margin (mm) | `0.92` | **`5.92`** | **`+5.00 mm`** |
| Flat `1×15` beam margin `X / Y` (mm) | `15.20 / 1.20` | **`25.50 / 6.08`** *(clear of `C4`)* | `4.2 mm` in shaft |
| Mouth slopes, outer / sides | none (vertical) | **`53.6° / 69.8°`** | Both `>= 48°` |
| Chute ↔ shifted post (mm) | `50.18` | `37.42` | Still generous |
| `C3 / C4` clockwise travel (deg) | `285° / 204°` | `284° /` **`201°`** | Only `1°` above `200°` floor |
| Barrel ↔ `C3` rim (mm) | `6.22` | `6.11` | `215 mm` / `1.49 L` helix unchanged |
| Upper chute half (mm) | `106 × 130 × 163` | `130.6 × 156.4 × 163.0` | `<= 220 mm` bed |
| Tipping margin `3lvl / 2lvl` (mm) | `162.7 / 165.5` | **`164.2 / 167.1`** | `33.7 / 40.7 N` push |
| Modeled envelope mass `3lvl / 2lvl` (kg) | `10.14 / 9.13` | **`10.05 / 9.04`** | `−0.09 kg` |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `386 KB` / `1.09 / 0.95 MB` | `389 KB` / `1.11 / 0.96 MB` | `psu_cuts == 0` |

### Deviations, caveats & self-audit catches

- **Orchestrator blind spot logged:** Brief 1 over-prescribed the `480 mm` cantilevered `+Y` `top_beam` and G6 missed the wasted plywood corner until the owner caught it on mobile (`1000190917.png`). Recorded in [`docs/agents/methodology.md`](../agents/methodology.md) alongside new **Rule 11 (Give the executor real optimization freedom)**.
- **Pre-existing funnel angle fixed:** Level-1 narrowing under the lip measured `47.2°` in Brief 1; steepened to `48.2°` (`FUNNEL = 1.12`).
- **Tight `C4` travel (`201°`):** only `1°` above the `200°` floor — primary trade-off of the wider corner mouth.
- **Unsupported open-corner plate rim:** no beam runs between the shifted `+Y` post and `(+X, -Y)` post, leaving `8 mm` of `6 mm` birch framing the mouth; chute stiffening is a Phase-2/3 check (`backlog.md`) `[E]`.
- **Thin chute wall watch item:** local **`0.87 mm`** spot at the nose over `flap_2` (below Phase-3 `min_wall >= 1.1 mm`; parked in `backlog.md`).
- **Firmware bin-1 angles shifted again:** **`3.5° / 11° / 14.75°`** (index pulse still `60°`, real `PG5` ratio `5.18:1` `[F]`).
- **No bypass past closed `flap_1`:** side pockets begin behind closed `flap_1` with their own drum-facing wall, and all walls are upright below open `flap_1`'s tip.

### Shipped Kaizen tooling (from Brief 1)

- **Shipped (`5` upgrades + `1` doc clarification):** `#1 diff` matches `cuts_2020` by `(part, mm)`; `#2 inspect --clearance` accepts repeatable pairs; `#3a` group-name matching in `inspect`/`snap`; `#5 check-layout` reports `travel_deg` and `barrel_to_c3_rim_mm` (verified vs CAD); `#6` warm `10 s` budget clarified as `pytest`-reported time; `#7 cad/scripts/check_nodev.py` wraps fresh `build123d`-only venv parity.
- **Parked in [`docs/backlog.md`](../backlog.md):** `#3b` multi-view `snap`, `#4` maintained feeder optimizer (re-raised below as Brief 2 `#1`).

### Independent G6 verification gates

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0` (`0.46 s`), `ok: true` on both presets | Yes |
| `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0` (`0.17 s`), `0` errors | Yes |
| Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `62 passed, 3 deselected in 14.90s`, `0` warnings | Yes |
| Warm default `pytest` | `uv --directory cad run pytest -q` | **`62 passed, 3 deselected in 7.21s`**, `0` warnings | Yes |
| Full release `pytest` | `uv --directory cad run pytest -q -m ""` | `65 passed in 15.28s`, `0` warnings | Yes |
| Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 32 deselected in 12.95s`, `0` warnings | Yes |
| `report` & `inspect` | `report`, `--clashes` (both presets), repeatable `--clearance` | `unexpected: 0` (only declared `5280 mm³` wiring/plate crossing); `post↔drum 11.56`, `post↔chute 37.42`, `plate↔chute 0.0 mm` | Yes |
| Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0` (`56.2 s`), `index.html`, `viewer.html`, both GLBs byte-identical | Yes |
| Visual review | `hero_desktop_3lvl.png`, `overview_desktop_3lvl.png`, `detail_chute_desktop_3lvl.png`, `detail_chute_desktop_2lvl.png`, `detail_feeder.png`, corner `snap` (`28 kB`) | Clean; zero cantilever, chamfered corner mouth, `Ø68.3` ball & `1×15` beam clear | Yes |

### Kaizen / *Soikufu* suggestions from Opus Brief 2 (orchestrator recommendations)

1. **`tinysorter-cad search` (pure-Python layout optimizer):** Opus wrote a throwaway search script twice now → **Accept** on next geometry pass (parked in `backlog.md` pending owner confirmation).
2. **Slack column in `check-layout`:** print distance to each limit so tight margins like `201°` `C4` travel stand out immediately → **Accept** (tiny pure-Python edit, high ROI).
3. **Warn on slow exact distances in `inspect --clearance`:** barrel measurement takes `~1.5 s`/preset vs instant cylinders → **Reject / low ROI** (`1.5 s` is fine for an on-demand CLI check; not worth complicating `analysis.py`).
4. **Chute thinnest-wall watch line in `report`:** track the `0.87 mm` nose spot → **Park for Phase 3** (`min_wall >= 1.1 mm` is deferred out of Phase 1 and already tracked in `backlog.md`).
