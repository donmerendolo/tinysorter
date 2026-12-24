# Devlog 001 · Kickoff and research

Date: 2026-12-23. Phase: pre-CAD research.

**Summary.** We studied Sorter V2, Basically's LEGO sorting machine, and reframed the project goal: a small, affordable machine for FIRST LEGO League (FLL) teams. We came away with seven design principles, a cost breakdown and an architecture proposal. Nothing has been built or tested yet.

## What we did

1. **Selected sources.** We cloned six `basicallysource` repositories: `sorter-v2` as the main reference; `sorter` (V1); and `sorter-wiring`, `foldable-bin-generator`, `yolo-trainer` and `labeler` as supporting repos. We pinned every commit so the audit stays reproducible.
2. **Gathered geometry.** From V2's public catalog we pulled 107 STL files, 3 DXF files and 5 bin STEP files.
3. **Obtained the CAD.** The initial plan was exporting Onshape's public documents through the API. Onshape's [terms](https://onshape-public.github.io/docs/auth/limits/) forbid automated data extraction from public documents, so we downloaded them manually.
4. **Exported twice.** Four documents were saved both regularly and with hidden parts included. That paid off: the regular C-channel file is 133 KB and omits both stator and rotors, while the full version is 21 MB.
5. **Audited.** We rebuilt the cost of a 1-layer V2: 1,534 USD, inside V2's published range. We also checked which parts fit on 180, 220 and 256 mm beds.

## The pivot

The numbers showed that dropping layers barely lowers cost: going from three layers to one saves only about 79 USD. The expensive part is the fixed base, built for high-volume sorting.

The project therefore focused on a concrete user: an FLL team putting pieces back after a session. One SPIKE Prime set fits cleanly in 12 bins—a single layer. With one layer, the door, servo and every rotating cable vanish.

## The seven principles and the trommel

The project owner proposed seven ideas. The [analysis](../research/02-design-principles-and-cost-impact.md) backs them up with caveats:

- **The biggest savings** come from a single servo-less layer, flat structural boards, an off-the-shelf controller and an existing laptop.
- **The trommel**, an inclined tube with an internal helix, drops loading height by about 40 cm. However, it looked roughly 45 USD more expensive than the channel it replaces and had no test evidence behind it. It must be prototyped before drawing the machine.
- **Two ideas collide.** Leaving the C-channels untouched and targeting 220 mm beds cannot both hold: the stator is 240 mm across. We accepted it as the lone exception.

The simplest tier came out at an estimated 601 USD—61% below V2—assuming the team already has a laptop.

## What we corrected along the way

- **Motors.** Trommel, C2, C3, C4 and chute sum to five, not four. The SKR Pico drives only four, so either C3 goes or the trommel runs on a DC motor.
- **Discards.** Without doors, V2's software drops every discarded piece into the last bin used. A patch is required.
- **Lamps.** `FAN0` cannot drive them because the firmware turns it on at every boot.
- **Licenses.** Only two of the six repositories declare a license.
- **FLL.** The 2026–2027 season will be the last in its current form. We broadened the audience to its successors and school LEGO robotics.

The full list, including our own mistakes, lives in the [methodology](../agents/methodology.md#session-1-what-we-observed).

## What remains open

- Twelve questions in [ADR 0001](../adr/0001-fll-scope-and-design-principles.md#open-questions). Eight block the CAD.
- Every figure for the new machine is an estimate, with a ±20% cost margin.

## Next steps

1. Answer those eight questions or accept their defaults.
2. Test two-drop singulation (P1) and the doorless chute (P4), neither needing new electronics.
3. Build a full-scale trommel prototype and measure metering and noise (P2 and P3).
4. Compare a cheap camera against the 4K module (P5).
5. Accept or revise ADR 0001 based on those results.
