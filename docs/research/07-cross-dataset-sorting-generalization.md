# 07 · Cross-dataset sorting generalization

Date: 2026-12-30. Phase: research / Phase-1 architecture validation. Tests whether the multi-pass sorting findings and bin-architecture verdict from [document 06](06-multi-pass-sorting-cycles-and-bin-architecture-tradeoffs.md) (computed on the private team FLL corpus) **generalize across all four public cohorts** from [document 04](04-part-distributions-and-bin-sizing.md): **`SPIKE Prime`**, **`FLL Challenge`**, **`Technic` (2022–2026)**, and **`System` (City/Creator/Classic/Friends 2022–2026)**—up to `219,634` pieces and `11,993` shape+color categories.

**Evidence tags**

- `[F]`: read directly in a file, published catalog, or URL.
- `[C]`: calculated directly from Rebrickable inventories, cached 3D bounding-box diagonals (`ext`), or simulation outputs.
- `[E]`: engineering estimate (assumptions stated explicitly; bulk volumes carry `±25%` uncertainty).
- `[M]`: physically measured (none yet in this document; bench tests **B1–B5** remain pending).

**Privacy rule.** All figures derived from the private team sample remain strictly aggregate (`13` designs, `7,016` rigid pieces `<= 120 mm`) or anonymized means across all `13` designs; no private filenames, design names, or per-design inventories appear here.

## 1. Executive summary

| Question | Answer | Evidence |
|---|---|---|
| **Does `3-lvl (8+12+16)` still win everywhere?** | **Yes.** Across every cohort from `SPIKE` (`1,085` pcs) to full `System` (`219,634` pcs), `3-lvl` eliminates the steep pass/cycle penalty of `1-lvl` and `2-lvl`, and avoids the L1 starvation of `6-top` (`6+12+16`). | §3, §4 |
| **How does `Ø380 f45` vs `Ø430 f42` shift on bigger sets?** | On light robotics attachments, `Ø380 f45` is almost tied with `Ø430 f42`. On **`L1`-heavy `FLL Challenge` (`48%` L1, `28.6 L`)**, `Ø380 f45` suffers **`+31%` more drum cycles** on families (`59.0` vs `45.0`) and **`+21%` more** on shapes (`75.8` vs `62.8`). | §3 |
| **Does sorting by "family" behave the same in System?** | **No — new discovery.** Broad Rebrickable families like mixed-length plates/bricks trap huge volumes of small pieces on `L1`. Splitting families by physical size tier cuts `System` blind passes by **`−0.23×`** (15-set tub) and **`−0.46×` / `−325 DC`** (full 498-set catalog). On robotics sets, splitting slightly raises `d` (`+0.02×` to `+0.07×`). | §4 |
| **Which blind policy wins on multi-set tubs?** | **`B3m2` (`t=3, m=2`) wins across all 6 multi-set batches on exact shapes**, cutting `d` and `DC` vs `B1` (`t=1, m=1`)—for example, `Technic 10 sets`: `1.56×` vs `1.75×` (`31` vs `37` DC); `FLL 4 seasons`: `1.88×` vs `2.07×` (`63` vs `71` DC). | §3 |
| **Do we need to change `tinysorter` hardware?** | **No.** Keep `3-lvl (8+12+16)` and **enable tier-split families as a software toggle** when sorting System-heavy tubs. Decide `Ø380 f45` (tiny) vs `Ø430 f42` (`chute 0°`) based on whether you will sort full `FLL Challenge` / `Technic` batches alongside team attachments. | §5 |

## 2. Dataset profiles and size-tier volume balance

![Two-panel chart: left panel shows category variety on a log scale across 7 realistic batches compared against a K=36 bin line; right panel shows 100% stacked bulk volume share across L1 (>64 mm), L2 (40-64 mm), and L3 (<=40 mm) for all 5 full cohorts plus the 3-lvl Ø430 f42 drum V_use split](../images/research-07-dataset-profiles.png)

