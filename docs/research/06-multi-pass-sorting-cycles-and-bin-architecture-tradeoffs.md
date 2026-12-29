# 06 · Multi-pass sorting cycles and bin architecture trade-offs

Date: 2026-12-30. Phase: research / Phase-1 architecture trade-off. Quantifies how many passes, drum cycles, bin empties, and piece-handling steps are needed to sort the private FLL robotics corpus—under both **Complete Information (CI)** (full inventory known before sorting starts) and **Incomplete Information (II / blind)** (real-world sorting with pieces arriving in random order)—across `18` machine configurations plus `4` extra dense `Ø430` bin grids. Complements [document 04](04-part-distributions-and-bin-sizing.md), [document 05](05-desktop-compact-feasibility-and-review-findings.md), and [ADR 0003](../adr/0003-desktop-compact-architecture.md).

**Evidence tags**

- `[F]`: read directly in a file, published catalog, or URL.
- `[C]`: calculated directly from repository geometry, CAD envelopes, Rebrickable metadata, or simulation outputs.
- `[E]`: engineering estimate (assumptions stated explicitly).
- `[M]`: physically measured (none yet in this document; bench tests **B1–B5** remain pending).

**Privacy rule.** All statistics derived from the private team LEGO corpus remain strictly aggregate (`13` designs, `7,200` pieces, `150` unique part refs, `52` families, `394` part+color combinations); no private filenames, design names, part lists, or per-design inventories appear here.

## 1. Executive summary

![Pareto scatter plots comparing machine height H_top against operator effort in drum cycles (DC) across 15 tinysorter variants for the full 7,016-piece corpus (138 exact shapes, blind B3m2) and weekly single attachments (~69 shapes, blind B1), with off-scale callouts for 1lvl tiny Ø380, Sorter V2 reference lines, and highlighted sweet-spot candidates 3lvl Ø380 f45 and 3lvl Ø430 f42](../images/research-06-architecture-pareto.png)

| Question | Answer | Evidence |
|---|---|---|
| **Does incomplete information hurt much?** | **No, once dynamic claiming is used.** Pass 1's camera records every piece landing in mixed overflow bins, so **Pass 2+ is always Complete Information**. Blind dynamic claiming (`B1: t=1, m=1`) stays within `+1.7%` `d` of CI optimum for `49` families on `3lvl` (`1.039` vs `1.021`), `+10.2%` for `138` shapes (`1.301` vs `1.181`), and adds only `+0.9` drum cycles on families (`7.9` vs `7.0`) `[C]`. | §3, §4 |
| **Static radix or public priors?** | **Both lose badly.** Static radix nearly doubles piece passes (`d = 1.868`–`2.000`, `12`–`31` runs). Pre-seeding bins from a public SPIKE+Technic 2022–2026 prior (`76` families, `695` refs, `54,357` pcs) performs worse than 100% blind dynamic claiming (`d = 1.064` vs `1.039` on families, `DC = 12.0` vs `7.9`) `[C]`. | §3 |
| **3-level (`8+12+16`) vs 2-level (`8+16`)?** | **3 levels dominate.** `8+12+16` incurs **`0.000%` size-tier penalty** relative to unconstrained optimal Huffman depth/cardinality (`d = 1.021 / 1.181 / 1.391` for fam / shapes / shape+color) and cuts total runs roughly in half vs 2 levels (`4 → 2` fam, `7 → 4` shapes, `21 → 12` shape+color) `[C]`. | §4 |
| **6-top (`6+12+16`) or wide-L2 (`8+8+16`)?** | Both sacrifice top/mid-tier radix and push `382` shape+color CI runs from `12` up to `17` (`6-top`) or `13` (`wide-L2`), and family runs from `2` up to `3` `[C]`. | §4 |
| **Where is the `front_height` elbow?** | **`42 mm` on `Ø430`, `45 mm` on `Ø380`.** Raising `v0.25 Ø430` from `42 → 50 mm` adds **`+24 mm` height (`808 → 832 mm`)** for **`0` fewer CI drum cycles** on families (`7.0 → 7.0`), only `1.0` fewer on shapes (`10.0 → 9.0`), and `−0.9` blind cycles `[C]`. | §6 |
| **Tiny (`Ø380`) vs spacious (`Ø430`)?** | **`3lvl Ø380 f45`** (`~530 × 475 × 816 mm`) matches `v0.25 Ø430` in `d` and `R`, gives `0.08` empties/attachment (`1.85` vs `1.77` DC), and matches `v0.24 Ø430` on full 13-attachment cleanouts (`9.1` vs `9.0` CI DC). Choose **`3lvl Ø430 f42`** (`~580 × 525 × 808 mm`, `chute 0°`) only if zero empties/attachment, `100%` `1×15` yaw clearance, and `5×7` frames in L2 matter more than footprint `[C]/[E]`. | §6 |
| **Single-attachment weekly batch** (`~540` pcs, `1.56 L`) | On `3lvl`, sorting by **family** takes **`~1.8`–`2.2` drum cycles (`~1.7` h at `5.5 PPM`)** and `0.00`–`0.38` bin empties; sorting by **exact shape** takes **`~2.4`–`2.9` drum cycles (`~1.8`–`2.0` h)** `[C]/[E]`. | §5 |

## 2. Dataset, size tiers, and bin volume model

### 2.1 Private corpus breakdown and `ext` tiers `[F]/[C]`

Computed from `reference/rebrickable/data/{part_categories,parts,part_relationships}.csv.gz` joined with cached 3D bounding-box diagonals (`ext`, per [document 04](04-part-distributions-and-bin-sizing.md)) across the private team sample:

- **Full corpus:** `13` designs, `7,200` pieces, `150` unique part refs, `52` families (`part_type`), `394` part+color combinations, `20.50 L` estimated bulk volume `[C]/[E]`.
- **Rigid pass-through (`ext <= 120 mm`):** **`7,016` pieces (`97.4%`), `20.33 L`**. Excluded: `45` rubber pieces, `138` chain elements, and `1` rigid piece `> 120 mm` `[C]`.
- **Size-tier routing (`ext` 3D vertex diagonal):**
  - 3-level split: `L1` (`ext > 64 mm`), `L2` (`40 < ext <= 64 mm`), `L3` (`ext <= 40 mm`).
  - 2-level split: `L1` (`ext > 40 mm`), `L2` (`ext <= 40 mm`).
