# Methodology: physical engineering with AI agents

Living document. Last updated 2027-01-01. CAD v0.31 closes Brief 2B. Physical validation is pending.

[Devlog 031](../devlog/031-bench-exports.md) records the export audit. Verify emitted STL edges and DXF layers, dimensions and contour closure against the preset manifest. On Windows run the runtime-only checks serially to limit peak memory across OCCT processes.

[Devlog 030](../devlog/030-split-chute.md) records the release checks. For split parts, test printability on individual solids and flow continuity on their assembled union. Check bond lands and travel limits separately.

`tinysorter` is both a machine and an experiment. We want to find out **how far multiple AI agents can get designing a physical object and where a human is still indispensable**. We therefore record what worked, what had to be corrected, and what an agent cannot do.

Ground rule: a claim does not hold because it sounds convincing. It has to survive verification, and the final check is always physical.

## Roles

| Role | Who, in Sessions 1 & 2 | Does | Does not |
|---|---|---|---|
| Owner | Human | Pitches ideas, sets scope, exports CAD, buys, prints, builds and tests | Delegate safety or spending decisions |
| Orchestrator | Orchestrator (Neon) | Turns ideas into bounded briefs, audits outputs and publishes *(plus authorized direct translation handoff at end of Session 2)* | Publish unaudited work or silently swap delegate models |
| Executor | Claude Opus 5.6 (`v0.1–v0.25`); Astra 6.3 / `gpt-6.3-astra` (`v0.26+`, default `medium` effort) | Reads files, calculates, drafts and commits locally | Publish, modify reference material or spawn sub-agents |

Separating orchestrator and executor is deliberate: the agent checking the work is not the one who produced it.

## How a session runs

1. The owner states a goal or sketches an idea.
2. The orchestrator writes the brief: inputs, constraints, deliverables and verification checks.
3. The executor works on local copies and tags every claim with its evidence level.
4. The executor self-checks and reports errors, open doubts and disagreements with the brief.
5. The orchestrator audits a sample (plus automated hygiene/link checks) and publishes or sends back.
6. The owner decides. Decisions enter an [ADR](../adr/0002-inverted-drum-architecture.md) and events enter the [devlog](../devlog/002-inverted-drum-concept-and-redesign.md).

## Evidence tags

| Tag | Meaning | Requirement |
|---|---|---|
| `[F]` | Read in a file or on a page | Link, commit-pinned for code |
| `[C]` | Calculated from those inputs | Reproducible method |
| `[E]` | Engineering estimate | Assumptions written down |

Once physical tests exist we will add `[M]` (measured on a prototype), which overrides all three.

## Verification gates