Using the exact same `rigid <= 120.05 mm` pass filter and `ext` thresholds (`TOL = 0.05`) as [document 06](06-multi-pass-sorting-cycles-and-bin-architecture-tradeoffs.md):

| Cohort | Sets / designs | Passing pcs (`%` total) | Passing vol (L) `[E]` | Families (unsplit → tiered) | Shapes (`part_ref`) | Shape + color | Volume split `L1 / L2 / L3` `[E]` |
|---|---:|---:|---:|---:|---:|---:|---|
| **Private sample** | `13` designs | `7,016` (`97.4%`) | `20.33` | `49 → 61` | `138` | `382` | `36.3% / 23.4% / 40.4%` |
| **SPIKE Prime** | `2` sets | `1,085` (`95.9%`) | `5.81` | `57 → 70` | `121` | `143` | **`51.6%`** `/ 17.6% / 30.8%` |
| **FLL Challenge** | `4` sets | `7,460` (`99.4%`) | `28.58` | `70 → 111` | `623` | `1,513` | **`48.3%`** `/ 15.2% / 36.5%` |
| **Technic** (2022–2026) | `80` sets | `53,203` (`97.4%`) | `150.02` | `72 → 115` | `665` | `2,207` | `32.7% / 20.9% / 46.3%` |
| **System** (2022–2026) | `498` sets | `219,634` (`98.3%`) | `733.01` | `68 → 123` | `2,743` | `11,993` | `27.1% / 19.5% /` **`53.4%`** |
| *Ref: `3-lvl Ø430 f42` drum* | *`8+12+16`* | — | *`15.03` (`V_use`)* | — | — | — | *`32.5% / 33.5% / 34.0%`* |

- **Two opposite volume regimes:** `SPIKE Prime` (`51.6%` L1) and `FLL Challenge` (`48.3%` L1) are heavily top-loaded by long beams, frames, and mission elements, whereas `System` (`53.4%` L3) is dominated by small plates, tiles, and bricks `[C]/[E]`.
- **Single-batch realism:** in addition to full cohorts, we test `private_1att` (mean of `13` designs: `540` pcs, `1.56 L`), `fll_1s` (mean of `4` season sets: `1,865` pcs, `7.15 L`), `technic_10s` (mean of `5` random 10-set draws: `6,514` pcs, `17.86 L`), and `system_15s` (mean of `5` random 15-set draws: `5,745` pcs, `19.45 L`).

## 3. Real-world blind sorting performance across all 5 datasets

![2x2 grid comparing 7 drum architectures across 6 realistic batches (SPIKE kit, FLL 1 season, Private 13 att., Technic 10 sets, FLL 4 seasons, System 15-set tub): top panels plot piece-pass multiplier d with CI optimal dots for tier-split families (Blind B1) and exact shapes (Blind B3m2); bottom panels plot operator effort in drum cycles (DC)](../images/research-07-cross-dataset-effort.png)

All `private_full` calibration checks reproduced [document 06](06-multi-pass-sorting-cycles-and-bin-architecture-tradeoffs.md) within `<= 0.0002` `d` on `3-lvl` (`49 fam`: `1.0212, R=2`; `138 shapes`: `1.1812, R=4`) and strictly improved or matched every legal tier-constrained bound. `DC` counts `1` per run plus mid-run wave empties (drum resets when any bin hits `V_use`).

### Compact reference on key realistic batches (`3lvl Ø380 f45` vs `3lvl Ø430 f42` vs `v0.25 f50`) `[C]`