- **Single-attachment batch stats** across the `13` anonymized designs (`min / median / mean / max`):
  - Passing rigid pieces: `68 / 637 / 539.7 / 793` `[C]`
  - Families (`part_type`): `24 / 39 / 37.8 / 44` `[C]`
  - Exact shapes (`part_ref`): `26 / 71 / 69.0 / 88` `[C]`
  - Bulk volume (L): `0.23 / 1.93 / 1.56 / 2.37` `[E]`

| Granularity | Total cats | `L1` (`>64 mm`) | `L2` (`40–64 mm`) | `L3` (`<=40 mm`) | 2-lvl `L1` (`>40`) / `L2` (`<=40`) | `1`-pc / `<=5`-pc cats | Top-5 category vols (L) |
|---|---:|---|---|---|---|---|---|
| **Families (`part_type`)** | `49` | `15` (`745` pcs, `10.6%`, `8.02 L`) | `10` (`1,247` pcs, `17.8%`, `6.34 L`) | `24` (`5,024` pcs, `71.6%`, `5.97 L`) | `25` (`1,992` pcs, `14.36 L`) / `24` (`5,024` pcs, `5.97 L`) | `1` / `6` | `[2.46, 2.17, 1.68, 1.26, 1.26]` |
| **Exact shapes (`part_ref`)** | `138` | `21` (`531` pcs, `7.6%`, `7.37 L`) | `23` (`696` pcs, `9.9%`, `4.75 L`) | `94` (`5,789` pcs, `82.5%`, `8.21 L`) | `44` (`1,227` pcs, `12.12 L`) / `94` (`5,789` pcs, `8.21 L`) | `20` / `49` | `[2.46, 2.17, 1.26, 1.26, 1.03]` |
| **Shape + color (`ref+color`)** | `382` | `75` (`531` pcs, `7.37 L`) | `56` (`696` pcs, `4.75 L`) | `251` (`5,789` pcs, `8.21 L`) | `131` / `251` | `82` / `215` | `[1.26, 1.20, 0.79, 0.77, 0.72]` |

### 2.2 Alternative bin angular widths and `1×15` radial spare `[C]`

Inner front chord and radial `1×15` beam clearance (computed geometrically from `r_bin`):

| Drum | `6×60°` | `7×51.4°` | `8×45°` | `10×36°` | `12×30°` | `14×25.7°` | `16×22.5°` | `18×20°` |
|---|---|---|---|---|---|---|---|---|
| **`Ø380`** (`r_bin = 186.5 mm`) | `173.3 / +12.9` | `149.6 / +14.6` | `131.2 / +15.7` | `104.5 / +8.9` | `86.2 / +11.9` | — | `63.0 / +14.9` | `55.2 / +15.8` |
| **`Ø430`** (`r_bin = 211.5 mm`) | — | — | `150.3 / +40.2` | `119.9 / +32.6` | `99.2 / +36.0` | `84.1 / +38.1` | `72.8 / +39.4` | `63.9 / +40.4` |

*(Format: inner front chord mm / radial `1×15` spare mm.)*

### 2.3 Usable bin volumes (`cone ∪ flat_slab`) and heights `[C]`

All simulation runs below use the unified `cone ∪ flat_slab` usable bin volume with `repose_deg = 25°`, `front - 4 mm`, and `wall - 8 mm` (note: this yields slightly higher totals than the pure drop-cone `bin_litres` reported in `README.md` for `v0.25`, e.g., `0.726 / 0.488 / 0.365 L` vs `0.68 / 0.48 / 0.36 L`; flat-fill totals are listed separately in §6).

| Variant | Bins (`K`) | `V_use` per bin by level (L) | Total `V_use` (L) | `H_top` / `load_h` (mm) |
|---|---:|---|---:|---|
| `1lvl tiny Ø380 (8×45°, f50)` | `8` | `[0.528]` | `4.22` | `552 / 426` |
| `2lvl tiny Ø380 (8+16, v0.22)` | `24` | `[0.408, 0.279]` | `7.73` | `667 / 541` |
| `2lvl tiny Ø380 (8+16, f54)` | `24` | `[0.571, 0.284]` | `9.11` | `683 / 557` |
| `2lvl Ø430 (8+16, v0.24 f39/53)` | `24` | `[0.568, 0.389]` | `10.77` | `667 / 541` |
| `2lvl Ø430 (8+16, v0.25 f54)` | `24` | `[0.784, 0.395]` | `12.59` | `683 / 557` |
| `3lvl Ø380 6-top (6+12+16, v0.23)` | `34` | `[0.449, 0.247, 0.192]` | `8.73` | `787 / 661` |
| `3lvl Ø380 (8+12+16, v0.22 f34)` | `36` | `[0.354, 0.247, 0.192]` | `8.87` | `784 / 658` |
| `3lvl Ø380 (8+12+16, f45)` | `36` | `[0.474, 0.320, 0.240]` | `11.47` | `816 / 690` |
| `3lvl Ø390 7-top (7+12+16, f44)` | `35` | `[0.551, 0.336, 0.253]` | `11.94` | `815 / 689` |
| `3lvl Ø430 (8+12+16, v0.24 f34)` | `36` | `[0.496, 0.349, 0.273]` | `12.52` | `785 / 659` |
| `3lvl Ø430 (8+12+16, f42)` | `36` | `[0.611, 0.420, 0.319]` | `15.03` | `808 / 682` |
| `3lvl Ø430 (8+12+16, v0.25 f50)` | `36` | `[0.726, 0.488, 0.365]` | `17.50` | `832 / 706` |
| `3lvl Ø430 6-top (6+12+16, f50)` | `34` | `[0.937, 0.488, 0.365]` | `17.32` | `834 / 708` |
| `3lvl Ø430 wide-L2 (8+8+16, f50)` | `32` | `[0.726, 0.743, 0.365]` | `17.59` | `831 / 705` |
| `4lvl Ø380 (8+12+16+16, f34)` | `52` | `[0.354, 0.247, 0.192, 0.192]` | `11.94` | `923 / 797` |
| `4lvl Ø430 (8+12+16+16, f42)` | `52` | `[0.611, 0.420, 0.319, 0.319]` | `20.14` | `954 / 828` |
| `2lvl Ø430 dense (8+18, f54)` *(area-scaled)* | `26` | `[0.784, 0.351]` | `12.59` | — |
| `3lvl Ø430 dense (8+12+18, f50)` *(area-scaled)* | `38` | `[0.726, 0.488, 0.324]` | `17.50` | — |
| `3lvl Ø430 dense (8+14+18, f50)` *(area-scaled)* | `40` | `[0.726, 0.418, 0.324]` | `17.50` | — |
| `3lvl Ø430 radL1 (10+14+18, f50)` *(area-scaled)* | `42` | `[0.581, 0.418, 0.324]` | `17.50` | — |
| `Ref: Sorter V2 1-lvl (18)` | `18` | `[0.850]` `[E]` | `15.30` | `1130` `[F]` |
| `Ref: Sorter V2 3-lvl (54)` | `54` | `[0.850, 0.850, 0.850]` `[E]` | `45.90` | `1450` `[F]` |

