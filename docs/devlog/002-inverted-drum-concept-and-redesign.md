# Devlog 002 · Inverted drum, real part data and English unification

Date: 2026-12-24. Phase: pre-CAD research.
Orchestrator: Orchestrator (Neon). Executors: Claude Opus 5.6 (analysis + 4 translated files), Orchestrator (Neon) with explicit owner approval (remaining 8 files after Opus rate limit).

**Summary.** A [one-page sketch](../concepts/idea-tinysorter.pdf) inverted the architecture: rotate the passive bin drum instead of the chute. Physics, cost checks and a 7,200-piece real-data study ([document 04](../research/04-part-distributions-and-bin-sizing.md)) back it up. After owner refinements (`3+1` levels, rotating 2020 shaft, NEMA 23, 24-slot modular grid, non-Amazon EU/global sourcing at **~310–350 EUR** all new `[E]`), the entire repository was unified in English and audited. Nothing has been physically built or tested yet.

![Inverted drum sketch](../concepts/idea-tinysorter.png)

## What we did

1. **Parsed the concept sketch.** Verified the PDF held zero personal metadata, rendered the PNG and logged its open readings.
2. **Modeled the drum and drop chute.** Checked mass, inertia, torque, imbalance, shaft bending and bounce (`4+1` modeled; `3+1` added). A 2020 gantry beam slashes bending from 2.1 mm to 0.13 mm.
3. **Tested the helical tube mathematically.** Sagitta math shows it rejects wide frames and plates, **not** long 1D beams, and rubber climbs instead of sliding. Added the owner's **tilted open spiral cone** (~30–40°) as a co-candidate.
4. **Analyzed real part distributions ([document 04](../research/04-part-distributions-and-bin-sizing.md)).** Parsed 13 anonymized competitive robotics attachment designs (7,200 pieces) and compared them against 584 official Rebrickable sets (286,682 pieces) using LDraw bounding geometry: **93.3% pass V2's untouched 80 mm C-channels** (90.4%–97.6% publicly), **67.1%** are black or gray, and **Light Bluish Gray (19.9%)** sits just ΔE 2.4 from V2's ash-gray channel.
5. **Audited vendor markups and licensing.** Counted **150 Amazon links out of 226 vendor URLs (66.4%)** in V2's catalog, rebuilt a realistic non-Amazon EU/global estimate (**~310–350 EUR** all new `[E]`, with ~240–280 EUR noted only as an optimistic stretch scenario), and verified in `sorter-v2` git history (2,565 non-merge commits) and license files that **`Basically Technologies LLC`** is the licensor with substantial community contributions (Spencer Hubert 1,591, balloon/basically-balloon 490, Marc Neuhaus 328, plus others).
6. **Unified the repository in English.** After Claude Opus 5.6 hit its 5-hour Claude API limit mid-translation (4 of 12 files finished on disk: `.gitignore`, `ATTRIBUTION.md`, `01`, `02`), the orchestrator paused without switching providers silently and—with explicit owner permission—finished translating and updating the remaining 8 files directly (`03`, `04`, `ADR 0001`, `ADR 0002`, `Devlog 001`, `Devlog 002`, `methodology.md`, `README.md`).

## Why the architecture changed

In Session 1, agents optimized *inside* V2's rotating-chute paradigm and cut down to one layer to avoid moving parts on moving parts. Total cost dropped, yet cost per bin stayed worse than a 54-bin V2.

The owner stepped outside the paradigm: **flip what moves**. Spinning passive bins keeps every servo, flap, PCB and wire stationary across any number of levels.

## What we measured

No hardware tests yet—only digital parsing, geometry and calculations. Cardboard tests D1–D3 and the hardened P5 camera test come next.

## What we decided

| Decision | Who | ADR |
|---|---|---|
| Adopt the inverted drum (`3+1` levels: 3 upper + 1 rotating multi-sector bottom) | Project owner | [0002](../adr/0002-inverted-drum-architecture.md), `Proposed` |
| Rotating 2020 central shaft + wide base covering the drum | Project owner | 0002 |
| NEMA 23 base motor (~1.8–2.0 A) for vertical-scaling headroom | Project owner | 0002 |
| 24-slot (15°) combinable modular bin grid (`30°`/`45°`/`60°`/`90°`) | Project owner | 0002 |
| Keep V2's 80 mm C-channels untouched (validated by doc 04) | Project owner + data | 0002 |
| Add tilted open spiral cone (~30–40°) alongside helical tube as C1 alternative | Project owner | 0002 |
| Keep control board open; defer software to a later phase | Project owner | 0002 |
| Educational/hobby non-commercial scope; commercial BrickLink shops out of scope | Project owner + license check | 0002, [`ATTRIBUTION.md`](../../ATTRIBUTION.md) |
| Publish only k-anonymized aggregates (`≥3 designs AND ≥5 pieces`) from `/private/` | Project owner | 0002, [04](../research/04-part-distributions-and-bin-sizing.md) |
| Standardize all repository docs, ADRs, devlogs and commits in English | Project owner | 0002 |

