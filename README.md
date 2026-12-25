# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

> **Status: parametric CAD v0.12 (pre-prototype)** (December 2026). No machine has been built or physically tested yet. This repository holds the engineering analysis, real-data part study, cost breakdown, and a parametric `build123d` model (`2+1` baseline, **2 bulk-feeder presets**: `c1_c4` and removable-cap all-birch **`stave_helical`**) with a **NEMA 17 drum drive** (one EU 5-pack covers all 5 steppers, `2.37×` margin at `180° / 3 s`), **`20°` involute `84T/20T` gear (`ε = 1.69`) + smooth `Ø210` rolling track**, **`17.77°` butt-mitred stepped baffles** (zero loose risers), **rear `608` axial thrust roller**, **`6 mm` birch C2/C3 stands**, **removable `6 mm` feeder swap sub-plate**, **3-key `3 mm` drill template**, **100% support-free FDM prints (`0 mm²` overhang)**, complete fasteners + **flat M3/M5 washers** (**zero heat-set inserts**), **`22` laser DXFs** (`21/22` fit `400 × 300 mm`), STEP AP242, a CAD-derived interactive BOM with **`Used` vs `Order` spare-pack quantities**, offline **part & in-machine locator SVG thumbnails**, zoom modal & **3D viewer `?focus=` deep-links** (`463–466 €` exact / `490–498 €` order with spares / `396–399 €` EU packs / `373–376 €` optional cuts `[E]`), an offline WebGL 2 viewer (`v0.12.0` badge, mobile double-tap recenter, `Center` button, **`Helical angle` slider**, mobile DPR layout fix), and **200 automated checks (0 warnings)**. Browse online via [GitHub Pages](https://donmerendolo.github.io/tinysorter/) (3D viewer, BOM, DXFs & repo link).

## What it is

After a practice or competition season, a robotics team ends up with a tub of mixed pieces. `tinysorter` aims to put each part back where it belongs: pour pieces into a hopper, singulate them one by one, photograph and identify them, and drop each into its bin.

It builds on [Sorter V2](https://github.com/basicallysource/sorter-v2) by **Basically Technologies LLC and its community contributors**, which already sorts thousands of pieces reliably. The core question is how much simpler and cheaper the surrounding machine can be without breaking what already works.

The project has two goals:

1. **A machine a team can afford, assemble and maintain.**
2. **A public experiment in multi-agent physical engineering.** We log what AI agents get right, what humans have to catch, and what still demands hands-on prototyping. See the [methodology](docs/agents/methodology.md).

## The idea: rotate the bins, not the chute

![Hand-drawn sketch. Top: Sorter V2 hex tower with an arrow pointing to tinysort, a round bin drum beside an aluminum frame. Bottom: cross-section showing the central shaft, removable bins, vertical drop chute with four flaps, and bottom level for larger parts](docs/concepts/idea-tinysorter.png)

*Handwritten labels in the original Spanish sketch:* **"estructura de aluminio extruido"** (extruded aluminum frame) · **"piezas funcionales no son estructurales"** (functional parts are not structural) · **"compartimentos que se pueden quitar y diseño ergonómico"** (removable compartments with ergonomic design) · **"nivel para piezas más grandes"** (level for larger parts).

In Sorter V2, an active chute spins inside a static tower carrying servos, PCBs and flexing ribbon cables. Here we flip it: **the passive bin drum rotates on a central 2020 aluminum shaft while the drop chute, flaps, servos, feeder, cameras and all wiring stay completely fixed**.

1. V2's untouched 80 mm C-channels singulate pieces and drop them down a fixed vertical chute.
2. A **NEMA 17** base motor (`9.4:1` GT2, `2.37×` margin at `180° / 3 s`, limit current to ~65%) turns the drum the shortest way round (continuous 360°, no hard stop) to line up the right bin column.
3. One fixed-servo flap opens for that level and guides the piece into its bin.
4. If no flap opens, the piece drops into the rotating multi-sector bottom level for larger `49–80 mm` parts (and fallback discards).

The current baseline is **2 upper small-part levels + 1 rotating bottom level (`2+1`)** with a **24-slot (15°) combinable bin grid**, modeled in CAD as **`2 × (8 × 45°)` upper levels + `1 × (12 × 30°)` `Ø600` bottom ring = 28 laser-cut 3 mm birch plywood bins** (with `3+1` = 36 bins still parametrically supported and tested). See the [one-page sketch PDF](docs/concepts/idea-tinysorter.pdf), the [CAD README](cad/README.md), the [physics and cost analysis](docs/research/03-inverted-drum-architecture-and-cost.md) and [ADR 0002](docs/adr/0002-inverted-drum-architecture.md).

## Real-data validation

We analyzed **7,200 real pieces** from 13 anonymized competitive LEGO robotics attachment designs alongside **286,682 pieces** from 584 official Rebrickable sets ([document 04](docs/research/04-part-distributions-and-bin-sizing.md)):

- **93.3% of real attachment pieces pass V2's untouched 80 mm C-channels** (90.4%–97.6% across SPIKE Prime, FLL Challenge, Technic and System cohorts).
- Only **4.2%** exceed 80 mm by count—278 of 300 are straight 1×11, 1×13 and 1×15 beams, easy to pull out by hand—though they represent 22% of bulk volume.
- **67.1%** of pieces are black or gray; **Light Bluish Gray (19.9%)** sits just **ΔE 2.4** from V2's ash-gray (`#9B9EA0`) channels, so camera tests should include ≥50% black/light-gray pieces and compare Nardo gray (`#757575`).

## Who it is for

- **Educational robotics:** FIRST LEGO League (FLL) teams, the upcoming [LEGO League](https://education.lego.com/en-us/lego-league/program-update/) (starting August 2027), WRO teams building with LEGO, and school clubs.
- **Personal and hobby builders.**
- **Out of scope:** commercial BrickLink shops and paid sorting services built on V2-derived designs or software, unless licensed by Basically Technologies LLC. See [ATTRIBUTION.md](ATTRIBUTION.md).

| | Sorter V2 | `tinysorter` (`2+1` baseline) |
|---|---|---|
| Target use | High-volume sorting | Team sets, attachments and hobby collections |
| What rotates | Active chute with servo, PCB and ribbon per layer | Passive bin drum on a rotating 2020 shaft (nothing electrical) |
| Rotation | 350° max, hard stop | Continuous 360°, shortest path |
| Levels & bins | 12 or 18 per layer, up to 10 layers | **2+1 levels**, **28** modular bins (`2 × 8×45° + 12×30°` at `Ø600`; `3+1` tested) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **1.16 m** with C1 (**0.76 m** seat with short lift-off helical cartridge) |
| Computer | Dedicated Orange Pi 5 | Existing laptop |

## The seven design principles

1. **Separate function from structure.** Straight-cut 2020 aluminum extrusion and flat boards carry loads. Only small functional parts are 3D printed.
2. **Reduce what moves.** One base stepper (NEMA 17, sharing a 5-pack with C2–C4 and the helical cartridge) and one fixed servo per upper level.
3. **Nothing moving on something moving.** Zero wires, sensors or actuators rotate.
4. **Keep the proven singulation core.** V2's 80 mm C-channels stay untouched (93.3% pass rate on real designs).
5. **Load from below without shear gaps.** Test a rigid rotating short helical drum (flat-pack rolled or polygonal stave barrel) to replace C1—pieces either climb or fall back with zero moving-vs-fixed shear gap on unsorted LEGO. Neither substitutes for an 80 mm pre-sort gauge.
6. **Make it compact.** `2+1` levels, wide base covering the drum, and new parts sized for `235 × 235 mm` hobby beds. With laser-cut C2/C3 stands, only V2's three `240 mm` stators exceed `235 × 235 mm` (down from 8 parts in stock C1–C4).
7. **Simple parts, cheap processes.** Straight cuts, two screw sizes (M3 and M5), no heat-set inserts in new parts, cardboard or hybrid bins, and direct non-Amazon suppliers.

## Estimated cost

| Configuration | Bins | Whole-pack catalog benchmark (all new) | Per bin | Smart non-Amazon / reuse |
|---|---:|---:|---:|---:|
| Sorter V2, 1 layer | 12 or 18 | 1,568 USD · 1,728 EUR | 131–87 USD · 144–96 EUR | 983 USD · 1,051 EUR (reuse) |
| Sorter V2, 3 layers | 36 or 54 | 1,915 USD · 2,125 EUR | 53–35 USD · 59–39 EUR | 1,272 USD · 1,373 EUR (reuse) |
| Session 1 tier A (1 layer) | 12 | 601 USD · 647 EUR | 50 USD · 54 EUR | 345 USD · 378 EUR (reuse) |
| Drum `4+1`, Economy (catalog) | 30 | 647 USD · 705 EUR | 21.6 USD · 23.5 EUR | 437 USD · 468 EUR (reuse) |
| Drum `4+1`, Ergonomic (catalog) | 40 | 876 USD · 999 EUR | 21.9 USD · 25.0 EUR | 629 USD · 697 EUR (reuse) |
| **`3+1` NEMA 23, smart EU/global sourcing** `[E]` | **32 or 40** | **~310–350 EUR** *(all new, VAT incl.)* | **~8–11 EUR** | *~240–280 EUR (optimistic stretch: reuse + group buy)* |
| **CAD `v0.12` `2+1` BOM** (`c1_c4` / `stave_helical`, [interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html)) `[E]` | **28** | **463–466 EUR** *exact* · **490–498 EUR** *with spares* *(incl. washers, guard & certified PSU)* | **~17 EUR** | **396–399 EUR** *(EU packs/kits; **373–376 EUR** with optional cuts; certified PSU non-negotiable)* |

- The **whole-pack catalog benchmark** reproduces V2's buying assumptions (often Amazon-heavy whole packs) for apples-to-apples comparison. USD excludes tax; EUR includes 21% VAT. Estimates carry ±20% error and exclude printer, tools and shipping.
- The **smart EU/global sourcing** estimate replaces Amazon links with StepperOnline, Motedis, TME/Reichelt (certified Mean Well 24 V 120 W PSU), official AliExpress/LCSC modules, local cut sheet goods and bulk ~11 EUR/kg PLA. The ~240–280 EUR stretch scenario requires existing offcuts/filament and group buying across 2–3 teams and is **not** a baseline promise.
- Line-by-line breakdown and vendor-bias audit: [document 03, section 12](docs/research/03-inverted-drum-architecture-and-cost.md#12-what-it-costs-and-why).

## Where to start reading

| If you want to… | Read |
|---|---|
| Run the bench tests, kerf calibration and `2+1` cut list | [Prototyping 01 · Bench tests & first cuts](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Explore the parametric CAD, DXFs and offline viewer | [`cad/README.md`](cad/README.md) |
| See the proposed architecture and remaining open items | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Understand the physics, bulk loaders, electronics and real BOM | [03 · Inverted drum: architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Check real LEGO part sizes, colors and bin sizing | [04 · Real part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Understand Sorter V2 under the hood | [01 · Technical and cost audit of Sorter V2](docs/research/01-sorter-v2-audit.md) |
| Read the earlier 1-layer proposal | [ADR 0001](docs/adr/0001-fll-scope-and-design-principles.md) and [02 · Design principles and cost impact](docs/research/02-design-principles-and-cost-impact.md) |
| Follow session-by-session progress | [Devlog 001](docs/devlog/001-kickoff-and-research.md), [002](docs/devlog/002-inverted-drum-concept-and-redesign.md), [003](docs/devlog/003-parametric-cad-v01-to-v03.md), [004](docs/devlog/004-cad-v04-manufacturable-detail.md), [005](docs/devlog/005-cad-v05-two-plus-one-and-split-chute.md), [006](docs/devlog/006-cad-v06-hub-dxf-and-belt-tensioner.md), [007](docs/devlog/007-cad-v07-fasteners-fillets-and-bom.md), [008](docs/devlog/008-cad-v08-five-feeder-comparison.md), [009](docs/devlog/009-cad-v09-short-helicals-support-free-and-packs.md), [010](docs/devlog/010-cad-v10-bom-thumbnails-and-viewer-focus.md), [011](docs/devlog/011-cad-v11-shingle-staves-6mm-stands-and-modular-plate.md) and [012 · CAD v0.12](docs/devlog/012-cad-v012-nema17-drum-involute-gear-washers-and-mobile-viewer.md) |
| Track the multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Check licenses, credits and commercial limits | [ATTRIBUTION.md](ATTRIBUTION.md) |

## Repository layout

```text
tinysorter/
├── README.md
├── ATTRIBUTION.md      credits, licenses and commercial-use limits
├── cad/                parametric build123d model (uv, tests, DXF & offline viewer; cad/out/ gitignored)
├── docs/
│   ├── concepts/       original hand-drawn concept sketch (PDF + PNG)
│   ├── research/       V2 audit, 7 principles, inverted drum, part distributions
│   ├── adr/            architecture decision records
│   ├── prototyping/    v0.6 physical bench tests, kerf calibration and cut list
│   ├── devlog/         session logs
│   └── agents/         multi-agent methodology and verification gates
├── reference/          local only (gitignored): basicallysource repos, CAD & CSV scripts
├── step/               local only (gitignored): manually exported Onshape AP242 STEPs
└── private/            local only (gitignored): private team Studio designs (never published)
```

## Recreating the reference material

Only needed to reproduce the audit. Requires Git, `curl` and `unzip` (Git Bash works on Windows).

**1. Repositories** at the audited commits:

```bash
mkdir -p reference/cad/stl-v2 step
while read -r repo commit; do
  git clone "https://github.com/basicallysource/$repo.git" "reference/$repo"
  git -C "reference/$repo" checkout --quiet "$commit"
done <<'EOF'
sorter-v2 767e94b1789fe7e40f5cbba011f35b667406f727
sorter f4a5680cbf1bf9b47c0db270ad34de6c70205d50
sorter-wiring dc1e1ad0ba536c92e7f3e2607d486399fb08bfd3
foldable-bin-generator faa5ea66f8225fc7ef64875f9258972a6e69794f
yolo-trainer 6a41a99075d665fd673483a6b266dc3df6817733
labeler caf98ef6a98b05f7329b99941baf91093831d68e
EOF
```

**2. STL parts** (107 files from V2's public catalog):

```bash
curl -L -o reference/cad/stl-v2.zip https://assets.basically.website/sorter-parts/all-parts-plain-86c69895209f.zip
unzip -q reference/cad/stl-v2.zip -d reference/cad/stl-v2
```

**3. STEP CAD files.** Open each document in a browser and export manually as STEP AP242. Do not automate this: [Onshape's API terms](https://onshape-public.github.io/docs/auth/limits/) forbid automated data extraction from public documents.

| Onshape document | Filename in `step/` |
|---|---|
| [001 · Main](https://cad.onshape.com/documents/9137894c36f07dfc4dea695d/w/dde194facf5a22be951251c3/e/f2836f5be58758df6057b7e8) | `0001_Main.step` |
| [100 · Distribution System](https://cad.onshape.com/documents/a4a1965bbaf3a15aff2b13ed/w/5eef5fa43d2d793c7ea14aeb/e/028bf07f733fb0aee8935b55) | `000_distribution_system_reference_assembly.step` |
| [200.2 · Interface Layer](https://cad.onshape.com/documents/36d65973fe08f685f790dc8b/w/63d9095d8167813360e7753c/e/5601c85033b1138a18f935d9) | `000_interface_layer_assembly.step` |
| [302 · C-Channel](https://cad.onshape.com/documents/60aa51fc61d18f2155b99910/w/95f28d157e2e06c115b488fe/e/66109ce96b305bf318354f93) | `01_c_channel.step` |
| [400 · Electronics](https://cad.onshape.com/documents/d8339d00eaef603e65e5e050) | `Orange Pi 5 Pro housing.step` |
| [Support block for stepper](https://cad.onshape.com/documents/238eb36f4ee3382c5a50a32b) | `Chute stepper support block.step` |

Export the first four twice: once regularly, and once with hidden parts included (prefixed `with_hidden_`). That is essential for `01_c_channel`, whose regular export omits both stator and rotors. Onshape documents continue to evolve; newer exports may differ from our 23 December 2026 snapshots.

## Attribution and licenses

`tinysorter` studies and adapts the work of **Basically Technologies LLC** and the `basically Sorter` community contributors. It is an independent project—not affiliated with or endorsed by Basically, the LEGO Group, FIRST or WRO.

- V2 hardware and documentation are licensed under **CC BY-NC-SA 4.0**. V2 software uses **MIT + Commons Clause**.
- Personal, educational and robotics-team use is permitted. Selling machines, charging for sorting or running a V2-derived machine inside a commercial BrickLink shop requires a commercial license from Basically Technologies LLC.
- Original content in this repository does not declare a license yet; that is one of the [open questions](docs/adr/0002-inverted-drum-architecture.md#open-questions).

Full details, including Rebrickable and LDraw credits, are in [ATTRIBUTION.md](ATTRIBUTION.md).