## 3. Algorithms, metrics, and online policy comparison

![Grouped horizontal bar charts comparing Complete Information optimal against blind dynamic claiming (B3m2 and B1), a public SPIKE+Technic prior, and naive static radix on v0.25 Ø430 for piece-pass multiplier d with hours at 5.5 PPM and total drum cycles DC across 3-level families, 3-level shapes, and 2-level shapes](../images/research-06-complete-vs-blind-policies.png)

### 3.1 Metrics definition

- **`d`** *(piece-pass multiplier)*: average number of times each piece passes through the feeder/camera (`sum(pieces fed) / N`). At an illustrative `5.5 PPM` `[E]` throughput, the full `7,016`-piece corpus takes **`21.3 h × d`** `[C]` and a mean single attachment (`539.7` pcs) takes **`1.64 h × d`** `[C]`.
- **`R`** *(runs)*: total feeder passes needed (`1` initial pass + every subsequent pass re-feeding one mixed overflow bin).
- **`Emp`** *(bin empties)*: mid-run empties triggered when a single pure or mixed bin reaches its usable volume `V_use` (overflow spills into a new run/empty rather than overfilling).
- **`DC`** *(drum cycles)*: total human interventions to load/unload a full drum or re-feed a batch of bins (captures real operator effort better than `R` alone when multiple small overflow bins can be packed together on Pass 2+).

### 3.2 Complete vs incomplete information (online policies) `[C]`

Because the camera classifies and logs **every piece** dropped into each mixed overflow bin during Pass 1, **incomplete information only affects Pass 1**. Pass 2 and all subsequent passes always execute with **Complete Information** using exact bin contents and exact `V_use`.

Tested online Pass-1 policies on `v0.25` (`Ø430`, `N = 7,016` pieces, uniform random arrival):

- **CI OPT:** exact offline optimal tier-constrained tree (lower bound).
- **`B1 (t=1, m=1)`:** blind dynamic claiming — first `K - m` distinct categories to arrive claim their own bin (`t` = sightings required before claiming a dedicated bin); remaining categories share `m` mixed overflow bin(s) on their tier (or L1 overflow for cross-tier piggybacking).
- **`t=2..5, m=1`:** delayed claiming (waits until a category is seen `t` times, avoiding wasting dedicated bins on rare singletons at the cost of extra Pass-1 overflow volume).
- **`m=2` (`t=1` or `t=3`):** reserves `2` mixed overflow bins so Pass 1 partitions late/unclaimed pieces into two smaller bins (note: `B3m2` reserves 2 mixed bins with `t=3`).
- **`Public-prior + t=1`:** pre-allocates bins using a public prior (`76` families, `695` refs, `54,357` pcs from SPIKE + Technic 2022–2026 `[F]`) before dynamic claiming handles unseen categories.
- **`Static radix`:** fixed hash/radix assignment with no dynamic claiming or online adaptation.

| Dataset / Machine | CI OPT `(d, R, Emp, DC)` | `t=1, m=1` | `t=2, m=1` | `t=3, m=1` | `t=5, m=1` | `t=1, m=2` | `t=3, m=2` | `Public-prior + t=1` | `Static radix` |
|---|---|---|---|---|---|---|---|---|---|
| **`49` fam · `3lvl`** | `1.021, 2.0, 28.0, 7.0` | `1.039, 2.1, 29.1, 7.9` | `1.035, 3.0, 28.8, 8.5` | `1.041, 3.0, 28.0, 8.5` | `1.051, 3.0, 27.1, 8.2` | `1.046, 3.0, 28.1, 8.1` | `1.045, 3.0, 27.8, 8.5` | `1.064, 3.0, 30.7, 12.0` | `1.868, 13.0, 32.0, 20.0` |
| **`49` fam · `2lvl`** | `1.148, 4.0, 24.0, 9.0` | `1.212, 4.0, 27.6, 15.4` | `1.187, 5.0, 26.6, 15.0` | `1.182, 5.0, 26.6, 15.1` | `1.183, 5.0, 25.6, 14.5` | `1.216, 4.0, 27.6, 13.7` | `1.175, 6.0, 27.1, 14.3` | `1.250, 4.0, 30.3, 19.4` | `1.884, 12.0, 28.9, 20.1` |
| **`138` shapes · `3lvl`** | `1.181, 4.0, 26.0, 9.0` | `1.305, 4.0, 32.8, 15.2` | `1.264, 5.0, 30.1, 14.3` | `1.260, 5.0, 28.9, 13.6` | `1.268, 5.0, 28.2, 13.1` | `1.270, 5.0, 30.4, 13.2` | `1.232, 5.1, 28.4, 12.0` | `1.289, 4.0, 36.4, 20.7` | `1.998, 31.0, 27.0, 36.0` |
| **`138` shapes · `2lvl`** | `1.321, 7.0, 22.0, 11.0` | `1.511, 7.0, 31.2, 22.4` | `1.470, 8.0, 28.3, 21.0` | `1.451, 8.0, 27.7, 20.2` | `1.440, 8.0, 26.2, 19.7` | `1.439, 7.6, 28.9, 17.9` | `1.369, 8.4, 25.8, 16.1` | `1.542, 7.1, 38.7, 29.9` | `2.000, 26.0, 27.0, 32.3` |

