# Devlog 019 · CAD v0.19 angled `+8°` chute, `100%` clean C4 drop, `6 mm` clamped shelves, press-fit clips and sealed `flap_1`

Date: 2026-12-29. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 *(Brief 1: `+8°` chute, `100%` clean C4 drop, `Ø148 × 200 mm @ 30°` mini-helical, `6 mm` shelves + `M5` hubs, `bin_clip`s, electronics safety & base cleanup; Brief 2: sealed near-hinged `flap_1`, widened `120 × 74 mm` shaft for flat `0°` `1×15` beam drop, unified 2-piece bolted shell on both presets & guardrails)*.

**Summary.** CAD `v0.19` promotes **`desktop_3lvl`** (`511.5 × 395.0 × 776.4 mm`, `156.9 L`, `36` bins, `13.02 kg`, `14` DXFs) to the default preset alongside **`desktop_2lvl`** (`511.5 × 395.0 × 660.4 mm`, `133.4 L`, `24` bins, `11.74 kg`, `11` DXFs). It resolves every structural, feeding, and safety flaw caught during the `v0.18` review: `100%` of `C4`'s real `44°` exit arc now drops cleanly into a `+8°` straight-back `120 × 74 mm` chute, `1×15` beams drop flat (`0°` tilt), both near-hinged flaps seal their windows shut (`flap_1` terminates `2.26 mm` beneath `feeder_plate`), all birch shelves move to `6 mm` clamped on `Ø116 mm` printed hubs (zero `3 mm` birch left anywhere), bin floors are smooth with press-fit `bin_clip` stops, the redundant `+X` base bar is gone, and electronics are secured without zip ties on the PSU (`psu_cuts == 0`). All release gates pass cleanly (`warm 9.29 s`, `0` warnings); nothing has been physically built yet (`G7` pending).

## What we did

1. **Brief 1 — Macro fixes, `6 mm` shelves, clips, electronics safety & base cleanup (commit `8631a1b`).**
   - Flipped `chute_angle` to **`+8.0°`** (after Claude Opus 5.6 caught pre-edit that `-20°` blocked a `200–210 mm @ 30°` barrel by `40.5–51.8 mm`), freeing the `-Y` deck for a **`Ø148 × 200 mm @ 30°`** (`79T`/`20T` module-2 involute, `1.27 L` to lip) `mini_helical` with `+15 mm` clearance and all `4` cradle bolts inside `feeder_plate_right`.
   - Modeled `C4`'s true `44°` stator exit notch (`channels.py`), re-clocked `C4` to `exit_local = -25°` (`(143, +53)` chute-local), and moved `frame.opening()` inside the clear shaft so `100%` of the drop arc misses `sill_1` and Bin 1.
   - Upgraded all drum shelves from hanging `3 mm` birch to **`6 mm` birch** supported underneath by `r = 58 mm` printed `shelf_hub` flanges (integrated on `bottom_journal`), `6 × M5 × 20` bolts, and top `shelf_clamp_ring`s — eliminating `3 mm` birch completely from the machine.
   - Replaced glued bin floor ribs with smooth bin floors and press-fit PETG `bin_clip` stops (`clip_fit = 0.05 mm`).
   - Deleted the redundant `+X` lower `2020` cross-beam, `2` corner brackets, and `4` M5 screws.
   - Added a `4`-board birch PSU cradle (zero zip ties, `psu_cuts == 0`), printed `switch_guard` and `buck_clip`, Neutrik D-type panel-mount `USB-C` feedthrough, `hood_visor` over Level 1, `WIRE_SLOT` (`20 × 44 mm`) outside the drum, and removed all countersinks from birch.
   - Added `10` automated `v0.19` guardrail tests and disk-cached per-shape `analysis.py` measurements keyed on geometry sources + `analysis.py` + kernel versions to keep warm `pytest <= 10 s`.