| Gate | What is checked | How | Session 1 | Session 2 | Session 3 (CAD v0.1–v0.8) |
|---|---|---|---|---|---|
| G1 · Sources | Every claim has a tag and origin | Re-read original citations behind decisions | Passed (caveat: search-snippet shop prices) | Passed (same caveat) | Passed (caveat: scaled GT2 rating, 2020 `I`, unsimulated creep, `[E]` BOM prices) |
| G2 · Calculation | Method reproduces a known value | Rebuild V2 cost inside published range; verify CAD drops, Studio count, `report()` | Passed | Passed (V2 942 USD, Session 1 601 USD, 7,200 Studio pieces, 226 vendor URLs, 2,565 commits) | Passed (`tinysorter-cad report`/`bom`, 220 `pytest` checks, 0 warnings, buckling, exact belt length) |
| G3 · Disagreements | The brief itself is challenged | Log every place files contradict the brief | Passed: 9 corrections | Passed: 8+ corrections | Passed (GT2 margin; 22° slant; 2 mm recess; pull-type off-axis tensioner + `tensioner_slide`) |
| G4 · Hygiene | Zero local paths, usernames, private files or broken links | Automated regex + link/anchor script before commit | Passed | Passed | Passed |
| G5 · Reference intact | Third-party material untouched and gitignored | Repo `git status --short` and file counts | Passed | Passed | Passed (6 repos clean; `private/` & `step/` untouched) |
| G6 · Audit | Independent review before publishing | Orchestrator audit + automated checks | Passed (2 fixes before push) | Passed (vendor/commit/privacy/link audit + 3 fixes before push) | Passed (`pytest` re-run independently, leak scan, 4 PNGs reviewed) |
| G7 · Physical test | Paper matches reality | [P1–P14](../research/02-design-principles-and-cost-impact.md#9-tests-before-cad), [D1–D8](../research/03-inverted-drum-architecture-and-cost.md#15-mechanical-tests), [T1–T6](../research/03-inverted-drum-architecture-and-cost.md#verdict-and-tests) | Pending | Pending | Pending |

## Session 1: what we observed

### What went right

- **The orchestrator caught a motor-count error before CAD.** Trommel, C2, C3, C4 and chute need five motors, while the SKR Pico drives four.
- **The executor found an unrequested software bug.** Without doors, V2 drops every discarded piece into the last bin used.
- **Comparing dual STEP exports paid off.** It revealed why `01_c_channel.step` was only 133 KB: stator and rotors were hidden.
- **Checking a real set flipped a decision.** SPIKE Prime showed 12 large bins beat 18 small ones.

### Corrections to the brief

| Starting assumption | What verification showed |
|---|---|
| `FAN0` can drive the lamps | Firmware turns it on every boot; use HB instead |
| SKR Pico lacks DIAG signals | Present via jumpers sharing endstop pins |
| One license covers everything | Only 2 of 6 repos declare a license |
| FLL is a stable long-term audience | 2026–2027 is the final season in its current form |
| Leave C-channel untouched and fit 220 mm beds | Stator is 240 mm |
| A 1080p webcam replaces the 4K module cheaply | Branded units cost 70–85 USD vs 89 USD 4K |
| External PSU is a cost saver | Saves ~10 USD; justified by safety |
| Two layers require two actuators | One suffices: lower layer always diverts |
| Lowering loading height is critical | 1-layer V2 already loads at 1.13 m |

### Executor errors (caught pre-commit)

| Error | How caught | Rule going forward |
|---|---|---|
| Counting only STEP instances "hid" loose bodies | Counting solids too | Verify what unit is counted |
| Per-idea savings double-counted removed parts | Re-totaling each tier from scratch | Recompute totals per variant |
| Inverted transform misplaced CAD parts | Drops failed to measure 80 mm | Sanity-check against a known dimension |
| Calling unmeasured values "confirmed" (502 mm height) | Measured CAD body: 512 mm | Never write "confirmed" unmeasured |
| Three mistyped counts (8 vs 9, 67 vs 69, 2,755 vs 2,638) | Re-reading sources | Re-check every count pre-commit |
| Missing V2's manual Windows launch docs | Re-reading sources | Search for counter-evidence before claiming absence |
| Shell stayed inside a reference folder twice (read-only) | Checking cwd | Return to repo root on every command |

### Orchestrator G6 audit catches

| Finding | Evidence | Fix applied |
|---|---|---|
| Tier A filament cost (≈ 2.9 kg) listed as 75 USD > tier B (≈ 3.8 kg) at 72 USD | Column check in doc 02 §7 | Fixed tier A to 3 spools = 54 USD (`601 USD` / `647 EUR`; prudent `731 USD` / `784 EUR`) across README, doc 02, ADR 0001 and devlog 001 |
| Issue `#1137` presented as open without mentioning generator fix | `foldable-bin-generator` commit `6b52c71` (2026-10-28) | Clarified in doc 01 that the guide still warns, though the STEP was re-exported |

*Extra G6 observation:* `sorter_interface_firmware.cpp` already implements `SET_DIAG_PIN`, easing future StallGuard activation on SKR Pico.

### Limits: what required a human

| Task | Why an agent wasn't enough |
|---|---|
| Downloading Onshape documents | API ToS forbids automated extraction from public documents |
| Picking audience and 7 principles | Value judgment, not math |
| Testing fit, slip, jams and bounce | Friction isn't reliably simulated; V2 saw small prototypes mislead |
| Judging classroom noise | Must be heard |
| Buying, printing, cutting and assembling | Physical hands, money and time |
| Safety sign-off for minors | Human accountability |

## Session 2: what we observed

### The main lesson

> **Agents optimized *inside* V2's paradigm by shrinking to one layer. The human broke the paradigm with a one-page sketch: inverting kinematics unlocked multiple levels *and* zero moving parts on moving parts at the same time.**

Session 1 never questioned whether the chute had to spin, treating "multiple levels" and "zero moving-on-moving" as a zero-sum trade. The math was solid—it just answered the wrong question.

Rules adopted:

- Before picking between two competing principles, identify the hidden assumption forcing the conflict ("bins stay fixed").
- Add an explicit assumption-inversion prompt to architecture briefs (what spins vs stays fixed, rises vs falls, sits inside vs outside).
- Start from a sketch—one page carried more insight than a requirements list.

### What went right

- **Human skepticism caught real cost inflation.** 30% of Session 1's 601 USD was pack leftovers, plus VAT and pipe-price mistakes—and V2's catalog turned out to be 66.4% Amazon links (`150 / 226`), inflating benchmarks far above direct EU/global suppliers.
- **Private team designs were protected before commit.** Unignored design files were caught prior to `git add`, moved into gitignored `/private/`, and analyzed under strict k-anonymity (`≥3 designs AND ≥5 pieces`) in document 04.
- **Math backed the sketch and caught subtle geometry traps.** The top gantry beam cuts shaft deflection 16×; document 04 caught both the `30°` bin mouth vs `96 mm` chute clash and the `Light Bluish Gray` ΔE 2.4 contrast risk.
- **Cost per bin flipped the comparison.** Tier A looked cheapest overall yet cost 50 USD/bin vs 35 USD/bin for 54-bin V2.
- **Direct file/git checks beat web search.** Reading `CONTRIBUTING.md`, `MIT-COMMONS-CLAUSE.txt` and `git log --no-merges` confirmed `Basically Technologies LLC` verbatim (avoiding confusion with an unrelated domain `basicallytechnologies.com`) and measured 2,565 community-plus-founder commits.

### Operational resilience: rate-limit handoff

Midway through translating the repository to English, Claude Opus 5.6 hit its 5-hour Claude API limit with 4 of 12 files already translated on disk (`.gitignore`, `ATTRIBUTION.md`, `01`, `02`). Following the orchestration policy, the orchestrator **did not silently switch to another model or CLI**—it reported the exact disk state and waited. Only after the owner explicitly authorized direct completion did the orchestrator finish the remaining 8 files and run full G4/G5/G6 verification.

### Corrections to the brief

| Starting assumption | What verification showed |
|---|---|
| Stage all changes directly | Private team files existed unignored at root; moved to `/private/` |
| Small BrickLink shops are a natural audience | V2 licenses forbid earning money without commercial permission from Basically Technologies LLC |
| Long beams fail to fit the groove and slide back | True for frames/wide plates; 1D beams climb crosswise and rubber climbs at 30° |
| Bottom level allows oversize parts | C-channels cap automatic feeding at 80 mm |
| Still tabletop-sized with 4+1 and C1 | Mouth reaches 1.31 m (`1.17 m` on `3+1`) |
| Single-plane portal frame suffices | Four supports required under ~6 kg feeder |
| WRO mandates LEGO | International RoboMission allows any material since 2025 |
| Four small levels drawn | Five slots appear beside four flaps (resolved by owner to `3+1`) |

### Session 1 errors discovered later

| Error | New guard |
|---|---|
| 19 USD VAT slipped into tax-free USD column | Single conversion formula across all lines |
| 41.90 EUR pipe vs 15.70 EUR equivalent | Gather ≥2 quotes for any major new purchase |
| Total cost reported without cost per bin | Always divide cost by delivered capability |
| 100 mm helix pitch checked only valid parts | Also test parts that must fail |

### Executor errors (caught pre-commit)

| Error | How caught | Rule going forward |
|---|---|---|
| Initial V2 rebuild hit 979 USD instead of 942 USD | Checked against Session 1 baseline | Reproduce a known baseline before computing new variants |
| Three hand-computed values off (overturning torque 5.3 vs 4.4 N·m) | Re-ran with a script | Every figure needs a reproducible script |
| Claimed only V2's board runs firmware unchanged | Code kept a dual SKR Pico profile | Search counter-evidence before using "only" |
| Said three cables flex during rotation (only one flexes) | Re-read Session 1 audit | Quote source, never memory |
| Tagged search-snippet friction as `[F]` | Label audit | Audit tags one by one pre-commit |
| Proposed a wiper without noting it blocks tall valid parts | Self-review | State every trade-off |
| Unscoped comparison ("Session 1 costs more per bin") | Compared vs all four V2 variants | Always name both sides of a comparison |

### Orchestrator G6 audit catches (Session 2)

| Finding | Evidence | Fix applied |
|---|---|---|
| V2 vendor URL count differed slightly from chat rough note (136 vs 150 Amazon URLs) | Direct parse of `catalog.generated.json` (`226` non-Basically URLs: `73` `.com`, `68` `.de`, `7` `amzn.to`, `1` `.fr`, `1` `.au` = **150 Amazon**, 66.4%) | Published exact verified counts in doc 03 §12 and devlog 002 |
| `sorter-v2` commit count refined | `git log --no-merges --format=%an`: **2,565** non-merge commits (Spencer Hubert 1,591, balloon + basically-balloon 490, Marc Neuhaus 328) | Logged exact verified counts in devlog 002 |
| Earlier `02` callout cited stale `662 USD` 4+1 figure | Cross-check against doc 03 (`3+1` + NEMA 23 ≈ 640–650 USD catalog, ~310–350 EUR smart EU) | Updated doc 02 Session 2 callout to stay aligned |

### Limits: what required a human

| Task | Why an agent wasn't enough |
|---|---|
| Inverting the kinematics | No agent questioned the rotating-chute premise |
| Questioning prices & Amazon sourcing | Agents checked sums, not whether the store made sense |
| Choosing `3+1`, shaft style, NEMA 23, audience & privacy boundary | Product judgment, values and trust |
| Reading ambiguous sketch details | Mast and fifth compartment had two readings |
| Authorizing cross-role fallback after API rate limit | Orchestration governance |

## Session 3: parametric CAD (v0.1 to v0.3)

*(Extended through `v0.4` in [Devlog 004](../devlog/004-cad-v04-manufacturable-detail.md), `v0.5` in [Devlog 005](../devlog/005-cad-v05-two-plus-one-and-split-chute.md), `v0.6` in [Devlog 006](../devlog/006-cad-v06-hub-dxf-and-belt-tensioner.md), `v0.7` in [Devlog 007](../devlog/007-cad-v07-fasteners-fillets-and-bom.md), and `v0.8` in [Devlog 008](../devlog/008-cad-v08-five-feeder-comparison.md); metrics below cover `v0.1–v0.8`.)*

### The four-layer CAD feedback loop

Rather than trusting a script exit code or a pretty render alone, every CAD change had to pass four independent layers ([Devlog 003](../devlog/003-parametric-cad-v01-to-v03.md)):

1. **Exact B-rep geometry (`pytest`)** — solid-to-solid interference over drum angles and flap positions, clearances, export round trips, and `Ø48` / `Ø80 mm` solid-sphere sweeps with positive controls proving blocked paths fail.
2. **Solid-measured physics (`tinysorter-cad report`)** — mass, inertia, motor, belt, friction-drive and tipping margins read straight from the modeled solids.
3. **Visual review of rendered PNG sheets** — inspecting all four sheets after every final edit.
4. **Interactive human review** — offline WebGL 2 `viewer.html` with CATIA V5 navigation, orthographic default, and an expandable specification tree.

### What went right

- **Visual inspection saved a real geometry bug.** In `v0.3`, all 91 automated tests passed while the curved flank of the helical discharge guide was missing. Only opening the rendered PNG revealed it; rebuilding it immediately paired with a regression test.
- **Positive controls kept tests honest.** Deliberately blocked paths confirmed that interference and sphere-passability checks fail when expected.
- **Human DFM review caught subtle real-world traps.** Reviewing `v0.3` renders flagged favorable-only bin CoG math, `30°` lip friction risk, 24 un-keyed glued deck cleats prone to tolerance drift, mixed-material tree nodes (`top_plate`), an awkward shaft-end magnet plug, thin-panel flap-gap wedging, and missing motor tensioning slots—all queued cleanly into `v0.4`.
- **Standing auto-commit workflow.** At the owner's request, every executor CAD milestone that passes G6 is now committed and pushed automatically so the public git history faithfully preserves iterative engineering (including caught errors).
- **No-threads CAD convention.** Owner established the explicit rule to never model helical threads on screws, nuts, or heat-set inserts—use nominal smooth cylinders and hex prisms only.

- **No-threads & single-material leaf enforcement.** In `v0.4` ([Devlog 004](../devlog/004-cad-v04-manufacturable-detail.md)), owner conventions became automated `pytest` guards: `test_fasteners_have_no_helical_threads` (smooth nominal cylinders/cones/hex prisms across `>100` fasteners) and `test_no_mixed_material_leaf_nodes` (single-material leaves across CAD, GLB, STEP AP242, and `viewer.html`).
- **Per-subassembly caching & AABB pre-filtering (`2e2d731`).** Separating `_drive`, `_drum`, and `_chute` caches from `cfg.feeder` and adding AABB pre-checks dropped `pytest` from `650.44 s` (`703 s` prior) to `556.57 s` across 5 presets while eliminating the two former `>100 s` fastener/grate hotspots.
- **Zero-shear cartridges, geared hoop & support-free FDM (`v0.9`).** Retired the three shear-gap feeders (`step_feeder`, `paddle_wheel`, `cleated_belt`), replaced the `420 mm` rolled tube with `280 mm` `short_stave_helical` and `short_rolled_helical` cartridges on a `6 mm` birch `84T` geared hoop + `20T` PETG pinion (`m = 2.5`), redesigned all 16 printed kinds to `0 mm²` overhang (enforced by `test_printed_parts_need_no_supports`, adding a `3 mm` birch `motor_shim`), and integrated EU pack/kit totals in `bom.py`/`bom.html`.
- **Pure-Python BOM thumbnails & 3D viewer `?focus=` links (`v0.10`).** Added `thumbs.py` (zero new runtime dependencies; runs in `--no-dev` CI) producing shaded isolated part / 2D DXF layout SVGs and shared ghosted-machine locator overlays for every row of `bom.html` (`1.25 MB` raw / `263 KB` gzipped), plus a zoom modal deep-linking into `viewer.html?variant=...&focus=...` to highlight all matching instances simultaneously (`207 passed, 0 warnings`).
- **All-birch shingle staves (A vs B), `6 mm` stands, swap sub-plate & drill template (`v0.11`).** Replaced acrylic staves and `8× stave_lug`s with all-birch `3 mm` staves, downward-shingled `25°` baffles + `12` `baffle_riser`s, and a `22.5°` twist-lock bayonet `cartridge_flange` across Option A (`short_stave_fixed`) and Option B (`short_stave_removable`, dual octagonal rings + removable back cap). Upgraded C2/C3 stands to `6 mm` birch (`feeder_stands_6mm.dxf`), added a removable `6 mm` `feeder_subplate_6mm.dxf` (verified clear for V2 C1), and added a 2-half, 3-key `3 mm` `drill_template_3mm.dxf` (`248 passed, 0 warnings`).
- **Consolidation, NEMA 17 drum, `20°` gear, washers/spares & mobile DPR fix (`v0.12`, [Devlog 012](../devlog/012-cad-v012-nema17-drum-involute-gear-washers-and-mobile-viewer.md)).** Consolidated to 2 presets (`c1_c4` + `stave_helical`), switched drum drive to NEMA 17 (5-pack covers all 5 steppers, `−22 €`, `2.37×` at `3 s`), upgraded the cartridge gear to a `20°` involute (`ε = 1.69`) + smooth `Ø210` rolling track, added a rear `608` axial thrust roller, flat M3/M5 washers + `Used`/`Order` spare-pack quantities in `bom.html`/`bom.json`/CSV, closed the `as5600_holder` roof, added `pytest -n auto --dist worksteal` + 7 markers, fixed a real high-DPI mobile `Hide`/`Controls` Flexbox runaway loop (verified at `390×844`, `dpr = 3`), linked the GitHub repo from all 3 HTML pages (`bom.json` URL-free), and added a `Helical angle` slider matching `short_helical(turn=37.5)` within `0.1 mm` (`200 passed, 0 warnings`).
- **DFM overhaul, casters, `-X` electronics bay, unified `C2–C4`, stub D-shaft, hood visor & fast core tests (`v0.13`, [Devlog 013](../devlog/013-cad-v013-dfm-overhaul-casters-electronics-bay-and-fast-tests.md)).** Split `pytest` into a `< 2 min` core suite (`91` passed) + `@pytest.mark.release`, added `#treeSearch` in `viewer.html`, unified `C2–C4` with zero `C4` overhang and a `189 mm` `-X` laptop deck, added total-lock `Ø40 mm` casters on `12 mm` birch corner sandwiches (zero tapped aluminum), `-X` universal `6 mm` electronics plate + cable slot, `32` symmetric corner brackets, `M5 × 50` through-bolts, `belt_guard`, inward-retained staves, mouth-flush `baffle 12`, `12 mm` track, dual rear `608` thrust rollers (`1.083×`), circular `Ø598 mm` `bottom_deck`, `hub_step` raised `+14 mm` on `hub_spacer`, `+11.24 mm` `C4` flap clearance, stub `Ø3 × 40 mm` D-shaft flap pivots, anti-bounce `hood_visor`s, cable tie slots/clips, and consumables (`208` full + `91` core / `209` total post-G6 fix, `0` warnings).
- **Modeled electronics, orthogonal viewer selector, 3D BOM thumbnails & mesh dedup (`v0.14`, [Devlog 014](../devlog/014-cad-v014-modeled-electronics-configurations-and-viewer-dedup.md)).** Added `electronics.py` modeling `Mean Well GST120A24`, USB hub, buck converter, `3 × OV9732` cameras, 5-axis mainboard + `5 × TMC2209` + `PCA9685`, dual vertical `BTT SKR Pico`, `Orange Pi 5`, `mini-PC` (VESA `100`), and 14" laptop reference silhouette across **5 orthogonal choices (`None` + 4 setups)** in `viewer.html`, replaced 7 2D BOM icons with shaded 3D vector thumbnails & exact locators, added an **Electronics configurations `[E]`** table in `bom.html`, and deduplicated identical leaf meshes (`viewer.html` **`7.71 MB → 4.29 MB`**, **`−44%`**; `222 passed in 578.71s, 0 warnings`). Modeling the electronics in 3D immediately exposed two layout assumptions missed by the empty `v0.13` plate: the open 14" laptop's `105°` screen collided with the `C2` stator (`+59 mm` outward shift → `94 mm` overhang, rubber mat noted), and the `v0.13` plate lacked the `102 × 76 mm` 5-axis mainboard / dual-Pico / PCA9685 / buck-slot holes (`≥ 6.25 mm` ligaments in `v0.14`).
- **Cable-drop audit, bolted laptop shelf, vented enclosures, integrated belt guard & panel USB port (`v0.15`, [Devlog 015](../devlog/015-cad-v015-laptop-shelf-vented-enclosures-chute-buck-integrated-guard-and-usb-port.md)).** Auditing `v0.14` cable lengths and voltage drop caught a `~2.05 m` `5 V` servo feed (`17–28%` sag on `26 AWG`) and an unnecessarily long `AS5600` I²C run (`1.11 m`): fixed via a dedicated `24 → 6 V 5 A` servo buck on `chute_post` (`~13–20 cm` servo leads) and `4` bolted under-plate zip-tie saddles (`AS5600` cut to `0.38 m` / `cut 0.48 m`). Human review in parallel caught the `94 mm` laptop overhang (`laptop_shelf_6mm.dxf`), exposed controller/OPi PCBs (`electronics_box_3mm.dxf` + `24 V` `4010` fan + `opi_box_3mm.dxf`), open C-clips (redesigned as `0 mm²`-overhang overlapping spiral `cable_clip_2020`), a separate screw-on `belt_guard` (fused seamlessly into the `149 g` `motor_bracket`), and the lack of a sturdy laptop USB port (commercial Neutrik D-type panel-mount coupler in `electronics_plate_6mm.dxf`; **`229 passed in 634.58s, 0 warnings`**, `28` DXFs).
- **Zero-glue enclosures, PSU cradle, top-deck cables, through-bolted casters, smooth guard & commercial `MODULES` (`v0.16`, [Devlog 016](../devlog/016-cad-v016-zero-glue-enclosures-psu-cradle-top-deck-cables-caster-bolts-and-modules.md)).** Human 3D-viewer audit of `v0.15` caught nine workshop, electrical, and architecture issues: `3.5 mm` `buck_24v_5v` terminal crush, `32 mm` PSU DC bend crush, `~600 g` PSU hanging only on zip ties, `1.7 mm` protruding `servo_buck_cover` M3 nut, glued covers lacking shear tabs, glued lower caster plates, blocky `motor_bracket` guard skirts, missing top-deck cable management, and commercial parts split in viewer/`bom.py`. All nine resolved across two bounded briefs (`M5 × 16` flush caster screws caught vs `M5 × 20/22` bottoming out; Brief 2 ran only a narrow targeted `release` filter to stay fast while the orchestrator executed the single full **`235 passed in 611.67s, 0 warnings`** `-m ""` pass during G6; `28` DXFs, zero extra beds).
- **Beginner/workshop-trap audit: ISO bottom bearings, fastener & CSK pruning, calibration coupons & electronics hardening (`v0.17`, [Devlog 017](../devlog/017-cad-v017-iso-bottom-bearing-fastener-pruning-calibration-coupons-and-electronics-hardening.md)).** Owner-requested audit of `v0.16` caught hidden fabrication traps that green geometry tests ignore: hand-drilling aluminum on the Lazy Susan, `43`-SKU fastener bloat + unnecessary hand-cut countersinks in `3 mm` birch, a lone `M2` screw with `1 mm` PETG wall on `as5600_holder`, 5-way WAGO port overflow, missing `24 V` master switch/fuse, passive USB-C orientation/unpowered hub risks, un-dimmed LED rings, and missing kerf/gear calibration coupons. Two bounded briefs replaced the Lazy Susan with zero-drill ISO `6807-2RS + 51107` bearings (`±2 mm` self-alignment slots), moved `as5600_holder` to `M3 × 10` (`3.8 mm` wall, zero `M2`), cut fastener rows `43 → 32` (`134 → 90` CSKs, `−42` wood CSKs; `m5_csk_16` bottoming out caught on `feeder_plate` → `m5_button_16` on `2` washers at `±210 mm`), added `calibration_3mm/6mm.dxf`, modeled `KCD1` `power_switch` (`21` `MODULES`), and hardened BOM/electronics notes (`247 passed in 632.12s, 0 warnings`, `30` DXFs).
- **Desktop compact redesign, `10×` test speedup, single central beam, `VIEW_ANGLES` & `AGENTS.md` (`v0.18`, [Devlog 018](../devlog/018-cad-v018-desktop-compact-10x-tests-single-beam-viewer-and-bom.md)).** Executed [ADR 0003](../adr/0003-desktop-compact-architecture.md) across `desktop_2lvl` (`465 × 395 × 612.2 mm`, `24` cardboard bins, `10.64 kg`, `277` fasteners, `12` DXFs) and `desktop_3lvl` (`483.5 × 395 × 722.2 mm`, `36` bins, `11.69 kg`, `357` fasteners, `15` DXFs), eliminating `base_board` and one `base_cross_beam` by integrating `index_sensor` onto `bottom_bearing_housing`. Cut warm `pytest` **`10×`** (`90.45 s → 9.22–9.66 s`) via a compact `8.51 MB` `BinTools` shared-`TShape` cache, dev-only `manifold3d` prefilter confirmed by OCCT, vectorized point-to-triangle `ball_passage`, `(r, z)` annulus filter, `BRepExtrema_DistShapeShape`, `BRepLProp_SLProps`, 1-tooth bevel sector barrel, and direct `RWGltf_CafWriter` (`0` new runtime deps, `0` warnings, `3` negative guardrails). Unified `VIEW_ANGLES["Isometric"] = (52, 22)` across `viewer.html`, `thumbs.py`, and `render.py`, added root `AGENTS.md`, and re-audited EU vendor BOM (`391.12 / 424.68 €` Used `[E]`, fresh no-dev build byte-identical).
- **`+8°` chute, `100%` clean C4 drop, `6 mm` clamped shelves, press-fit clips, electronics safety & sealed `flap_1` (`v0.19`, [Devlog 019](../devlog/019-cad-v019-angled-chute-clean-c4-drop-6mm-shelves-clips-and-sealed-flap1.md), [Document 05](../research/05-desktop-compact-feasibility-and-review-findings.md)).** Promoted `desktop_3lvl` to default preset (`511.5 × 395.0 × 776.4 mm`, `36` bins, `13.02 kg`, `14` DXFs) alongside `desktop_2lvl` (`511.5 × 395.0 × 660.4 mm`, `24` bins, `11.74 kg`, `11` DXFs). Across two bounded briefs, flipped `chute_angle` to **`+8°`** freeing the `-Y` deck for a `Ø148 × 200 mm @ 30°` (`79T`) `mini_helical` (all 4 cradle bolts on `feeder_plate_right`), closed `opening()` past closed `flap_1` (`100%` of `C4`'s real `44°` exit arc inside the shaft), unified `6 mm` birch shelves with underneath `r = 58 mm` hubs + `6 × M5 × 20` + top clamp rings (zero `3 mm` birch), replaced bin floor ribs with press-fit `bin_clip`s, deleted the redundant `+X` base cross-bar, added a 4-board birch PSU cradle (zero zip ties, `psu_cuts == 0`), `switch_guard`, `buck_clip`, panel-mount `USB-C`, zero wood countersinks, and `WIRE_SLOT` outside the drum, unified both near-hinged flaps (`flap_1` sealing Level 1 `2.26 mm` beneath `feeder_plate` overhang), widened the chute to **`120 × 74 mm`** (`116 mm` Y opening, flat `0°` `1×15` beam drop, `Ø47.9 → Ø51.6 mm` C4 vertical drop), and split the shell into two bolted prints on both presets.
- **Phase-1 schematic reset, translucent `keepouts`/`flow_probes`, `check-layout`, selective render & design couplings (`v0.20`, [Devlog 020](../devlog/020-cad-v020-phase1-schematic-reset-keepouts-flow-probes-and-couplings.md), [Design couplings](../design-couplings.md)).** Archived the full Phase-3 detailed baseline at git tag **`v0.19`**, then stripped `cad/` back to pure functional envelopes (`706 → 89` solids on `desktop_3lvl`, `−4,154` net lines removed, `viewer.html` **`3.38 MB → 380 KB`** **`−89%`**, warm `pytest` **`~4.6 s`**). Added depth-sorted WebGL 2 translucent `keepouts` (`psu`, `electronics`, `wiring`, `servos`, `bin_pullout`) and `flow_probes` (`C4` `44°` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls) with 1-click toggles, pure-Python `tinysorter-cad check-layout` (`< 0.35 s` incl. launcher, zero OCCT/NumPy imports), selective `render --only`, and two-tier tests (`test_invariants.py` + `test_project.py`). Stripping fastener noise immediately made `C4`'s stator-rim overhang over the top-right corner of the `67 × 116 mm` opening unmistakable in `detail_chute_desktop_3lvl.png`.
- **Double Axiomatic decoupling, optimization freedom & Kaizen/*Soikufu* cycle (`v0.21`, [Devlog 021](../devlog/021-cad-v021-corner-chute-shifted-post-core-pg5-and-215mm-helix.md)).** Asking *"what if we move the aluminum bar?"* unlocked moving the `(+X, +Y)` post to `x = 105.5 mm` and decoupling `C4_nema17` from `nema17_pg5` in `Z` by inverting `PG5` into the hollow `Ø84 mm` drum core (`215 mm` / `1.49 L` helix at `+0 mm` height). In Brief 2, dropping the unused `+Y` cantilever (`480 → 293 mm`, all 4 posts full height `464 / 348 mm`) and giving the executor real optimization freedom grew the corner mouth **`+59%`** (`91 × 150 mm` chamfered, `127.5 cm²`, dead plywood corner trimmed off) at **`+26°`**, lifting straight-down `C4` drop **`Ø51.6 → Ø57.7 → Ø68.3 mm`** (`> Ø64 mm` chute!) and exit-arc margin `0.92 → 5.92 mm` at `+0 cm²` footprint (`62 passed in 7.21 s` warm, `0` warnings). Brief 2 also shipped **5 accepted Kaizen upgrades** (`diff` cut matching by `(part, mm)`, repeatable `inspect --clearance`, group-name matching in `inspect`/`snap`, `travel_deg` + `barrel_to_c3_rim_mm` in `check-layout`, and `cad/scripts/check_nodev.py`), paired with the offline interactive [`docs/tools/layout-explorer.html`](../tools/layout-explorer.html) playground.
- **Axiomatic Decoupling #3: L1-overlapping Y-diverter chute (`v0.22`, [Devlog 022](../devlog/022-cad-v022-l1-overlapping-y-diverter-and-wide-mouth.md)).** Overlapping the upper chute with the empty air above Level-1 bin fronts via a `90°` Y-diverter `flap_1` (`48°` rest / `42°` open, `Ø68.1 mm` both ways) and a `138 × 164 mm` (`222.1 cm²`, **`+74%`**) `48.2°` flared mouth cut machine height **`−18 mm`** (`758 / 642 mm`), restored **all 4 standard corner posts & full `460 mm` perimeter beams** (`15 mm` plate border, `179.3 / 177.1 mm` tipping), raised straight-down `C4` drop to **`Ø90.45 mm`**, doubled flat yaw spans (`1×15`: **`116°`**, `5×11`: **`83°`**), lifted `C4` travel to **`215°`**, shipped per-flap `viewer.html` animation and `check-layout` `slack`, and passed all 8 gates (`68 passed in 8.47 s` warm solo, `0` warnings, `48.3 s` `check_nodev.py` byte-exact).
- **`6 × 60°` Level 1, vertical single-step back wall & honest `1×15` verification (`v0.23`, [Devlog 023](../devlog/023-cad-v023-6bin-l1-vertical-back-chute-and-1x15-proof.md)).** After owner visual audit caught `v0.22`'s favorable-only radial `1×15` probe (while `C4` exits tangentially at `68.5°–89.5°` into a `0 mm²` dead zone inside `8 × 45°` bins), switched Level 1 to **`6 × 60°`** (`3` facets, `34 / 22` total bins, `0.558 / 0.632 L` payload), widened `chute_entry` to `145 mm` (`80 mm` `flap_1`, `48°/40°`, `92°` swing), and straightened the outer back wall to **vertical (`0°`) with one clean `12.72 mm` step** (`+10 / +9 mm` height to `768 / 651 mm`, `500 × 395 mm` kept, `129 × 145 mm` / `186.7 cm²` mouth, `Ø79.13 mm` vertical ball, `212°` `C4` travel). Flat `1×15` now fits Bin 1 at **every `0°–90°` angle (`8.11 mm` least room)**, drops continuously without turning (`3.97 / 6.1 mm` exit tangent / crosswise), and widens L1 cheek slack to **`1.62°`**. All 8 gates + `check_nodev.py` byte-exact passed (`71 passed in 9.28–9.75 s` warm solo post-fix, `0` warnings).
- **Spacious `620 × 480 mm` / `Ø430 mm` drum, `8 × 45°` L1, `0`-step flat vertical back wall & V2 motor fix (`v0.24`, [Devlog 024](../devlog/024-cad-v024-spacious-620x480-430mm-drum-8x45-l1-and-flat-back-chute.md)).** Expanding to `620 × 480 mm` / `Ø430 mm` restored `8 × 45°` L1 (`36 / 24` bins, `6.05 mm` min room, `5×7` in L2), flattened the outer wall to `0°` (`0 mm` step), pulled `C4` off the mouth (`22.8%` blockage, `Ø121.3 mm` drop, `180° / 180°` yaw spans, `290° / 245°` travel), and replaced stale `v0.8` `MOTOR_SPOTS` after STL slicing exposed V2's `−46.6°` skirt cutout (`72 passed`, `7.83 s` median warm solo, `0` warnings).
- **Radial `+Y` `C4`, asymmetric `600 × 525 mm` frame with `+Y` bay, raised fronts & drop-cone payload (`v0.25`, [Devlog 025](../devlog/025-cad-v025-radial-c4-asymmetric-frame-raised-fronts-and-drop-cone-payload.md)).** Elongating only `+Y` (`frame_y = (−240, 285)`) moved PSU/electronics/wiring onto `+Y` (`245.0 / 241.6 mm` tipping), moving `C4` to `+Y` (`−78°`, `chute_angle = −4°`) turned `1×15` ejection nose-first radial (`4.76 → 10.51 mm` landing, `~1.4 → 21.94 mm` cheek clearance, `20.7%` blockage, `258°` `C4` travel), raising `front_height` to `50/50/50` / `54/54 mm` reclaimed dead bin air inside the `220 mm` `chute_lower` ceiling (`215.5 mm`), `bins.py:payload()` became a 3D drop-zone cone (`0.68 / 0.48 / 0.36 L` & `0.73 / 0.39 L`), and Kaizen `#2` (`beam_to_cheek_mm`) landed in `check-layout` (`72 passed`, **`9.08 s`** median warm solo, `0` warnings, byte-exact `no-dev`).
- **Aligned `0°` chute, compact `565 × 505 mm` frame, under-`C3` `C4_nema17`, dead-corner PSU & first Astra 6.3 run (`v0.26`, [Devlog 026](../devlog/026-cad-v026-aligned-zero-deg-chute-compact-frame-dead-corner-psu-and-astra-executor.md)).** Astra 6.3 (`gpt-6.3-astra`) shrank the frame **`−9.4%`** (`565 × 505 × 815.4 / 678.4 mm`, `42 / 48 mm` fronts), tucked `C4_nema17` under `C3`'s rim (`+240°`, `40.0 mm` below `C3_stator`, `16.5 mm` from `c3_column_1`), flared only `−X`/`−Y` with a `10.0 mm` `mouth_support` strip (`277.1 cm²`, `19.1%` blockage, `Ø132.41 mm` drop, `12.34 mm` radial landing, `32.72 mm` cheek clearance), packed PSU/electronics into two rows in `(−X, +Y)`, set `reduction = 5.18` (`4.18× / 5.39×` margin), and sped up warm solo `pytest` to **`7.31 s`** median (`72 passed`, `0` warnings, byte-exact `no-dev`). Launched at `xhigh`, it hit ChatGPT Plus quota right before final sequential gates — orchestrator completed G6 directly and codified the `medium` / `high` default rule in `AGENTS.md`.
- **Widened `84/60 mm` lower chute, top-deck electronics, upright `−X` PSU & upper homing (`v0.27`, [Devlog 027](../devlog/027-cad-v027-wider-lower-chute-top-deck-electronics-side-psu-and-upper-homing.md)).** First clean Astra 6.3 **`medium`** run (`~14 min`, zero quota hit, all 8 gates green): widened `chute_middle` `70 → 84 mm` and `chute_lower` `50 → 60 mm` (`+20%` each, `+0 mm` height/footprint, `7.37 / 6.22 mm` lip slack & `4.37 / 4.00 mm` `15 mm` inward), moved `keepout_electronics` onto `(−X, −Y)` top deck (`120 × 210 × 58 mm`, `1.46 L`, `41.1 mm` clear of helix + cradle) with a `24 × 16 mm` grommet (`60.83 mm` off drum), mounted unmodified `keepout_psu` upright on `−X` rear-left (`53.24 mm` off drum), and moved `index_sensor` + flag up onto `upper_mount` / `top_journal` (`8.44 mm` to `bin_L1_1`, `60°` pulse kept, passive lower mount). Independent G6 verified **`7.61 s`** median warm solo (`72 passed`, `0` warnings, byte-exact `no-dev`).
- **Optimal `−90°` radial `C4` centered over throat & honest crosswise flare drop (`v0.28`, [Devlog 028](../devlog/028-cad-v028-optimal-minus90-radial-c4-throat-centered-and-crosswise-flare-drop.md)).** Second clean Astra 6.3 **`medium`** run (`~13 min`, zero quota hit, all 8 gates green): moved `C4` to `(231.0, 129.5) @ −90°` (`0°` skew, `8.0 mm` lateral `1×15` footprint, `29.17 mm` arc margin, `13.40 mm` throat margin, `14.64 mm` landing, `43.51 mm` cheek room, `C3/C4 = 260.79° / 268.0°`) inside `606 × 512 mm` (`+0 mm` height), replaced obsolete side-entry `beam_drop(90)` with the real `−Y` flare path (`3.07 mm` tightest entry clearance), and tightened 5 `layout.py` limits. Independent G6 verified **`8.28 s`** median warm solo (`72 passed`, `0` warnings, byte-exact `no-dev`).
- **Phase 2 `B1/B2` feeder bench: `< 215 mm` V2 `C3`/`C4` brackets, `C3` birch stand & real `79T/20T` `mini_helical` (`v0.29`, [Devlog 029](../devlog/029-phase2-b1-b2-v2-brackets-c3-stand-and-involute-helix.md)).** Bundling two heavy subsystems plus an unverified `Z = 0..40 mm` assumption (real V2 `MOTOR_FACE = 34.752 mm`) caused Astra 6.3 (`medium`) to hit the 5-hour ChatGPT Plus cap at 99% after leaving `58` scratch files (`1.63 MB`), `1,350` fake stock gear teeth, `_cache_measurements` disk verdict caching, a `0.24 mm` `C4` idler-to-boss squeeze, and a black `overview_desktop_3lvl.png`. With explicit owner authorization, orchestrator cleaned scratch files, moved `DRIVES["C4"]` to `(−53.0°, −17.0°)` (**`2.38 mm`** boss / **`2.02 mm`** stator clearance), swapped stock V2 gears to smooth pitch cylinders (`viewer.html` `1.08 → 0.92 MB`, GLBs `−25%`), dropped `_cache_measurements`, added 4 clean uncached speedups, re-rendered solo (`574 KB` crisp), and passed all 8 G6 gates (`10.00 s` warm solo median, `28.03 s` cold, `0` warnings, byte-exact `no-dev`). Lesson codified in `AGENTS.md`: **1 subsystem per Phase-2 brief, verify reference STL heights upfront, and never model teeth on unmodified stock reference gears.**

### Executor catches (caught pre-commit)

| Catch | How found | Rule / fix |
|---|---|---|
| Chute–bottom ring `0.88 mm` clash, hopper–tube overlap, stray posed flap (`v0.2`) | `pytest` + render review | Increased clearances and fixed joint re-posing |
| AP214 STEP header (`v0.2`) | Export round-trip check | Called kernel AP242 writer directly |
| DXF kerf corner failures (`v0.2`) | DXF generation test | Fallback from `Kind.INTERSECTION` to `Kind.ARC` |
| Viewer mesh-cache collision (`v0.2`) | Visual check (flaps 2/3 & Lazy Susan drawn as 20T pulley) | Fixed cache key + regression test |
| Wedge lip tip clipped `Ø48 mm` ball (`v0.3`) | Sphere passability test | Squared off tip |
| Missing discharge-guide flank (`v0.3`) | Visual PNG sheet inspection | Rebuilt flank + added solid-intersection guard |
| Right-handed helix lifted load toward `C2` exit (`v0.3`) | Discharge path check | Switched to left-handed helix |
| OpenCASCADE thread contention with `pytest-xdist` (`v0.3`) | Test runtime profiling | Capped kernel threads |
| `180 mm` pitch left `48.9 mm` throat (`v0.4`) | Sphere passability test | Raised `level_pitch` to `184 mm` (`50.2 mm` throat) |
| Mouth couldn't slide off closed/out of order (`v0.4`) | Removal sequence test | Flap-open bottom-up removal order tested & documented |
| Motor pilot through-slot hit two bolt slots (`v0.4`) | Bracket geometry check | Switched to `2 mm`-deep pilot recess |
| `1 mm` web beside AS5600 board screws (`v0.4`) | Wall-thickness check | Repositioned screw bosses (`5.0 mm` wall) |
| Locator ring neck `0.05 mm` from bin fronts (`v0.4`) | Clearance test | Shortened necks |
| `1.6 m` reference human visible by default (`v0.4`) | Visual viewer check | Re-hidden + tree regression test |
| Misplaced render callouts & 4 stale README figures (`v0.4`) | Visual PNG & doc audit | Corrected callouts & synced README with `report()` |
| First thicker `magnet_cap` thinned sensor holder to `1.2 mm` (`v0.5`) | Wall-thickness check | Moved grub screw up & bearing `2 mm` lower (`4.2 mm` wall) |
| Joint view stray parts, rib slivers & clipped labels (`v0.5`) | Visual PNG inspection | Cleaned views & callouts |
| Viewer `?flap=3` on 2-level machine (`v0.5`) | Headless Edge check | Fallback to `"None"` |
| Pre-existing hub-ring DXF gap noted (`v0.5`) | DXF inventory audit | Documented openly for follow-up |
| Deprecated `find_intersection_points` warnings (`v0.5`) | `pytest` output | Replaced calls; `0` warnings (now fatal) |
| `16 mm` motor bolts too short for `9 mm` plate (`v0.6`) | Fastener check | Changed to two M5 × 20 + two M5 × 25 |
| Tensioner nut orientation & screw bottoming at `+9 mm` (`v0.6`) | Geometry & stroke check | Re-oriented pocket & extended clearance |
| Render labels covering base screw & belt (`v0.6`) | Visual PNG inspection | Repositioned labels + added 3 views |
| `yoke_low` floated `6 mm` above `feeder_plate` (`v0.7`) | Fastener audit | Grounded yoke + added printed cleats & bolts |
| Captured nut inline with grub screw didn't fit `6 mm` flap barrel (`v0.7`) | Geometry check | Switched to two PETG slit jaws + M3 × 5 on hand-filed flats |
| Locknuts shifted linkage `6 mm` outward (`v0.7`) | Clearance & linkage check | Extended servo screws to M3 × 35 |
| `R2.5` bin front fillet dropped mouth margin to `19.9 mm` (`v0.7`) | Clearance check | Reduced to `R2.0` (`20.0 mm` margin) |
| Drill template with 2 crossed keys still allowed rotation (`v0.11`) | Geometry & registration test | Replaced with 3 halved keys locking both translation and rotation (`0.14°` worst-case play) |
| Chute `-20°` corner pose blocked `200–210 mm @ 30°` helical barrel (`v0.19` Brief 1) | Pre-edit 3D sweep stopped before coding (`40.5–51.8 mm` overhang) | Flipped `chute_angle` to `+8°` (`+15 mm` clearance, all 4 cradle bolts on `feeder_plate_right`) |
| `self_interferences` was blind in `v0.18` (`_candidate_pairs` saw `nb = 0`) (`v0.19` Brief 1) | Negative regression test check | Fixed `self_mode` branch + added regression test (`v0.18` re-verified clean) |
| `2lvl` `chute_lower` ramp edge started in mid-air above two `5 × 18 mm` tabs (`v0.19` Brief 2) | Visual & edge check (zero area, invisible to overhang test) | Made joint flange full width + `40 mm` outer-wall print-foot skirt + `test_lower_shell_stands_on_its_outer_wall` |
| `StaticSet.check_rotation` overwrote variable, raising `TypeError` on real drum clash (`v0.19` Brief 2) | Reusing `check_rotation` in `test_flag_passes_the_sensor` | Renamed comprehension binding (`still = [body for j in fixed if (body := ...)]`) |
| Faceted `exit_arc` chords clipped `2.5 mm³` into round `C4` rotor (`v0.20` Brief 1) | `probe_c4_exit_arc` overlap check against `flow_probes` | Rebuilt `exit_arc` from true circular arcs (`tube & wedge`) |
| `BRepExtrema_DistShapeShape` on `TopoDS_Compound` reported a `4.0 mm` gap for a solid buried inside another (`v0.20` Brief 2) | Nested-solid unit test | Compare raw OCCT solids pair-by-pair (AABB-sorted with early stop) keeping `anytree` parents intact (`0.0 mm`) |
| Meshing a `_cut` piece in sectioned `snap` left triangulation on shared edges, corrupting subsequent edge bbox reads (`213.6` vs `207.2 mm`) (`v0.20` Brief 2) | Full release `pytest` run | Call `BRepTools.Clean_s` on rendered shapes after `shoot()` |
| Pre-existing Level-1 narrowing funnel sat at `47.2°` (below the `48°` LEGO slope rule) (`v0.21` Brief 2) | `mouth_is_steep` / funnel geometry audit | Steepened `FUNNEL` ratio to `1.12` (`48.2°`) |
| L1 Bin-1 cheek taper silently missing from `chute_body` solid (`v0.22` Brief 1) | New `test_level_1_drops_into_bin_1_alone` | Fixed `_beyond_bin` cut so cheeks end `>= 1.0 mm` inside Bin-1 walls (`~0.3°` stop tolerance) |
| `layout._flat_yaw` could accept a tied spot overlapping `C4` stator (`v0.22` latent, fixed `v0.23`) | Audit of `flat_yaw` pruning branch | Changed `<= beat` to `< beat` (`v0.22` published spans unchanged) |
| Off-center `C4` exit dropped an early `1×15` beam onto Bin 1's wall (`v0.23` Brief 1) | New unfavorable-angle `beam_drop` test | Repositioned `c4_at`/`c4_exit` and added pure-Python `beam_landing` check (`3.97 / 6.1 mm` room) |
| Flat radial `1×15` beam hit the visor over Bin 1 (`v0.25` Brief 1) | Beam-drop overlap check | Raised `hood_low` underside leaving `1.5 mm` clearance for the flat radial beam |
| Bin-to-cheek gap dipped to `3.71 mm` (vs `4.0 mm` spec) at `19°` from chute, missed by fixed angles since `v0.24` (`v0.25` Brief 1) | Chute-relative sweep test | Adjusted cheek lower edge to `>= 4.0 mm` across every `0.5°` step and added `19°` to `test_drum_rotates_cleanly` |
| Two `check-layout` distances assumed positive `chute_angle` (`v0.25` Brief 1) | Negative `chute_angle = −4°` verification | Made `plate_edges` / `chute_to_frame_x` sign-safe for both `+` and `−` `chute_angle` |
| `helical_heading = 120°` put helix cradle over chute mouth (`v0.25` Brief 1) | Pose sweep & hole-clearance test | Shifted `helical_heading` to `108°` (`8.2 mm` clear) and added explicit hole-clearance assertion |
| `0.09 mm` sliver edge at Level-1 lip funnel transition (`v0.25` Brief 1) | B-rep cleanliness check | Started funnel narrowing `1 mm` lower (`lip(1)[1] - lip_edge - 1.5`) |
| `masts_to_edge` checked mast centerline instead of outer surface (`v0.26` Astra 6.3) | Layout/CAD parity audit | Exported `MAST_POST_RADIUS = 7.0` and deducted it in `check-layout` (`18.51 mm`) |
| `landing` probe lift (`12 mm`) hit new margin headroom; discrete `5°` `bin_room` check left gaps (`v0.26` Astra 6.3) | Parity & worst-angle review | Raised lift `12 → 16 mm`, added continuous sub-degree `bin_room` arc-travel proof and `beam_entry_across` check |
| Tilted-face AABB expansion slowed `clearance_to_faces` (`v0.26` Astra 6.3) | Warm `pytest` profiling | Added exact `Bnd_OBB` prefilter expanded by `search / 2` + `@cached_property` (`9.08 → 7.31 s` median) |
| Legacy `L2 → L3` transition at `hinge(2)[1] - TONGUE - 1` pinched widened `84 mm` Level-2 lip (`v0.27` Astra 6.3 · `medium`) | Delivery-width & CAD vertex check | Moved transition down to `lip(2)[1] - lip_edge - 1.5` keeping full `84 mm` lip at `48.2°` (`207.5 mm` lower half) |
| Initial `v0.28` edits pushed warm `pytest` over `10 s` (`v0.28` Astra 6.3 · `medium`) | Solo warm benchmark | Batched cheek rays, reused column probe, added bounding-rect pruning in `_vertical_ball` and `chute_angle == 0` fast path (`8.28 s` median, zero checks weakened) |

### Orchestrator G6 audit catches (Session 3)

| Finding | Evidence | Fix applied |
|---|---|---|
| `10 mm` GT2 belt safety margin differed (`~2.3×` chat estimate vs `1.63×` conservative scaling) | `report()` using `111 N / 25.4 mm` → `43.7 N` vs `26.8 N` peak | Published `1.63×` conservatively and noted `94.2 N` stall pull requires TMC2209 current/accel limit |
| GitHub Pages CI hung >20 min in `tinysorter-cad build` (`v0.7`) | Cancelled run `51677376737` log inspection (`fork` + OpenCASCADE deadlock) | Switched `export.py` & `bom.py` pools to `mp_context="spawn"`, added `timeout-minutes: 10` & `--frozen --no-dev` |
| `_v2_rows()` used flat `8 €` per channel & omitted C1 `2020` legs and oversized STLs (`v0.7`) | Cross-check against V2 `arranging-c-channels.md` and STL bounding boxes | Split `C1–C4` specs/costs, added `3 × 228 mm` C1 `2020` legs (`462 → 475 €`), listed `layout-guide` & `bulk-cap` |
| `render.py` `ProcessPoolExecutor` still lacked `mp_context="spawn"` (`v0.8`) | G6 `spawn` audit across `cad/src/tinysorter_cad/*.py` | Added `mp_context=multiprocessing.get_context("spawn")` for Linux CI parity |
| Living `.md` docs drifted (`3+1`, `6806`, `heat-set inserts`, `spring pins`, `v0.6` helical rails) | Full `.md` cross-document audit (`README.md`, `ADR 0002`, `Prototyping 01`) | Synced all living docs to `2+1`, zero-shear helical direction, `v0.7–v0.8` hardware, and CAD-derived EU pack pricing |
| `bom.py` kept an `adult_only` PSU reuse cut (`−30 €`) and `.gitignore` lacked `.ruff_cache/` / `.pytest_cache/` (`v0.9`) | G6 audit against owner's non-negotiable PSU rule & `git check-ignore` | Stripped PSU reuse from `FURTHER`, updated `bom.html` notice & added negative `pytest` guard (`198` tests); added cache dirs to `.gitignore` |
| Helical slider test collided on leaf label `m3_nut_1` & `build_sorter()` centers lacked `feeder.location` (`v0.12`) | `task-1412` distance check (`683 mm` vs `6.6 mm`) & `pytest` failure | Accumulated `parent.location` in `export.py` and keyed `walk_helix` by full path (`200 passed, 0 warnings`) |
| `export.py:292` `(feeder_sheets(cfg) or laser_sheets(cfg))` skipped all 13 machine DXFs on clean builds (`v0.13`) | G6 inspection of `cad/out/*.dxf` (`23` files instead of `25`; missing `caster_plates_6mm.dxf` & `electronics_plate_6mm.dxf`, stale machine DXFs) once `c1_c4` gained `drill_template_3mm` | Added `all_laser_sheets()` calling `laser_sheets(cfg)` for all presets, added `test_build_all_exports_every_sheet_linked_by_index()`, deleted stale DXFs, clean-rebuilt `25/25` fresh DXFs & re-ran core `pytest` (`91 passed in 88.37s`) |
| `0.1 mm` rounding produced non-integer `2020` cuts (`302.6`, `309.8`, `412.4`) (`v0.18`) | G6 inspection of `stock` codes (`2020_*`) | Restored whole-mm `ceil()` heights, restored `helical_lip_z = 166.0`, added `is_integer()` assertion in `test_only_stock_fasteners_and_plain_aluminium` |
| `.github/workflows/pages.yml` copied top-level `cad/out/*.dxf` (`v0.18`) | G6 workflow check against `desktop_2lvl/` & `desktop_3lvl/` layout | Updated `Assemble site` to copy `desktop_*` subdirectories |
| `test_viewer_moves_like_the_machine` spawned Node twice (`v0.18`) | G6 duration audit (`+1.0 s`) | Merged both presets into a single Node invocation keeping all assertions |
| `uv run --no-dev` kept pre-installed dev packages; `PG5` ratio `5:1` vs `5.18:1` (`v0.18`) | Brief 2B executor self-audit & vendor catalog check | Verified fresh venv without `dev` group (byte-identical outputs); documented `5.18:1` real ratio for firmware |
| `bom.py` regexes `bin_.*` matched `bin_clip` and `birch_6mm_\d` missed `birch_6mm_10` (`v0.19`) | G6 `bom.json` inspection (`9` cardboard packs vs `5`, `birch_6mm_10` dropped from full-sheet pack) | Tightened to `bin_.*cardboard` and `birch_6mm_\d+` + regression assertions in `test_bom_counts_the_machine` |
| Unquoted `--view -90,0 --section 100,300,0,200,0,480` failed on Windows PowerShell (`pwsh` joins comma literals as space-separated args `"-90 0"`) (`v0.20` Brief 2) | G6 CLI smoke test in `pwsh` | Accepted both comma and whitespace separators in `cli._numbers()`, normalized `view` display label, added unit test, and quoted examples in `cad/README.md` |
| **Orchestrator blind spot — Brief 1 `+Y` cantilever (`v0.21`)** | Owner mobile screenshot (`1000190917.png`) after Brief 1 shipped | Orchestrator both over-prescribed *"keep the `480 mm` cantilevered `+Y` `top_beam`"* AND missed the wasted corner plywood in G6 visual review. Fixed in Brief 2 (`293 mm` `+Y` beams, zero cantilever, `127.5 cm²` corner mouth, `Ø68.3 mm` drop) and codified as Methodology v2 Rule 11 |
| `flat()` built fresh B-rep `Box` `TShape`s per call pushing warm solo `pytest` to `10.7–11.2 s` (`v0.23`) | Independent G6 solo Gate 4 timing run | Added `@lru_cache` `_flat_base(size)` + batched `an.interferences(placed, [tray])` in `test_project.py` (removed unused `Rot`), restoring `9.28–9.75 s` solo with zero dropped checks |
| **Astra 6.3 launched at `xhigh`, hitting ChatGPT Plus quota before final gates (`v0.26`)** | Delegate failure notice after all 12 `cad/` files & 7 sheets finished | Orchestrator ran full diff audit + all 8 G6 gates independently (`7.31 s` warm median, byte-exact `no-dev`) without re-burning quota, and codified `medium` default / `high` architecture / never `xhigh` unasked in `AGENTS.md` §4 |
| **`v0.29` quota cutoff, `0.24 mm` `C4` boss clearance, `1,350` stock gear teeth, `_cache_measurements` & black render (`v0.29`)** | Owner-authorized orchestrator G6 takeover of Astra 6.3 (`medium`) working tree | Deleted `58` scratch files (`1.63 MB`), widened `C4` idler↔boss `0.24 → 2.38 mm` (`−53°, −17°`), replaced stock V2 gear teeth with pitch cylinders + tip-cylinder tests, removed opaque `_cache_measurements`, added 4 uncached speedups (`10.00 s` warm median, `28.03 s` cold), re-rendered solo (`574 KB` crisp), and codified 1-subsystem Phase-2 briefs |

### Limits: what required a human

| Task | Why an agent wasn't enough |
|---|---|
| Defining `CATIA V5` navigation, Ortho default & tree UX | Personal ergonomics |
| Spotting assembly/DFM flaws past green tests (CoG heap bias, lip friction, 24 loose cleats, fragile magnet spigot, mixed-material tree nodes) | Shop-floor fabrication judgment |
| Choosing birch plywood over MDF, bushings + RC pushrod, and zero modeled threads | Material & manufacturing trade-offs |
| Setting the standing auto-commit rule | Repository governance |
| Diagnosing the zero-shear-boundary principle (`v0.8 → v0.9`) | Rejected reciprocating/paddle/belt feeders where moving walls shear past fixed walls on mixed LEGO, keeping only the rigid rotating helical drum |
| Stacked-slice → polygonal flat stave-barrel insight & EU pack skepticism | Questioning single-item `476 €` retail pricing led to verified EU pack/kit bundles (`StepperOnline` 5-pack, 3-pack OV9732, full poplar sheets) and flat-stave barrel geometry |
| Enforcing non-negotiable certified PSU rule & commissioning visual BOM thumbnails | Explicitly banned cost-cutting/substituting the certified external 24 V 120 W PSU and requested part + in-machine locator images in `bom.html` (`v0.10`) |
| Requesting shingle baffles, dropping acrylic, `6 mm` stands, drill template, swap sub-plate, washers & spare-pack order quantities | Workshop manufacturability & future-proofing review (`v0.11` mechanics + `v0.12` BOM washers and `Used` vs `Order` spares) |
| Reporting mobile `Hide`/`Controls` runaway canvas bug & commissioning `Helical angle` slider + GitHub Pages link | Real phone testing caught a `dpr = 3` Flexbox/`ResizeObserver` loop invisible in `1280 px` desktop screenshots (`v0.12`) |
| Pivoting to desktop compact (`ADR 0003`), mandating `10×` test speedup, removing redundant `base_cross_beam`, choosing canonical `(52, 22)` view & authoring `AGENTS.md` / 2-brief auto-commit rule | Product judgment on footprint, test ergonomics, structural redundancy, framing, and experiment workflow (`v0.18`) |
| Catching `v0.18` `C4`-to-chute drop bug, `3 mm` shelf prying, redundant `+X` base bar, blocked zip-tie slots, open Level 1 window & flat `1×15` beam entry; requesting `5×11`/`7×11` frame check & `docs/research/` + pushback rules (`v0.19`) | Visual viewer audit of workshop/physics traps and real robotics dataset priorities |
| Formulating phase-gated CAD methodology v2 (`v0.20+`): separate Phase 1 concept envelopes from Phase 3 fasteners, explicit phase gates, deferred backlog, 2-tier invariant/HC tests & executor feedback tools | Process design insight on keeping iteration cheap across multiple concepts |
| Resetting `v0.20` to a Phase-1 schematic (archiving `v0.19`), correcting cognitive dilution across all 3 actors & preferred fastener palette + named exceptions, and separating **Given rules** (ADR) from **Discovered design couplings** (`docs/design-couplings.md`, no forced 1:1 test mapping) | Epistemology of engineering design and review focus |
| Commissioning telemetry-backed executor tools (`inspect`, `snap`, `diff`, `ruff`), curating 4 lightweight framework-backed Phase-1 habits, and introducing Toyota Kaizen/*Soikufu* open-ended executor suggestions (`v0.20` Brief 2) | Engineering process judgment and keeping iteration lean without academic bureaucracy |
| Spotting the chute/post clash on mobile `v0.20`, asking the Axiomatic decoupling question (*"what if we move the aluminum bar?"*), and separating functional chute steps from pointless drum-side teeth (`v0.21`) | Visual aesthetic/functional critique and problem reframing beyond fixed-post assumptions |
| Catching the useless `+Y` `top_beam` cantilever on `v0.21` Brief 1, asking for real executor optimization freedom, and requesting the interactive 2D playground (`docs/tools/layout-explorer.html`) | Caught an orchestrator over-specification blind spot and changed brief design from coordinate micromanagement to goal/constraint optimization |
| Proposing **Axiomatic Decoupling #3** (overlapping upper chute with L1 bins' empty air + widening mouth for unfavorable orientations) and prompting checks on raising `C4` vs below-plate flaring and perpendicular vs tangential flap axes (`v0.22`) | Architectural leap that simultaneously cut height `−18 mm`, expanded mouth `+74%`, doubled yaw spans, and restored 4 standard corner posts |
| Spotting `v0.22`'s favorable-only radial `1×15` probe in `viewer.html`, guiding the outer back wall to stay vertical (`0°`) where cost-free, and accepting `6 × 60°` L1 bins (`v0.23`) | Uncovered a hidden `60°–80°` `1×15` dead zone behind passing tests and steered away from both an exotic oblique flap and an unnecessary tilted wall |
| Questioning whether `6 × 60°` neglected intermediate parts, challenging artificial `C4` motor spots, and authorizing spacious `620 × 480 mm` / `Ø430 mm` scaling (`v0.24`) | Triggered the V2 drive STL audit that caught stale `v0.8` placeholders and ended `0–1.6 mm` packaging contention |
| Spotting wasted space above low bin fronts & proposing radial `+Y` `C4` ejection (`v0.25`) | Turned `1×15` beam entry from sideways (`4.76 mm`, `~1.4 mm` cheek gap) into nose-first radial (`10.51 mm`, `21.94 mm` cheek gap) and reclaimed `+59–63%` flat usable fill |
| Proposing placing electronics along the elongated `+Y` wall beside `C4` (`v0.25`) | Replaced symmetric `Y` waste with an asymmetric `600 × 525 mm` envelope (`−40 mm` shorter in `X`, `+31 mm` tipping margin) |
| Locking sorting target to **shapes only (`part_ref`)**, picking `Ø430 mm`, giving Astra 6.3 open freedom, and catching `xhigh` effort (`v0.26`) | Eliminated color/family noise, unlocked the `565 × 505 mm` aligned-`0°` redesign, and set sustainable ChatGPT Plus effort defaults |
| Spotting legacy `70/50 mm` chute widths on `Ø430 mm` (`detail_chute` screenshot) and proposing top-deck electronics + upper homing + `−X` side PSU (`v0.27`) | Widened L2/L3 outlets `+20%` at `+0 mm` height/footprint and left the lower half 100% passive with zero wiring |
| Sketching the unconstrained optimal `C4` pose relative to the chute (`v0.28`) | Eliminated `15°` `1×15` exit skew (`38.6 → 8.0 mm` lateral footprint), `+68%` arc margin, `2.5×` throat margin, and surfaced the `(+X, −Y)` non-cuboid trim opportunity |
| Rejecting the mathematically optimal non-cuboid 4-post spike on real desk ergonomics, aesthetics & post-build iteration room, and commissioning `spike/*` worktree branches (post-`v0.28`) | Recognized that `−17.25%` post-hull area under an unchanged `606 × 512 mm` overhanging 7-gon deck barely shrinks real desk footprint, looks awkward, and sacrifices mounting real estate needed once the physical machine exists |
| Locking `v0.28` (`Ø430`, `606 × 512 mm`) as the Phase-1 baseline for the first physical prototype & requesting permanent `origin` archiving of discarded `spike/*` branches (post-`v0.28`) | Prioritized getting a solid physical prototype built first—preserving iteration room over chasing marginal CAD shrinkage—and set repository history policy for exploratory branches |

### Retrospective: where Opus `v0.12` spent 104 minutes (and what the tests caught vs missed)

After `v0.12` finished, the owner noticed the child thread took over an hour, triggered autocompact almost immediately, and still left mechanical flaws and missing washers visible in a 5-minute manual viewer check. Auditing all `283` thread activity items (`20:36:03–22:20:20 UTC`, **`104.3 min`** total: Run 1 = `81m 20s`, Runs 2–3 = `23m 0s`) and `py1.txt` revealed exact causes:

| Bucket | Time | Share | What happened |
|---|---:|---:|---|
| Edits & helper scripts (`edit_and_scripts` + `other_cmd`) | `37.5 m` | `35.9%` | Writing patch scripts across `cad/` and `tests/`, plus `sed` / cleanup fixes |
| `pytest` runs & polling waits | `24.9 m` | `23.9%` | One `11m 45s` full run (`py1`), waits, and a `6m` `bom or export` subset |
| LLM thinking | `23.5 m` | `22.6%` | Including one `8m 55s` single thought before compaction #1 |
| Compactions (`3×`) | `4.4 m` | `4.2%` | Pos `42` (`13m 53s` in), pos `110`, and pos `208` |
| `render` + OOM retry | `4.2 m` | `4.0%` | Hit Windows commit limit at `max_workers=5`, lowered to `3` |
| `report` (`2×`) & `build`/`bom` | `5.7 m` | `5.4%` | `report` (`3.4 m`) + `build`/`bom` (`2.3 m`) |
| Codebase reads | `2.0 m` | `1.9%` | Mostly dumped upfront in the first `41 s` |
| Edge checks, PNG reads & text | `2.1 m` | `2.0%` | `edge.mjs`, reading cropped PNG tiles, final message |

- **Why compaction hit before a single edit:** in the first `41 s` (`pos 3–32`), `30` parallel `cat`/`sed` calls dumped all of `cad/`—including duplicates of `README.md`, `params.py`, `core.py` and `test_geometry.py`—blowing past the ~400k autocompact threshold before writing line one. Compaction #1 fired at `20:49:56`, forcing immediate re-reads (`pos 44–49`) and two more compactions (`pos 110`, `pos 208`).
- **Why `pytest` takes ~11 minutes:** `test_bom_and_index_have_no_external_resources` alone took **`212.5 s`** because it rebuilds SVG thumbnails cold alongside `test_every_row_has_both_pictures` (`57.7 s` + `50.4 s` = **`5.3 min`** regenerating the same thumbnails 3×). `3+1` / alternate-config rebuilds add another **`~4.5 min`** (`77.0 s` + `44.2 s` + `32.2 s` + `28.5 s` + ...).
- **Are the tests useful?** Mixed verdict. In `py1.txt`, tests caught **12 real geometric regressions** inside Opus's run (bolt/nut/washer thread engagement, motor slide belt clearance at `51.5 mm`, lift-off clash, plate screws hitting beams, baffle butt-joint gap, stave lock). Yet all `200` passing tests missed **4 real mechanical/DFM defects** caught in 5 minutes of human viewer review: (1) staves are unsupported radially inward beyond loose baffle contact after `1–2 mm` drop; (2) the rear `608` thrust roller at `r = 2–9 mm` scrubs at `4.5×` speed ratio; (3) the rear idler tire sits `0.48 mm` from `yoke_low`; (4) the `4 mm` cantilevered PETG `tensioner_slide` reaches **`16.6–41.8 MPa` nominal (`32–80 MPa` with `Kₜ = 2`)** and several M3/M8 nuts/heads still lack washers.

**Four workflow rules adopted for future CAD iterations:**

1. **Smaller, focused CAD briefs** (1–2 subsystems per delegate) so the agent stays well below the 400k compaction wall.
2. **Never dump the whole repo upfront:** instruct delegates to read only target files before editing.
3. **Split `pytest`** into a fast `< 90 s` core suite vs slow release checks, removing 3× cold SVG thumbnail regeneration.
4. **Keep prose on Neon/Helium:** write `README.md` and devlogs on the orchestrator or a lighter model rather than Opus.

### Follow-up: `v0.13` 4-brief split vs `v0.12` monolith

| Run | Active duration | Items | Test outcome |
|---|---:|---:|---|
| `v0.12` monolithic (Runs 1–3) | `104.3 min` | `283` | `3×` compactions; `638.7 s` default `pytest` |
| `v0.13` Brief 1 (Runs 1–2, 1 user stop/resume) | `89.1 min` | `180` | `70` core passed in `83.4 s` |
| `v0.13` Brief 2 | `89.5 min` | `128` | `78` core passed in `78.6 s` |
| `v0.13` Brief 3A | `44.3 min` | `94` | `84` core passed in `81.5 s` |
| `v0.13` Brief 3B (Runs 1–3) | `33.9 min` *(38.7 m wall)* | `164` | `90` core (`~102 s`), `208` full (`523.7 s`); post-G6 fix: `91` core (`88.4 s`, `209` total) |

- **Speedup verified:** core feedback dropped **`7.2×`** (`638.7 s → 88.4 s`), and even with 8 extra tests the full `208`-test matrix ran **`18%` faster** (`523.7 s` vs `638.7 s`).
- **Human 3D-viewer review remained irreplaceable:** between `v0.12` and `v0.13`, the owner caught **10+ real DFM/assembly flaws that passed `200/200` green tests**—un-insertable double-D flap jaws on a round rod, `0.24 mm` `flap_1`-to-`C4` gap, short `M5 × 18` bolts leaving FDM Z-layers unclamped on both `motor_bracket` and `bearing_housing`, abrupt `cove` fillet step, unbraced `base_cross_beam`/`gantry_beam`/`chute_post` corners, `C4` overhanging `feeder_plate`, `baffle 12` stopping `7 mm` short of the mouth, `hub_step` sitting only `3 mm` high (letting lifted bins ride over it), exposed belt pinch point (`belt_guard`), and horizontal bounce path across upper bins (`hood_visor`). Every one is now fixed and guarded by automated `v0.13` core checks.

## Methodology v2 (active from `v0.20`: phase-gated CAD)

Owner reflections after closing `v0.19` revealed a deeper failure mode than slow tests: mixing Phase-3 details (screws, zip ties, BOM regexes, bracket chamfers) into Phase-1 models causes **cognitive dilution across all three actors (human, orchestrator, and executor)**, pulling attention toward local DFM noise instead of macro architectural problems. Starting with **`v0.20`** (while archiving the full Phase-3 detailed baseline at git tag **`v0.19`**), the workflow runs in four explicit phases:

1. **Four explicit phases with human + orchestrator phase gates:**
   - **Phase 1 — Concept & Design Couplings *(active in `v0.20`)*:** kinematic envelopes, part-flow volumes, and translucent off-model *keep-out* boxes (electronics, PSU, cables, servos, bin pull-out) only — zero screws, brackets, tabs, DXFs, or BOM.
   - **Phase 2 — Structural & Kinematic Architecture:** real cross-sections, stiffness, bearings, load paths, and torque margins without fine connector/zip-tie detail.
   - **Phase 3 — DFM, Fasteners & Fabrication:** fasteners, slots, DXFs, BOM, support-free printability.
   - **Phase 4 — Prototype & Bench Validation (`B1–B5`):** `[M]` physical measurements override `[C]` and `[E]`.
   - Ideas belonging to a later phase are logged into [`docs/backlog.md`](../backlog.md) instead of being modeled prematurely.
2. **Cheap parallel multi-concept exploration.** Because generating lightweight Phase-1 kinematic models in CAD takes minutes, multiple architectures can be built and compared side-by-side in the 3D viewer before committing to Phase-2/3 detailing.
3. **Off-model systemic impact checklist in Phase 1.** Every conceptual choice checks downstream non-CAD consequences explicitly (rotating wires, stepper axis count vs `SKR Pico`, camera line-of-sight, `24 V` safety, unmodified PSU).
4. **Two-tier automated test suite:**
   - **Project-agnostic engineering invariants (`cad/tests/test_invariants.py`):** zero overlaps, keep-out respect, clearance sweeps, unobstructed passages unless explicitly exempted, and (from Phase 3) coaxial fastener stacks, valid thread engagement, ligaments `>= 2 mm`, support-free prints, straight-key access, and a **preferred fastener palette + explicit justified exceptions** (non-palette lengths allowed only when declared with a 1-line engineering rationale surfaced in G6 review — blocking accidental fastener zoo sprawl without rigidly forbidding genuinely needed sizes).
   - **Explicit project checks (`cad/tests/test_project.py`):** covers `tinysorter`'s given rules (ADR 0003) and testable consequences of [`docs/design-couplings.md`](../design-couplings.md) — **inherent couplings discovered while designing** (e.g., chute width ↔ bin angle per level, `mini_helical` 3D tilt ↔ `feeder_plate`, `C4` rotor ↔ straight-down drop), reframed as understanding improves rather than forced into a rigid 1:1 test checklist.
5. **Faster executor feedback loop:** `< 0.5 s` pure-Python/math layout pre-checker (`tinysorter-cad check-layout`), selective subsystem rendering (`tinysorter-cad render --only <subsystem>`), `tinysorter-cad inspect` (`--list`, `--bbox`, `--clearance`, `--clashes`) plus clash `(x, y, z)` failure diagnostics via `clash_details()`/`format_clashes()`, lightweight auto-framed PNGs with auto-legend strip (`tinysorter-cad snap`), pure-Python JSON snapshot comparison (`tinysorter-cad diff`), and dev linting (`uv --directory cad run ruff check src tests`).
6. **SBCE kill criteria & trade-off tables:** before comparing 2–3 Phase-1 concepts, write explicit elimination criteria and compare measured deltas via `tinysorter-cad diff` rather than aesthetics.
7. **Axiomatic / TRIZ decoupling prompt:** when one parameter pulls against 2+ requirements, pause and ask whether separating in space or time removes the coupling instead of compromising (e.g., stepped chute width per level).
8. **Capture Schön's *back-talk* before patching:** whenever a render, `flow_probes`, or test surprises the team, record the finding in [`docs/design-couplings.md`](../design-couplings.md) first before patching — surprises often reveal a better problem framing.
9. **Shape Up *fat-marker* gate discipline:** intercept Phase-2/3 details before they enter a Phase-1 brief and log them straight into [`docs/backlog.md`](../backlog.md).
10. **Kaizen / *Soikufu* open-ended executor suggestions & mandatory triage:** every brief closes with an optional **"Process / tooling suggestions (not implemented)"** list open to any friction the executor observed across tools, tests, conventions, cache, viewer, or briefs (never implemented unsolicited mid-brief). At milestone close, orchestrator + owner triage every item explicitly (accept / park in [`docs/backlog.md`](../backlog.md) / reject with a 1-line reason).
11. **Give the executor real optimization freedom (added after `v0.21` Brief 1):** specify functional goals, hard constraints, and fabrication step-cliffs (`Y <= 400 mm` for 2-half `400 × 300 mm` laser plates, `>= 48°` slopes, `psu_cuts == 0`, `travel >= 170° / 200°`) rather than micromanaging exact coordinates or prescribing structural stubs like the Brief-1 `+Y` cantilever. `v0.21` Brief 2 proved the ROI immediately: `+59%` mouth area (`127.5 cm²`), `Ø68.3 mm` vertical drop, and `5.92 mm` arc margin at `+0 cm²` footprint and `+0 mm` height — complemented by [`docs/tools/layout-explorer.html`](../tools/layout-explorer.html) for interactive human exploration.
12. **Exploratory `spike/<slug>` worktree branches (added after the discarded post-`v0.28` non-cuboid spike):** run exploratory or competing concept trials in isolated git branches/worktrees (`delegate_task(..., isolation: "worktree")`) rather than mutating `main` directly. Spikes use a **lightweight spike gate**—`check-layout`, `tinysorter-cad diff --against`, fast warm `pytest -q`, local `build` (`viewer.html`), and key `render`/`snap` views—with **zero** version bump (`pyproject.toml`/`uv.lock` untouched), **zero** devlog/ADR/README edits, **zero** `check_nodev.py`, and **zero** push to `main`. After owner review, either **promote** (integrate into `main`, bump `v0.xx`, run all 8 G6 gates, update docs, and push) or **discard** (push the `spike/<slug>` branch to `origin` so every experiment stays reproducible in the repo, remove only the local worktree, and record a concise learning note in [`docs/design-couplings.md`](../design-couplings.md) or [`docs/backlog.md`](../backlog.md)).
13. **Three distinct footprint definitions (Astra 6.3 Kaizen, accepted post-`v0.28`):** whenever a chassis is non-rectangular, keep three geometric objects explicitly separate in metrics and tests—(1) convex hull of the outer `20 × 20 mm` post squares (real desk footprint), (2) foot-center polygon (tipping base), and (3) 3D axis-aligned `envelope_mm` (overall air space).
14. **Test speed philosophy & Phase-2 Kaizen toolkit (added post-`v0.29` Brief 1):** replace hard arbitrary second ceilings (which trigger Goodhart profiling loops and opaque verdict caches when real geometry grows) with a delta-based rule in `AGENTS.md` §3: compare 3 solo warm runs against the prior release, run `--durations=10` **once** on a `> +2 s` jump or `> 1.5 s` single test, fix obvious waste only, and report real geometry growth openly. Shipped `cad/scripts/gate.py` (sequential G6 runner with `>= 100 KB` PNG black-frame guard and advisory `--warn-above`), `inspect --dfm [--rot]`, pure-Python `check-layout --set field=value`, and gitignored `cad/.scratch/`.

## Metrics per session

| Metric | Session 1 | Session 2 | Session 3 |
|---|---:|---:|---:|
| Corrections to the brief | 9 | 8 | 3 |
| Executor errors caught pre-commit | 7 | 7 | 57 |
| Orchestrator G6 catches fixed pre-push | 2 | 3 | 18 |
| Previously published errors found later | 4 | — | 2 |
| Human-only interventions | 2 | 5 | 74 |
| Claims verified on a physical prototype | 0 | 0 | 0 |

The bottom row matters most. While it reads zero, the entire design remains a hypothesis.

## Template for the next session

Copy into `docs/devlog/NNN-title.md`:

```markdown
# Devlog NNN · Title

Date: YYYY-MM-DD. Phase: research | bench-test | CAD | build.
Orchestrator: model. Executor: model.

**Summary.** Two or three sentences with the outcome.

## What we did

## What we measured

| Test | Result | Threshold | Pass? |
|---|---|---|---|

## What we decided

| Decision | Who | ADR |
|---|---|---|

## What we corrected

| Starting assumption | What verification showed | Caught by |
|---|---|---|

## What required a human

## Verification gates

G1 · G2 · G3 · G4 · G5 · G6 · G7

## What remains open

## Next steps
```

Update the metrics table above at the close of each session.