*(Minor rounding/seed differences of `±0.004` `d` vs §4 reflect separate Monte Carlo batches across the policy ablation and 18-machine sweep.)*

**Key policy findings:**

1. **Dynamic claiming beats static radix and public priors `[C]`.** On `3lvl`, `Public-prior + t=1` allocates bins to public SPIKE/Technic categories that are absent or rare in the private corpus, increasing `DC` from `7.9 → 12.0` (families) and `15.2 → 20.7` (shapes) compared to `t=1, m=1`. Static radix nearly doubles `d` (`1.868`–`2.000`) and explodes `R` (`12`–`31`).
2. **Keeping overflow on `L1` beats splitting mixed overflow across `L1 + L3` `[C]`.** In a dedicated tier-split test, creating separate `L1` and `L3` mixed overflow bins strictly worsened run count (`3lvl` fam `t=2`: `4.0` vs `3.0` runs; `138` shapes `t=3`: `7.0` vs `5.0` runs; `2lvl` `138` shapes `t=1`: `11.0` vs `7.0` runs), because pooling overflow lets Pass 2 piggyback small unclaimed categories across tiers.
3. **`t=1, m=1` minimizes runs (`R`), while `t=3, m=2` (`B3m2`) minimizes `d` and `DC` on larger catalogs `[C]`.** For single attachments (`~540` pcs, `R <= 3`), `B1` (`t=1, m=1`) avoids splitting tiny overflows and wins decisively; for the full `7,016`-piece corpus sorted by shape or shape+color, `B3m2` trims `d` (`1.301 → 1.229`) and `DC` (`15.2 → 12.4` on `v0.25 3lvl`).

## 4. Full-corpus sorting simulation (`N = 7,016`, `20.33 L`) `[C]`

![Two-panel chart showing how 9 machine architectures scale across 49 families, 138 exact shapes, and 382 shape+color on the 7,016-piece corpus: left panel plots exact optimal feeder runs (R), right panel plots CI-to-blind sorting time dumbbells in hours at 5.5 PPM aligned with piece-pass multiplier d, highlighting 3lvl Ø380 f45 and 3lvl Ø430 f42](../images/research-06-granularity-comparison.png)

Format per policy cell: **`(d, R, Emp, DC)`**. At `5.5 PPM` `[E]`, total machine sorting time is `21.3 h × d` `[C]`.

### 4.1 `49` families (`part_type`) — 18 machines

| Machine | `CI OPT` `(d, R, Emp, DC)` | `B1` (`t=1, m=1`) | `B3m2` (`t=3, m=2`) |
|---|---|---|---|
| `1lvl tiny Ø380 (8)` | `1.556, 7, 55.0, 28.6` | `1.919, 7.0, 73.1, 50.6` | `1.688, 8.0, 63.7, 38.0` |
| `2lvl tiny Ø380 v0.22` | `1.148, 4, 59.0, 17.1` | `1.211, 4.0, 60.0, 26.4` | `1.166, 5.0, 59.0, 22.7` |
| `2lvl tiny Ø380 f54` | `1.148, 4, 41.0, 13.4` | `1.206, 4.0, 44.9, 20.5` | `1.170, 5.0, 43.4, 16.8` |
| `2lvl Ø430 v0.24` | `1.148, 4, 35.0, 13.2` | `1.208, 4.0, 39.0, 20.5` | `1.169, 5.0, 37.6, 17.2` |
| `2lvl Ø430 v0.25 f54` | `1.148, 4, 24.0, 9.0` | `1.225, 4.0, 28.7, 16.5` | `1.168, 5.0, 26.8, 12.9` |
| `3lvl Ø380 6-top` | `1.044, 3, 64.0, 15.1` | `1.063, 3.0, 65.5, 16.9` | `1.065, 5.0, 64.5, 19.0` |
| `3lvl Ø380 v0.22 f34` | `1.021, 2, 66.0, 13.0` | `1.038, 2.2, 69.6, 15.1` | `1.043, 3.0, 67.2, 15.6` |
| `3lvl Ø380 f45` | `1.021, 2, 46.0, 9.1` | `1.039, 2.1, 48.7, 11.1` | `1.043, 3.0, 48.4, 11.4` |
| `3lvl Ø390 7-top f44` | `1.034, 3, 43.0, 10.0` | `1.047, 3.0, 46.4, 12.2` | `1.052, 4.0, 44.5, 13.5` |
| `3lvl Ø430 v0.24 f34` | `1.021, 2, 42.0, 9.0` | `1.039, 2.0, 44.6, 11.0` | `1.042, 3.0, 44.4, 11.5` |
| `3lvl Ø430 f42` | `1.021, 2, 32.0, 7.0` | `1.040, 2.1, 33.6, 8.8` | `1.043, 3.0, 33.6, 9.4` |
| `3lvl Ø430 v0.25 f50` | `1.021, 2, 28.0, 7.0` | `1.039, 2.1, 29.0, 7.9` | `1.042, 3.0, 28.1, 8.7` |
| `3lvl Ø430 6-top f50` | `1.044, 3, 29.0, 9.0` | `1.061, 3.0, 28.3, 9.4` | `1.063, 5.0, 28.9, 11.6` |
| `3lvl Ø430 wide-L2 8+8+16` | `1.049, 3, 23.0, 6.0` | `1.076, 2.6, 25.7, 8.2` | `1.070, 3.0, 23.0, 7.0` |
| `4lvl Ø380 (52)` | `1.011, 2, 55.0, 9.0` | `1.023, 2.0, 70.0, 15.8` | `1.032, 3.0, 67.5, 16.0` |
| `4lvl Ø430 (52)` | `1.011, 2, 22.0, 5.0` | `1.021, 2.0, 33.5, 8.4` | `1.031, 3.0, 33.3, 9.2` |
| `Ref: V2 1-lvl (18)` | `1.223, 3, 19.0, 14.0` | `1.329, 3.0, 20.0, 14.8` | `1.270, 5.0, 18.6, 13.1` |
| `Ref: V2 3-lvl (54)` | `1.000, 1, 4.0, 2.0` | `1.000, 1.0, 9.0, 3.1` | `1.014, 3.0, 9.0, 5.0` |