| Batch | Tier-split fam (`B1`): `d` / `DC` (`Ø380 f45` · `Ø430 f42` · `v0.25 f50`) | Exact shapes (`B3m2`): `d` / `DC` (`Ø380 f45` · `Ø430 f42` · `v0.25 f50`) | `Ref: V2 3-lvl` shapes (`B3m2`) |
|---|---|---|---|
| `SPIKE kit` (`1,085` pcs) | `1.24× / 9.0` · `1.22× / 7.5` · `1.25× / 7.0` | `1.57× / 12.8` · `1.56× / 10.5` · `1.57× / 10.2` | `1.39× / 6.5` |
| `FLL 1 season` (`1,865` pcs) | `1.27× / 12.8` · `1.26× / 9.4` · `1.27× / 8.1` | `1.78× / 22.2` · `1.77× / 19.2` · `1.78× / 17.8` | `1.62× / 12.6` |
| `Private 13 att.` (`7,016` pcs) | `1.08× / 10.8` · `1.07× / 9.2` · `1.06× / 8.8` | `1.24× / 18.8` · `1.25× / 16.2` · `1.24× / 15.2` | `1.13× / 7.8` |
| `Technic 10 sets` (`6,514` pcs) | `1.18× / 21.1` · `1.19× / 16.9` · `1.18× / 15.3` | `1.56× / 38.1` · `1.56× / 31.2` · `1.56× / 28.9` | `1.40× / 20.5` |
| `FLL 4 seasons` (`7,460` pcs) | `1.34× / 59.0` · `1.36× / 45.0` · `1.34× / 34.8` | `1.88× / 75.8` · `1.88× / 62.8` · `1.88× / 57.8` | `1.68× / 36.8` |
| `System 15-set tub` (`5,745` pcs) | `1.12× / 17.4` · `1.11× / 13.4` · `1.12× / 12.8` | `2.11× / 57.3` · `2.11× / 49.8` · `2.10× / 46.2` | `1.89× / 34.2` |

- **Pass multiplier `d` is virtually identical across `Ø380 f45`, `Ø430 f42`, and `v0.25 f50`** (all three share the `8+12+16` bin topology).
- **Volume separates them on big L1-heavy batches:** `Ø380 f45` pays a clear `DC` penalty on `FLL 4 seasons` (`+14 DC` on families, `+13 DC` on shapes vs `Ø430 f42`), and `3lvl Ø380 6-top` fares even worse (`64.2 / 83.8 DC`) because shrinking `L1` from `8` to `6` bins chokes both routing and volume.
- **`1lvl tiny Ø380 (8 bins)` collapses off-scale** on every public dataset (`d = 1.88–2.45×` fam / `2.00–2.92×` shapes; `DC = 21–198`).
- **`4lvl Ø430 (52 bins)`** narrows the gap to `Sorter V2 3-lvl (54 bins)` on `FLL 4 seasons` and `System 15-set tub` shapes (`~1.72×` vs `1.68×`, `~1.90×` vs `1.89×`), at the cost of `~954 mm` height (`+146 mm` vs `3lvl Ø430 f42`).

## 4. Two architectural discoveries: the broad-family `L1` trap and universal scaling

![Two-panel figure: left panel shows dumbbell arrows comparing Blind B1 piece-pass multiplier d on 3lvl Ø430 f42 between unsplit part_type families and tier-split (family, size_tier) across 7 datasets, exposing a huge -0.23x to -0.46x drop on System; right panel plots universal scaling of d vs unique category count C (log scale from 40 to 12,000) across all 5 datasets for 5 architectures with solid CI lines and dashed Blind B3m2 lines](../images/research-07-family-trap-and-extremes.png)

### 4.1 The broad-family `L1` trap

Rebrickable's `part_type` groups parts of vastly different lengths under one label (e.g., long and short plates/bricks). Assigning each unsplit family to its **largest** required tier forces `35` of `68` `System` families—and `30` of `70` `FLL` families—to compete for **`8` `L1` bins**, even when most pieces in those families are small (`<= 40 mm`).

- **On `System`:** splitting by `(family, size_tier)` roughly doubles total category count (`45 → 82` on 15-set tubs; `68 → 123` on the full 498-set catalog), **yet slashes `d` from `1.35× → 1.11×` (`−0.23×`)** on 15-set tubs and **`1.60× → 1.14×` (`−0.46×`, `729 → 404 DC`)** on the full catalog `[C]`.
- **On robotics/Technic cohorts:** the effect reverses slightly (`+0.02×` to `+0.07×`), because most pieces in `L1`-named beams/frames truly belong on `L1`, so splitting mainly adds extra small subcategories `[C]`.