2. **Brief 2 — Sealed near-hinged `flap_1`, `120 × 74 mm` chute & unified 2-piece shell.**
   - Unified `hinge(level)` in `params.py` so `flap_1` hinges at the near wall (`x_local = 204.2 mm`, identical to `flap_2`), standing vertically when closed to physically seal the Level 1 window shut (`2.26 mm` under `feeder_plate`), eliminating the outer back-wall cutout, and unifying `LINKAGE[1] == LINKAGE[2] == (30.0, 90.0, 1)`.
   - Moved `frame.opening()` near edge to `opening_inset = 7.0 mm` (`x_local = 206.0 mm`) so `feeder_plate` overhangs and shields closed `flap_1`'s top edge, widened `chute_entry` to **`120.0 mm`** (`116.0 mm` Y opening), and deepened the straight-back shaft to **`chute_depth = 74.0 mm`** (`120 × 74 → 70 × 74 → 50 × 74 mm`). A `1×15` Technic beam (`119.2 × 8.0 × 7.4 mm`) exiting `C4` tangentially drops flat (`0°` tilt) with `+9.4 mm` X and `+4.6 mm` Y spare `[C]`; vertical ball clearance under `C4`'s finned rotor increases from `Ø47.9 → Ø51.6 mm` `[C]`.
   - Split the chute shell cleanly into `chute_top` + `chute_lower` (`4 × M3 × 16`) on **both** `desktop_3lvl` and `desktop_2lvl`, adding a `40 mm` outer-wall print-foot skirt on `2lvl` so the ramp edge never starts in mid-air, and restored `HEIGHTS[2]` Level 1 front rim to `39.0 mm`.
   - Chamfered the `-Y` outer corner of the top flange at `45°` (`FLANGE_CORNER = 66.0 mm`) to stay strictly within `X <= 512 mm` (`max.X <= 282.5 mm`) with `0 mm²` overhang.
   - Added `test_closed_flap_1_seals_level_1_and_passes_1x15_beam` and `test_lower_shell_stands_on_its_outer_wall`, simplified `ball_path` to one unobstructed vertical drop line (`x_drop = 240.1 mm`), and updated `cad/README.md`.
3. **Orchestrator G6 `bom.py` regex fix & documentation closeout.**
   - Tightened `PACKS`, `FURTHER`, and `EXTRA["c_glue"]` regexes in `cad/src/tinysorter_cad/bom.py` (`bin_.* → bin_.*cardboard` and `birch_6mm_\d → birch_6mm_\d+`) with regression assertions in `test_bom_counts_the_machine`, rebuilding `cad/out/` (`desktop_3lvl` pack total `450.21 → 445.61 €`; `desktop_2lvl` `416.00 → 412.40 €` `[E]`).
   - Published `docs/images/tinysorter-v019.png`, updated `README.md`, appended `3D-diagonal (ext)` routing + Technic frame V2 STL matrix (`§8`) to [document 05](../research/05-desktop-compact-feasibility-and-review-findings.md), and recorded planned phase-gated methodology v2 in [methodology.md](../agents/methodology.md).

## What we measured

### Machine metrics (`tinysorter-cad report`) `[C]`

| Metric | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---:|---:|
| Envelope `X × Y × Z` (mm) | `511.5 × 395.0 × 776.4` (`156.9 L`) | `511.5 × 395.0 × 660.4` (`133.4 L`) |
| Frame `X × Y` (mm) | `500.0 × 395.0` | `500.0 × 395.0` |
| `under_plate` / `feeder_plate_top` (mm) | `474.0` / `480.0` | `358.0` / `364.0` |
| Loading lip / `C3` lamp top (mm) | `650.0` / `768.0` | `534.0` / `652.0` |
| Whole-mm `2020` cut lengths (mm) | `355 × 5, 361 × 1, 460 × 4, 464 × 4` (`5.832 m`) | `245 × 1, 348 × 4, 355 × 5, 460 × 4` (`5.252 m`) |
| Solids / pieces / fasteners (`report()`) / modules | `706` / `663` / `445` / `21` | `579` / `545` / `373` / `17` |
| Printed parts / mass (`0 mm²` overhang) | `60` / `1.34 kg` (`985 g` PLA + `358 g` PETG) | `42` / `1.12 kg` (`845 g` PLA + `272 g` PETG) |
| Chute `chute_top` / `chute_lower` height (mm) | `163.0` / `198.5` | `169.0` / `58.5` |
| Largest print (mm, `≤ 220 × 220`) | `helical_barrel` `162.0 × 162.0 × 200.0` | `helical_barrel` `162.0 × 162.0 × 200.0` |
| DXF files (`≤ 400 × 300 mm`) | `14` (`10 × 6 mm` birch + `3` cardboard + cal.) | `11` (`8 × 6 mm` birch + `2` cardboard + cal.) |
| Mass empty / drum / drum loaded (kg) | `13.02` / `2.48` / `5.24` | `11.74` / `1.72` / `4.00` |
| Bin usable volume @ `25°` heap (L) | `L1: 0.44`, `L2: 0.30`, `L3: 0.22` | `L1: 0.50`, `L2: 0.30` |
| `C4` vertical drop / chute ball (wide / low) | `Ø51.6` / `Ø64` / `Ø40 mm` | `Ø51.6` / `Ø64` / `Ø40 mm` |
| Closed `flap_1` below `feeder_plate` (mm) | `2.26` | `2.26` |
| `beam_1x15_spare` / `drive_under_c3` / `psu_cuts` | `18.65 mm` / `20.0 mm` / `0` | `18.65 mm` / `20.0 mm` / `0` |
| Drum `PG5` margin (`180°` / `3 s`, run / hold) | `6.23×` / `12.45×` (`498.2:1` inertia) | `7.30×` / `14.59×` (`396.9:1` inertia) |
| Mini-helical margin / ratio / contact ratio | `7.43×` / `3.95` / `1.69` | `7.43×` / `3.95` / `1.69` |
| Travel `C3` / `C4` (deg) | `294°` / `213°` | `294°` / `213°` |
| Tipping margin (mm) / push (N) | `182.7` / `48.6` | `178.7` / `56.5` |