### 4.2 `138` exact shapes (`part_ref`) — 18 machines

| Machine | `CI OPT` `(d, R, Emp, DC)` | `B1` (`t=1, m=1`) | `B3m2` (`t=3, m=2`) |
|---|---|---|---|
| `1lvl tiny Ø380 (8)` | `1.777, 20, 57.0, 46.1` | `2.228, 20.0, 77.2, 67.7` | `1.958, 21.0, 67.4, 57.1` |
| `2lvl tiny Ø380 v0.22` | `1.321, 7, 52.9, 19.0` | `1.522, 7.0, 69.4, 42.1` | `1.375, 9.0, 54.7, 26.7` |
| `2lvl tiny Ø380 f54` | `1.321, 7, 36.0, 14.0` | `1.524, 7.0, 48.7, 29.7` | `1.366, 9.0, 39.5, 20.1` |
| `2lvl Ø430 v0.24` | `1.321, 7, 32.1, 13.7` | `1.516, 7.0, 45.6, 30.2` | `1.370, 9.0, 35.9, 21.0` |
| `2lvl Ø430 v0.25 f54` | `1.321, 7, 22.0, 11.0` | `1.515, 7.0, 31.5, 22.7` | `1.375, 9.0, 25.6, 16.9` |
| `3lvl Ø380 6-top` | `1.205, 5, 65.4, 20.2` | `1.336, 5.0, 67.6, 25.5` | `1.250, 7.0, 61.9, 20.9` |
| `3lvl Ø380 v0.22 f34` | `1.181, 4, 62.0, 15.1` | `1.302, 4.0, 76.7, 28.9` | `1.230, 6.0, 67.4, 21.1` |
| `3lvl Ø380 f45` | `1.181, 4, 47.0, 12.1` | `1.298, 4.0, 53.7, 21.3` | `1.229, 6.0, 49.0, 16.5` |
| `3lvl Ø390 7-top f44` | `1.195, 5, 45.0, 13.4` | `1.319, 5.0, 49.7, 21.3` | `1.238, 7.0, 41.7, 16.8` |
| `3lvl Ø430 v0.24 f34` | `1.181, 4, 42.1, 12.0` | `1.302, 4.0, 50.4, 20.8` | `1.231, 6.0, 45.4, 16.1` |
| `3lvl Ø430 f42` | `1.181, 4, 30.0, 10.0` | `1.302, 4.0, 37.5, 17.7` | `1.230, 6.0, 32.8, 14.0` |
| `3lvl Ø430 v0.25 f50` | `1.181, 4, 26.1, 9.0` | `1.301, 4.0, 32.7, 15.2` | `1.229, 6.0, 27.4, 12.4` |
| `3lvl Ø430 6-top f50` | `1.205, 5, 27.0, 12.0` | `1.329, 5.0, 27.7, 14.8` | `1.249, 7.0, 25.4, 13.7` |
| `3lvl Ø430 wide-L2 8+8+16` | `1.216, 5, 26.0, 10.0` | `1.364, 5.0, 30.9, 17.3` | `1.262, 7.0, 24.7, 13.4` |
| `4lvl Ø380 (52)` | `1.097, 3, 60.0, 14.0` | `1.160, 3.3, 66.3, 18.5` | `1.135, 6.0, 61.5, 17.9` |
| `4lvl Ø430 (52)` | `1.097, 3, 29.0, 8.0` | `1.159, 3.4, 31.8, 11.9` | `1.137, 6.0, 30.0, 11.4` |
| `Ref: V2 1-lvl (18)` | `1.382, 9, 17.0, 16.0` | `1.660, 9.0, 26.9, 27.3` | `1.498, 10.0, 21.9, 19.6` |
| `Ref: V2 3-lvl (54)` | `1.090, 3, 10.1, 5.9` | `1.146, 3.0, 12.1, 7.6` | `1.128, 5.0, 10.7, 7.2` |

### 4.3 `382` shape+color (`part_ref + color`) — exact depth-`<= 3` CI vs online

For `382` categories, an initial bottom-up depth-`>= 3` Huffman heuristic was slightly suboptimal on `2lvl`, `6-top`, and `4lvl` (e.g., `2lvl 8+16`: `1.657` vs exact `1.510`; `2lvl dense 8+18`: `2.095` vs exact `1.491`; `3lvl 6-top`: `1.588` vs exact `1.411`; `4lvl`: `1.412` vs exact `1.309`). The **`CI exact`** column below reports the **globally optimal depth-`<= 3` tier-constrained solver** alongside the unconstrained Huffman lower bound (`Huff`). Online `B1` / `B3m2` (and `Emp`/`DC` where simulated on the earlier tree) come from the 18-machine sweep.