### 4.2 Asymptotic scaling to `12,000` categories (full catalogs) `[C]`

| Full catalog | Granularity (`C`) | `1lvl (8)` `CI / B3m2` | `2lvl (24)` `CI / B3m2` | **`3lvl Ø430 f42 (36)`** `CI / B3m2` | `4lvl (52)` `CI / B3m2` | `V2 3-lvl (54)` `CI / B3m2` |
|---|---|---:|---:|---:|---:|---:|
| `Technic` (`80` sets, `53,203` pcs) | Tier-split fam (`72–115`) | `1.77 / 1.96` | `1.26 / 1.33` | **`1.13 / 1.14`** | `1.04 / 1.05` | `1.01 / 1.02` |
| `Technic` (`80` sets, `53,203` pcs) | Exact shapes (`665`) | `2.26 / 2.56` | `1.57 / 1.76` | **`1.41 / 1.55`** | `1.31 / 1.42` | `1.29 / 1.39` |
| `Technic` (`80` sets, `53,203` pcs) | Shape+color (`2,207`) | `2.72 / 3.04` | `1.91 / 2.33` | **`1.69 / 2.02`** | `1.59 / 1.94` | `1.55 / 1.84` |
| `System` (`498` sets, `219,634` pcs) | Tier-split fam (`68–123`) | `1.62 / 1.75` | `1.17 / 1.20` | **`1.09 / 1.09`** | `1.04 / 1.05` | `1.00 / 1.00` |
| `System` (`498` sets, `219,634` pcs) | Exact shapes (`2,743`) | `2.92 / 3.41` | `2.07 / 2.45` | **`1.84 / 2.18`** | `1.66 / 1.95` | `1.63 / 1.92` |
| `System` (`498` sets, `219,634` pcs) | Shape+color (`11,993`) | `4.13 / 4.82` | `2.89 / 3.62` | **`2.55 / 3.27`** | `2.33 / 3.06` | `2.23 / 2.96` |

*(The dip on the right-panel curve between `System 15-set` at `C ≈ 1,720` and full `Technic 80-set` at `C = 2,207` is real Zipf concentration: Technic repeats pins and beams far more heavily than mixed System tubs, lowering average pass depth despite having more unique SKUs. On full catalogs, `CI` uses the best legal tier-constrained greedy merge across pull caps, keeping every curve strictly monotonic: `1lvl > 2lvl > 3lvl > 4lvl > V2 3-lvl`.)*

Even at **`11,993` categories**, `3lvl (8+12+16)` stays within **`+0.32×` `d` of the full-size `54`-bin Sorter V2 tower** (`2.55×` vs `2.23×` CI; `3.27×` vs `2.96×` Blind `B3m2`) while remaining a desktop machine `[C]`.

## 5. Engineering verdict & modeling limits

1. **Hardware architecture confirmed:** `3-lvl (8+12+16)` is not overfitted to the team's 13 attachments—it generalizes smoothly across `SPIKE`, `FLL Challenge`, `Technic`, and `System`.
2. **`Ø380 f45` vs `Ø430 f42` sharpened:** pick **`Ø380 f45`** only if the machine is primarily for single-team attachments and tight table space; pick **`Ø430 f42` (`chute 0°`)** if you plan to sort full `FLL Challenge` mission sets, `Technic` collections, or `System` tubs (saves `13–14 DC` on `FLL 4 seasons` and keeps generous Phase-2/3 margins).
3. **Software rule to add later:** offer **size-tier-split families** as a preset mode whenever sorting `System` collections (`−0.23×` to `−0.46×` passes), and default multi-set unknown batches to **`B3m2` (`t=3, m=2`)** when sorting by shape or color.
4. **Limits unchanged from [document 06](06-multi-pass-sorting-cycles-and-bin-architecture-tradeoffs.md):** uniform random arrival (no burst clustering), `±25%` bulk volume uncertainty `[E]`, no camera classification errors, and no physical throughput measurement yet (bench tests **B1–B5** remain pending).