### BOM totals (`bom.json`, `[E]`, EUR incl. VAT; PSU never on any cut list)

| Line | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---:|---:|
| Used exact | `442.45 €` | `406.15 €` |
| Order (with spares & packs) | `458.21 €` | `424.00 €` |
| Packs and kits *(post-G6 regex fix)* | **`445.61 €`** | **`412.40 €`** |
| Further cuts (reused cardboard + drawer consumables) | `428.11 €` | `398.10 €` |
| Adult bench prototype *(no guard, never in classroom)* | `403.11 €` | `373.10 €` |

*(Headline build-cost totals remain intentionally omitted from `README.md` until physical build quotes and shipping are measured `[M]`.)*

### Firmware & hardware notes for downstream build

- **Index pulse moved from `90°` to `60°`** (`flag` passes the optical slot once per turn at `60°` only).
- **Per-level bin 1 angles:** **`−14.5°` / `−7°` / `−3.25°`** (`chute_angle − bin_angle / 2` for `8 / 12 / 16` bins).
- **Planetary gearbox ratio:** StepperOnline `17HS15-1684S-PG5` is **`5.18:1`** (set steps/rev from the datasheet, not `5.0`) `[F]`.
- **Named ligament exception:** `usb_c_panel` (`Neutrik` D-type standard: `Ø24 mm` hole + `19 × 24 mm` diagonal M3 screws) leaves a `1.71 mm` ligament (documented exception to the `2.0 mm` wood rule).
- **Known limits:** `C4`'s finned rotor bounds straight-down drops to **`~Ø51.6 mm`** (`Ø64 mm` applies to the chute below `C4`); chute shells, sills, and flaps intentionally taper to `~0.52–0.86 mm` knife edges at tips/nut-pocket mouths so pieces cannot rest on them.

## What we decided

| Decision | Who | ADR |
|---|---|---|
| Promote `desktop_3lvl` to default preset, keep `desktop_2lvl` | Owner | [ADR 0003](../adr/0003-desktop-compact-architecture.md) |
| Chute angle `+8°` (reject `-20°` and `45°`) | Orchestrator + Opus sweep | [Document 05](../research/05-desktop-compact-feasibility-and-review-findings.md) |
| `6 mm` birch shelves + underneath `r = 58 mm` hubs + `6 × M5 × 20` + top clamp rings | Owner + Orchestrator | [Document 05](../research/05-desktop-compact-feasibility-and-review-findings.md) |
| Near-hinged sealed `flap_1` + `120 × 74 mm` entry + 2-piece bolted shell on both presets | Owner + Orchestrator | [Document 05](../research/05-desktop-compact-feasibility-and-review-findings.md) |
| Keep `v0.19` intact as full reference baseline; adopt phase-gated methodology v2 from `v0.20+` | Owner + Orchestrator | [Methodology](../agents/methodology.md) |

## What we corrected