| Topology | `CI exact (d, R)` | Unconstrained `Huff (d, R)` | `B1` `(d, R, Emp, DC)` | `B3m2` `(d, R, Emp, DC)` |
|---|---|---|---|---|
| `1lvl tiny Ø380 (8)` | `2.085, R=55` (`Emp 58.0, DC 81.0`) | `2.085, R=55` | `2.613, 55.0, 82.9, 106.2` | `2.283, 56.0, 67.6, 87.1` |
| `2lvl (8+16=24)` *(v0.25)* | `1.510, R=21` (`Emp 21.7, DC 25.6`*) | `1.495, R=17` | `2.051, 19.1, 40.1, 44.9` | `1.794, 20.0, 31.1, 33.8` |
| `2lvl (8+16=24)` *(alt vol.)* | `1.510, R=21` | `1.495, R=17` | — | `Ø380 v0.22`: `1.796, 20.0, 69.3, 49.4` · `Ø380 f54`: `1.795, 20.0, 49.5, 39.9` · `Ø430 v0.24`: `1.788, 20.0, 46.3, 40.1` |
| `2lvl dense (8+18=26)` | `1.491, R=21` | `1.473, R=16` | — | — |
| `3lvl wide-L2 (8+8+16=32)` | `1.420, R=13` | `1.420, R=13` | `1.773, 13.0, 38.4, 38.0` | `1.618, 14.0, 30.0, 26.0` |
| `3lvl 6-top (6+12+16=34)` *(Ø430 f50)* | `1.411, R=17` | `1.405, R=12` | `1.913, 15.5, 29.5, 34.3` | `1.620, 16.0, 23.3, 25.7` (`Ø380`: `1.625, 16.0, 69.0, 39.7`) |
| `3lvl 7-top (7+12+16=35)` | `1.400, R=14` | `1.398, R=12` | `1.778, 13.1, 58.9, 45.7` | `1.586, 14.0, 49.2, 30.6` |
| `3lvl std (8+12+16=36)` *(Ø430 v0.25)* | `1.391, R=12` | `1.391, R=11` | `1.742, 11.3, 38.9, 36.5` | `1.570, 12.0, 30.3, 23.5` |
| `3lvl std (8+12+16=36)` *(alt vol.)* | `1.391, R=12` | `1.391, R=11` | — | `Ø430 f42`: `1.569, 12.0, 38.9, 25.5` · `Ø380 f45`: `1.572, 12.0, 54.9, 29.5` · `Ø380 f34`: `1.567, 12.0, 78.7, 37.2` |
| `3lvl dense (8+12+18=38)` | `1.378, R=12` | `1.377, R=11` | — | — |
| `3lvl dense (8+14+18=40)` | `1.366, R=12` | `1.364, R=10` | — | — |
| `3lvl radL1 (10+14+18=42)` | `1.352, R=10` | `1.352, R=10` | — | — |
| `4lvl (8+12+16+16=52)` *(Ø430 f42)* | `1.309, R=11` | `1.304, R=8` | `1.638, 11.1, 38.9, 37.6` | `1.442, 12.0, 29.7, 22.8` (`Ø380 f34`: `1.443, 12.0, 69.4, 32.7`) |
| `Ref: V2 1-lvl (18)` | `1.586, R=23` | — | `2.051, 23.0, 33.1, 48.2` | `1.852, 25.0, 26.5, 37.8` |
| `Ref: V2 3-lvl (54)` | `1.294, R=8` | — | `1.549, 8.0, 21.1, 25.2` | `1.422, 9.0, 15.1, 17.1` |

*\*`Emp 21.7, DC 25.6` on `2lvl (8+16)` came from the earlier heuristic tree; `R=21` is from the exact solver. Note that `B1` can show slightly lower mean `R` than exact `CI` because `B1` is allowed to exceed depth `3` on overflow chains, at much higher `d` and `DC`.*

### 4.4 Extra dense `Ø430` bin grids (`49` families & `138` shapes) `[C]`

Testing whether packing `18` bins on L3 (`63.9 mm` chord) or `10` on L1 (`119.9 mm` chord, tighter for `1×15`) materially improves sorting cycles:

| Dense `Ø430` grid | Granularity | `CI OPT` `(d, R, Emp, DC)` | `B1` (`t=1, m=1`) | `B3m2` (`t=3, m=2`) |
|---|---|---|---|---|
| `8+18 (K=26)` | `49` families | `1.131, 4, 26.0, 9.0` | `1.186, 4.0, 29.7, 15.5` | `1.148, 5.0, 29.1, 14.2` |
| `8+18 (K=26)` | `138` shapes | `1.304, 7, 25.0, 11.0` | `1.477, 7.0, 32.6, 22.1` | `1.342, 8.0, 27.3, 15.5` |
| `8+12+18 (K=38)` | `49` families | `1.015, 2, 29.0, 7.0` | `1.026, 2.0, 29.6, 7.7` | `1.034, 3.0, 29.2, 8.8` |
| `8+12+18 (K=38)` | `138` shapes | `1.169, 4, 28.0, 9.0` | `1.287, 4.0, 33.4, 14.2` | `1.214, 5.0, 29.4, 11.3` |
| `8+14+18 (K=40)` | `49` families | `1.011, 2, 29.0, 7.0` | `1.025, 2.0, 31.6, 8.2` | `1.033, 3.0, 30.5, 9.0` |
| `8+14+18 (K=40)` | `138` shapes | `1.157, 4, 30.0, 9.5` | `1.259, 4.0, 32.2, 14.3` | `1.198, 5.0, 28.6, 11.4` |
| `10+14+18 (K=42)` | `49` families | `1.006, 2, 31.0, 7.0` | `1.011, 2.0, 31.4, 7.2` | `1.021, 3.0, 31.6, 8.1` |
| `10+14+18 (K=42)` | `138` shapes | `1.146, 4, 31.0, 9.3` | `1.231, 4.0, 34.5, 15.1` | `1.190, 5.0, 31.4, 11.5` |

Going from `8+12+16 (K=36)` to `10+14+18 (K=42)` saves **`0.0` runs** on families (`2 → 2`) and shapes (`4 → 4`), `0.0` CI drum cycles on families (`7.0 → 7.0`), and only `−0.015` to `−0.035` in `d` — while shrinking L1 chord from `150.3` to `119.9 mm` and cutting `1×15` radial spare by `7.6 mm` (`40.2 → 32.6 mm`). **Verdict:** poor ROI; keep `8+12+16`.

## 5. Single-attachment weekly benchmark (mean across `13` designs) `[C]`

Mean single design: `539.7` rigid pieces (`1.56 L`), `37.8` families, `69.0` exact shapes (`4` random shuffles per design). At `5.5 PPM` `[E]`, machine time is `1.64 h × d` `[C]`. Note that for small batches, **`B2m1` (`t=2, m=1`) always costs `+1` extra run** vs `B1` (`t=1, m=1`) because delaying bin claims leaves a small residual mixed bin.

### 5.1 Families (`~38` categories/design)