## What we corrected

| Starting assumption | What verification showed | Caught by |
|---|---|---|
| "Trommel" | No sieving: internal-helix rotary tube (inverse Archimedes screw) | Project owner |
| 601 USD looked unreasonably high | 30% pack leftovers, +19 USD VAT slip, 41.90 EUR pipe vs 15.70 EUR, and 66.4% Amazon vendor links in V2 | Owner questioned; executor & orchestrator audited |
| Groove rejects all large parts | Selects by second dimension; 1D long beams climb crosswise | Executor |
| ≥100 mm helix pitch | Carries 88–120 mm beams straight up | Executor |
| `>80 mm` parts are unrepresentative | True by count (4.2%), false by volume (22%)—still right to leave C-channels untouched | Executor (doc 04) |
| `30°` bins fit a 90 mm chute window | 93 mm bin mouth vs 96 mm outer window; narrow upper window to 64 mm, grow to Ø450, or use `8×45°` | Executor (doc 04) |
| Bulk LEGO weighs 0.40 kg/L | Loose mixed Technic is 0.25–0.27 kg/L (full `4+1` ≈ 16 kg, not 22 kg) | Executor (doc 04) |
| Commercial BrickLink shops fit easily | Violates V2's CC BY-NC-SA 4.0 / MIT + Commons Clause terms without a license | Executor + orchestrator |
| "Basically" might not be an LLC | Confirmed verbatim: **Basically Technologies LLC** (`basically.website`), unrelated to `basicallytechnologies.com` | Orchestrator |

The full list of errors and process notes lives in the [methodology](../agents/methodology.md#session-2-what-we-observed).

## What required a human

- Seeing the paradigm flaw and drawing the inverted drum.
- Questioning both the catalog price and the Amazon vendor bias.
- Choosing `3+1` right-sizing, rotating 2020 shaft, NEMA 23 headroom and the tilted open spiral cone idea.
- Securing private team files inside `/private/` and setting privacy and English-language rules.
- Authorizing the orchestrator to finish translation directly after Opus hit its 5-hour API rate limit.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (snippet-only prices explicitly flagged) |
| G2 · Calculation | Passed (reproduced V2 942 USD, Session 1 601 USD, Studio 7,200 count, 226 catalog URLs & 2,565 commits) |
| G3 · Disagreements | Passed (8+ corrections in Doc 03 + key catches in Doc 04) |
| G4 · Hygiene | Passed (zero private strings, local paths, emails or broken relative links across all 12 Markdown files) |
| G5 · Reference intact | Passed (`reference/`, `step/` and `private/` gitignored and unmodified) |
| G6 · Audit | Passed (orchestrator checked Opus's 4 translations, vendor/commit counts, privacy regexes and all anchors) |
| G7 · Physical test | Pending (`D1–D3`, `P5` hardened camera test, optional cone/tube test) |

## What remains open

- Eight open questions in [ADR 0002](../adr/0002-inverted-drum-architecture.md#open-questions) (the first five block final CAD).
- Original-content license for `tinysorter`.
- Real-world physical validation.

## Next steps

1. Answer or accept defaults for ADR 0002 questions 1–5 (especially `64 mm` upper window + `30°` bin vs `8×45°`, and `Ø360` vs `Ø600` bottom ring).
2. Run cardboard bench tests **D1–D3** (chute, bounce with EVA, overlapping lip gap, plus 64 mm window into 30° bin).
3. Run the three doc 04 checks (1 L mixed weight, 0.72 L bin of 3×5 L-beams) and **P5** camera test (≥50% black/Light Bluish Gray; ash gray vs Nardo gray).
4. Prototype the tilted open spiral cone and/or internal-helix tube in parallel if lower loading height (~0.74 m vs 1.17 m) is desired.
5. Accept or revise ADR 0002 and start first CAD.