| Starting assumption | What verification showed | Caught by |
|---|---|---|
| `-20°` chute leaves room for a `200–210 mm @ 30°` helical barrel | 3D tilted projection overhangs the plate by `40.5–51.8 mm`; flipped to `+8°` | Claude Opus 5.6 (pre-edit, Brief 1) |
| `self_interferences` in `v0.18` checked intra-group clashes | `_candidate_pairs` saw `nb = 0` and returned `[]` (`v0.18` re-verified clean after fix) | Claude Opus 5.6 (Brief 1) |
| `2lvl` `chute_lower` printed cleanly on its outer wall | Split cut through the L2 ramp, leaving only two `5 × 18 mm` tabs; fixed with full-width flange + `40 mm` print-foot skirt | Claude Opus 5.6 (Brief 2) |
| `StaticSet.check_rotation` reported real drum clashes cleanly | Overwritten loop variable raised `TypeError` instead of returning hits | Claude Opus 5.6 (Brief 2) |
| `2lvl` posts at `347 mm` | Actual whole-mm cut is `348 mm` (`358 − 10`) | Claude Opus 5.6 (Brief 2) |
| `bom.py` `PACKS` / `FURTHER` / `c_glue` regexes matched only intended rows | `bin_.*` matched `bin_clip` (`9` vs `5` cardboard packs on `3lvl`, `6` vs `3` on `2lvl`) and `birch_6mm_\d` dropped `birch_6mm_10` | Orchestrator G6 audit |

## What required a human

- Visual viewer audit of `v0.18` exposing the `C4`-to-chute drop bug, `3 mm` hanging-shelf prying risk, redundant `+X` base cross-bar, blocked zip-tie slots, open Level 1 window, and flat `1×15` beam entry.
- Requesting the `5×11` / `7×11` Technic frame STL check, standing `docs/research/` archival rule, and direct engineering pushback rule in `AGENTS.md`.
- Formulating the phase-gated CAD methodology v2 reflections (explicit Phase 1–4 gates, deferred-ideas backlog, off-model systemic impact checklist, 2-tier invariant vs `HC` tests, and faster executor feedback) for `v0.20+`.

## Verification gates

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| G1 · Cold | `uv --directory cad run pytest -q --cache-clear` | `111 passed, 1 deselected in 39.84s` (`0` warnings) | Yes |
| G2 · Warm default | `uv --directory cad run pytest -q` | **`111 passed, 1 deselected in 9.29s`** (`≤ 10.0 s`, `0` warnings) | Yes |
| G3 · Full release | `uv --directory cad run pytest -q -m ""` | `112 passed in 62.76s` (`0` warnings, incl. Node viewer check & BOM/SVG checks) | Yes |
| G4 · Pure OCCT | `uv --directory cad run pytest -q --exact -k "overlap or ... or seals_level_1"` | `33 passed, 79 deselected in 39.03s` (`0` warnings) | Yes |
| G5 · Report & no-dev | `tinysorter-cad report` + fresh no-dev venv build *(Brief 2 pre-G6-regex; `bom.py` untouched in deps)* | Clean `report()` (`psu_cuts: 0`, `0 mm²` overhang), runtime deps strictly `["build123d>=0.15.0"]` | Yes |
| G6 · Visual & leak | Inspected `detail_chute_desktop_3lvl.png`, `detail_chute_desktop_2lvl.png`, `hero_desktop_3lvl.png`, `overview_desktop_3lvl.png`, `detail_feeder.png`, `detail_electronics.png`, `detail_drive_desktop_3lvl.png`; zero stale `3 mm` DXFs; zero local paths/private leaks | Clean | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## What remains open

- Physical bench tests **B1–B5** (`1×15` & `5×11` through unmodified V2 `C3 → C4` at `80/100 mm`, `mini_helical` metering, cardboard bin bounce & mikado capacity, `1080p`/`2K` vs `4K` camera on `C4`, `PG5` indexing & backlash).
- Deciding `v0.20` direction: open a clean Phase-1 conceptual sandbox to test minimal alternative architectures vs continue refining `v0.19` in Phases 2–3.

## Next steps

1. Human review of live `v0.19` GitHub Pages viewer, BOM, DXFs, and renders.
2. Explicitly choose Phase 1 (multi-concept minimal exploration) vs Phase 2/3 refinement for `v0.20`.
3. Cut `calibration_6mm.dxf` and start physical bench tests **B1–B5**.