| Machine | `CI OPT` `(d, R, Emp, DC)` | `B1` (`t=1, m=1`) | `B2m1` (`t=2, m=1`) |
|---|---|---|---|
| `1lvl tiny Ø380 (8)` | `1.517, 5.69, 0.69, 6.23` | `1.801, 5.69, 1.92, 7.58` | `1.798, 6.69, 1.83, 8.52` |
| `2lvl tiny Ø380 v0.22` | `1.089, 2.62, 0.00, 2.62` | `1.132, 2.50, 0.58, 3.08` | `1.208, 3.46, 0.65, 4.12` |
| `2lvl tiny Ø380 f54` | `1.089, 2.62, 0.00, 2.62` | `1.131, 2.52, 0.35, 2.87` | `1.204, 3.46, 0.35, 3.81` |
| `2lvl Ø430 v0.24` | `1.089, 2.62, 0.00, 2.62` | `1.137, 2.52, 0.37, 2.88` | `1.205, 3.46, 0.33, 3.79` |
| `2lvl Ø430 v0.25 f54` | `1.089, 2.62, 0.00, 2.62` | `1.132, 2.48, 0.06, 2.54` | `1.208, 3.46, 0.08, 3.54` |
| `3lvl Ø380 6-top` | `1.017, 1.92, 0.31, 2.23` | `1.027, 1.92, 0.31, 2.23` | `1.123, 2.92, 0.23, 3.15` |
| `3lvl Ø380 v0.22 f34` | `1.008, 1.77, 0.38, 2.15` | `1.013, 1.77, 0.38, 2.15` | `1.112, 2.77, 0.31, 3.08` |
| `3lvl Ø380 f45` | `1.008, 1.77, 0.08, 1.85` | `1.014, 1.77, 0.08, 1.85` | `1.112, 2.77, 0.08, 2.85` |
| `3lvl Ø390 7-top f44` | `1.011, 1.85, 0.08, 1.92` | `1.019, 1.85, 0.08, 1.92` | `1.115, 2.85, 0.08, 2.92` |
| `3lvl Ø430 v0.24 f34` | `1.008, 1.77, 0.08, 1.85` | `1.014, 1.77, 0.08, 1.85` | `1.112, 2.77, 0.08, 2.85` |
| `3lvl Ø430 f42` | `1.008, 1.77, 0.00, 1.77` | `1.013, 1.77, 0.00, 1.77` | `1.112, 2.77, 0.00, 2.77` |
| `3lvl Ø430 v0.25 f50` | `1.008, 1.77, 0.00, 1.77` | `1.014, 1.77, 0.00, 1.77` | `1.112, 2.77, 0.00, 2.77` |
| `3lvl Ø430 6-top f50` | `1.017, 1.92, 0.00, 1.92` | `1.028, 1.92, 0.00, 1.92` | `1.123, 2.92, 0.00, 2.92` |
| `3lvl Ø430 wide-L2 8+8+16` | `1.021, 1.85, 0.00, 1.85` | `1.037, 1.85, 0.00, 1.85` | `1.128, 2.85, 0.00, 2.85` |
| `4lvl Ø380 (52)` | `1.002, 1.31, 0.08, 1.38` | `1.002, 1.31, 0.38, 1.69` | `1.105, 2.31, 0.31, 2.62` |
| `4lvl Ø430 (52)` | `1.002, 1.31, 0.00, 1.31` | `1.003, 1.31, 0.00, 1.31` | `1.105, 2.31, 0.00, 2.31` |
| `Ref: V2 1-lvl (18)` | `1.169, 2.77, 0.00, 2.77` | `1.248, 2.77, 0.17, 2.94` | `1.311, 3.77, 0.25, 4.02` |
| `Ref: V2 3-lvl (54)` | `1.000, 1.00, 0.00, 1.00` | `1.000, 1.00, 0.00, 1.00` | `1.103, 2.00, 0.00, 2.00` |

### 5.2 Exact shapes (`~69` categories/design)

| Machine | `CI OPT` `(d, R, Emp, DC)` | `B1` (`t=1, m=1`) | `B2m1` (`t=2, m=1`) |
|---|---|---|---|
| `1lvl tiny Ø380 (8)` | `1.674, 10.15, 0.92, 10.85` | `2.059, 10.15, 2.37, 12.40` | `2.021, 11.15, 2.23, 13.35` |
| `2lvl tiny Ø380 v0.22` | `1.209, 3.38, 0.00, 3.38` | `1.357, 3.50, 1.33, 4.83` | `1.419, 4.42, 1.12, 5.54` |
| `2lvl tiny Ø380 f54` | `1.209, 3.38, 0.00, 3.38` | `1.347, 3.42, 0.71, 4.13` | `1.419, 4.46, 0.67, 5.13` |
| `2lvl Ø430 v0.24` | `1.209, 3.38, 0.00, 3.38` | `1.350, 3.44, 0.77, 4.21` | `1.420, 4.38, 0.63, 5.02` |
| `2lvl Ø430 v0.25 f54` | `1.209, 3.38, 0.00, 3.38` | `1.346, 3.46, 0.48, 3.94` | `1.416, 4.40, 0.33, 4.73` |
| `3lvl Ø380 6-top` | `1.127, 2.69, 0.31, 3.00` | `1.198, 2.69, 0.85, 3.29` | `1.309, 3.69, 0.85, 4.33` |
| `3lvl Ø380 v0.22 f34` | `1.112, 2.38, 0.54, 2.85` | `1.172, 2.38, 1.17, 3.23` | `1.292, 3.38, 1.10, 4.17` |
| `3lvl Ø380 f45` | `1.112, 2.38, 0.08, 2.46` | `1.173, 2.38, 0.50, 2.85` | `1.293, 3.38, 0.46, 3.85` |
| `3lvl Ø390 7-top f44` | `1.119, 2.54, 0.08, 2.62` | `1.180, 2.54, 0.40, 2.94` | `1.302, 3.54, 0.35, 3.88` |
| `3lvl Ø430 v0.24 f34` | `1.112, 2.38, 0.08, 2.46` | `1.173, 2.38, 0.44, 2.83` | `1.295, 3.38, 0.44, 3.83` |
| `3lvl Ø430 f42` | `1.112, 2.38, 0.00, 2.38` | `1.174, 2.38, 0.19, 2.58` | `1.294, 3.38, 0.25, 3.63` |
| `3lvl Ø430 v0.25 f50` | `1.112, 2.38, 0.00, 2.38` | `1.171, 2.38, 0.12, 2.50` | `1.292, 3.38, 0.10, 3.48` |
| `3lvl Ø430 6-top f50` | `1.127, 2.69, 0.00, 2.69` | `1.198, 2.69, 0.04, 2.73` | `1.310, 3.69, 0.00, 3.69` |
| `3lvl Ø430 wide-L2 8+8+16` | `1.138, 2.69, 0.00, 2.69` | `1.219, 2.69, 0.25, 2.94` | `1.323, 3.69, 0.21, 3.90` |
| `4lvl Ø380 (52)` | `1.042, 1.85, 0.38, 2.23` | `1.068, 1.85, 0.52, 2.31` | `1.211, 2.85, 0.60, 3.29` |
| `4lvl Ø430 (52)` | `1.042, 1.85, 0.00, 1.85` | `1.067, 1.87, 0.00, 1.87` | `1.211, 2.87, 0.00, 2.87` |
| `Ref: V2 1-lvl (18)` | `1.296, 4.54, 0.00, 4.54` | `1.505, 4.54, 0.48, 5.02` | `1.540, 5.54, 0.40, 5.94` |
| `Ref: V2 3-lvl (54)` | `1.037, 1.85, 0.00, 1.85` | `1.058, 1.85, 0.00, 1.85` | `1.204, 2.85, 0.00, 2.85` |

