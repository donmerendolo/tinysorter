# Reproducing the reference audit

Only needed if you want to reproduce the measurements and cost audits against Sorter V2. Requires Git, `curl` and `unzip` (Git Bash works on Windows).

## 1. Repositories at the audited commits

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

## 2. STL parts (107 files from V2's public catalog)

```bash
curl -L -o reference/cad/stl-v2.zip https://assets.basically.website/sorter-parts/all-parts-plain-86c69895209f.zip
unzip -q reference/cad/stl-v2.zip -d reference/cad/stl-v2
```

## 3. STEP CAD files (manual export only)

Open each document in a browser and export manually as STEP AP242. Do not automate this: [Onshape's API terms](https://onshape-public.github.io/docs/auth/limits/) forbid automated data extraction from public documents.

| Onshape document | Filename in `step/` |
|---|---|
| [001 · Main](https://cad.onshape.com/documents/9137894c36f07dfc4dea695d/w/dde194facf5a22be951251c3/e/f2836f5be58758df6057b7e8) | `0001_Main.step` |
| [100 · Distribution System](https://cad.onshape.com/documents/a4a1965bbaf3a15aff2b13ed/w/5eef5fa43d2d793c7ea14aeb/e/028bf07f733fb0aee8935b55) | `000_distribution_system_reference_assembly.step` |
| [200.2 · Interface Layer](https://cad.onshape.com/documents/36d65973fe08f685f790dc8b/w/63d9095d8167813360e7753c/e/5601c85033b1138a18f935d9) | `000_interface_layer_assembly.step` |
| [302 · C-Channel](https://cad.onshape.com/documents/60aa51fc61d18f2155b99910/w/95f28d157e2e06c115b488fe/e/66109ce96b305bf318354f4a) | `01_c_channel.step` |
| [400 · Electronics](https://cad.onshape.com/documents/d8339d00eaef603e65e5e050) | `Orange Pi 5 Pro housing.step` |
| [Support block for stepper](https://cad.onshape.com/documents/238eb36f4ee3382c5a50a32b) | `Chute stepper support block.step` |

Export the first four twice: once regularly, and once with hidden parts included (prefixed `with_hidden_`). That is essential for `01_c_channel`, whose regular export omits both stator and rotors. Onshape documents continue to evolve; newer exports may differ from our 23 December 2026 snapshots.

## 4. Historical catalog benchmarks (Sessions 1–2)

The whole-pack catalog benchmark reproduces V2's Amazon-heavy buying assumptions for apples-to-apples comparisons. USD excludes tax; EUR includes 21% VAT. All estimates carry ±20% error and exclude printer, tools and shipping. See [document 03, section 12](research/03-inverted-drum-architecture-and-cost.md#12-what-it-costs-and-why) for line-by-line sourcing notes.

| Configuration | Bins | Whole-pack catalog benchmark (all new) | Per bin | Smart non-Amazon / reuse |
|---|---:|---:|---:|---:|
| Sorter V2, 1 layer | 12 or 18 | 1,568 USD · 1,728 EUR | 131–87 USD · 144–96 EUR | 983 USD · 1,051 EUR (reuse) |
| Sorter V2, 3 layers | 36 or 54 | 1,915 USD · 2,125 EUR | 53–35 USD · 59–39 EUR | 1,272 USD · 1,373 EUR (reuse) |
| Session 1 tier A (1 layer) | 12 | 601 USD · 647 EUR | 50 USD · 54 EUR | 345 USD · 378 EUR (reuse) |
| Drum `4+1`, Economy (catalog) | 30 | 647 USD · 705 EUR | 21.6 USD · 23.5 EUR | 437 USD · 468 EUR (reuse) |
| Drum `4+1`, Ergonomic (catalog) | 40 | 876 USD · 999 EUR | 21.9 USD · 25.0 EUR | 629 USD · 697 EUR (reuse) |
| `3+1` NEMA 23, smart EU/global `[E]` | 32 or 40 | ~310–350 EUR *(all new, VAT incl.)* | ~8–11 EUR | *~240–280 EUR (optimistic stretch: reuse + group buy)* |