## 6. Architectural trade-offs: `front_height` elbow and `Ø380` vs `Ø430`

![Two-part design fork figure: left stacked plots show the 3-level Ø430 front_height sweep (34 to 50 mm) highlighting the 42 mm elbow where CI family drum cycles flatten while machine height jumps +24 mm; right panel compares 3lvl Ø380 f45 (Tiny), 3lvl Ø430 f42 (Balanced), and 3lvl Ø430 v0.25 f50 (Current) across footprint, height, usable volume, weekly DC, and full-corpus DC](../images/research-06-front-height-and-weekly-fork.png)

### 6.1 `front_height` height-vs-capacity sweep on `3lvl Ø430` `[C]`

| `front_height` (L1/L2/L3, mm) | Total height `H_top` (mm) | Loading height (mm) | Total `flat` capacity (L) | `49` fam CI `DC` | `138` shapes CI `DC` |
|---|---:|---:|---:|---:|---:|
| `34 / 34 / 35` (`v0.24`) | `785.4` | `659` | `8.9` | `9.0` | `12.0` |
| **`42 / 42 / 42`** *(elbow)* | **`808.4`** | **`682`** | **`11.5`** | **`7.0`** | **`10.0`** |
| `45 / 45 / 45` | `817.4` | `691` | `12.5` | — | — |
| `50 / 50 / 50` (`v0.25`) | `832.4` | `706` | `14.1` | `7.0` | `9.0` |

Going from `42 mm` to `50 mm` adds **`+24 mm`** to machine height and loading height for **`0` fewer CI drum cycles on families**, only `1.0` fewer CI cycle on shapes, and only `−0.9` blind cycles on families (`8.8 → 7.9`) `[C]`. That makes **`front_height = 42 mm` the clear elbow** on `Ø430`.

### 6.2 Decision fork: truly tiny (`Ø380 f45`) vs spacious (`Ø430 f42`) `[C]/[E]`

- **`3lvl Ø380 f45` (`~530 × 475 × 816 mm` estimated envelope):**
  - Matches `v0.25 Ø430` identically in pass multiplier `d` and run count `R` across families, shapes, and shape+color.
  - Full `13`-attachment cleanout: `9.1` CI DC (families) — virtually tied with `v0.24 Ø430` (`9.0`).
  - Single weekly attachment: `0.08` empties/design (`1.85` vs `1.77` CI DC on families; `2.46` vs `2.38` on shapes).
  - Main physical concessions vs `Ø430`: tighter `1×15` radial spare (`+15.7 mm` vs `+40.2 mm`), tighter `5×7` frame fit in L2, and less internal slack for Phase-2/3 brackets.
- **`3lvl Ø430 f42` (`~580 × 525 × 808 mm`, `chute 0°`):**
  - Eliminates mid-batch empties on single attachments (`0.00` CI empties, `1.77` / `2.38` DC) and cuts full-corpus blind shape empties (`53.7 → 37.5`).
  - Keeps `100%` yaw clearance for `1×15` beams in Bin 1, fits `5×7` frames in L2 (`4.88 mm` least room), and preserves generous margin around `C3`/`C4`/PG5 for Phase-2/3 detailing.
- **Unambiguous losers:** `1lvl (8)` (`d = 1.56`–`2.61`, `7`–`56` runs), `2lvl` (`2×` as many runs as `3lvl`), `6-top` (`+1` to `+5` extra runs), `wide-L2` (`+1` extra run), and `10+14+18` (`0` fewer runs for worse `1×15` geometry). `4lvl (52)` (`923–954 mm` tall) only makes sense if sorting `382` shape+color full-season dumps routinely matters, and even then only saves `1` run (`12 → 11`) over `3lvl`.

## 7. Modeling limits & pending validations

- **Uniform arrival order:** simulations assume uniform random shuffles across pieces. In real robotics cleanouts, disassembly bursts cluster related parts together (e.g., many pins or beams consecutively), which could increase single-bin contention during Pass 1 `[E]`.
- **Bulk packing volume uncertainty (`±25%` `[E]`):** Rebrickable-derived loose-packing volumes assume constant packing density across categories. Actual `1×15` mikado tangling and thin-plate nesting require physical calibration.
- **No physical throughput measurement yet:** the `5.5 PPM` cycle-time conversion (`21.3 h × d` full corpus, `1.64 h × d` single attachment) is an estimate `[E]` awaiting bench tests **B1–B5** (especially **B1**: V2 `C3`/`C4` throughput and `1×15` / `5×11` drop behavior).
- **Camera error rate omitted:** simulations assume `100%` classification accuracy; misclassifications will add a manual QA tail outside this model.
- **Exact solver scope:** global depth-`<= 3` optimality was verified for `382` shape+color (`CI exact`); `B1`/`B3m2` online policies use greedy heuristics rather than dynamic programming over unknown arrival distributions.
