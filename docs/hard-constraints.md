# Hard Constraints · tinysorter (`v0.20` Phase 1)

Numbered, versioned engineering contract for **Phase 1: Schematic Concept & Hard Constraints**. Derived from [ADR 0003](adr/0003-desktop-compact-architecture.md) and [Research 05](research/05-desktop-compact-feasibility-and-review-findings.md).

Each hard constraint maps directly to one or more automated tests in `cad/tests/test_hard_constraints.py`. Modifying, relaxing, or deleting any `HC-*` requires an explicit, dated entry in the **Change Log** below approved by the project owner.

**Evidence tags:** `[F]` file/URL cited · `[C]` calculated · `[E]` estimate · `[M]` physically measured (overrides others; none yet).

## Active constraints (`HC-01` – `HC-06`)

| ID | Constraint | Requirement | Automated test(s) |
|---|---|---|---|
| **`HC-01`** | **Passive-drum kinematics** | Zero cables, sensors, or actuators rotate with the drum. Continuous `360°` drum rotation with no hard stop. | `test_hc01_zero_rotating_wires_and_continuous_360` |
| **`HC-02`** | **Untouched V2 singulation** | Sorter V2 `C3` and `C4` STLs stay unmodified (envelope claims only). `C3 → C4` center distance `200.5 mm`, clockwise travel `>= 170°` on `C3` and `200°–250°` on `C4`, configurable `c3_drop` (`80 mm` baseline, `100 mm` fallback for **B1**). | `test_hc02_untouched_v2_channels_c3_c4_and_travel` |
| **`HC-03`** | **Piece flow, sealing & `1×15` beam envelope** | `100%` of `C4`'s real `44°` stator exit arc drops into the clear chute shaft (zero exposure of `sill_1`, Bin 1, or closed `flap_1` top edge). Closed flaps physically seal upper levels (power-off fail-safe drops to the lowest level). `Ø64 mm` (wide levels) / `Ø40 mm` (lowest level) spheres pass unobstructed. A `1×15` Technic beam (`119.2 × 8.0 × 7.4 mm`) enters `opening()` flat (`0°` tilt) at `C4`'s exit tangent and lies flat in Level 1 bins (`>= 15 mm` spare). | `test_hc03_c4_exit_arc_100pct_in_shaft`, `test_hc03_closed_flap_1_seals_level_1`, `test_hc03_ball_passage_all_levels`, `test_hc03_beam_1x15_enters_flat_and_lies_flat_in_l1` |
| **`HC-04`** | **Bin geometry, capacity & pull-out ergonomics** | Graded wedge bins sized to real robotics `ext` diagonal routing: `desktop_3lvl` (default) = `8 × 45° + 12 × 30° + 16 × 22.5° = 36` bins; `desktop_2lvl` = `8 × 45° + 16 × 22.5° = 24` bins. Any bin lifts `<= 5 mm` and slides straight out through the open `-Y` bay without hitting frame posts, neighbors, or electronics keep-outs. | `test_hc04_bin_counts_and_volumes` *(+ invariant slide test)* |
| **`HC-05`** | **Desktop & fabrication envelopes + PSU safety** | Desktop footprint fits `<= 512 × 395 mm` (`feeder_plate` splittable onto `<= 400 × 300 mm` laser beds). Printed envelopes (chute shells, `mini_helical` barrel) fit `<= 220 × 220 mm` beds. Straight-cut `2020` frame uses whole-mm cuts only (zero drilling/tapping). Certified external `24 V 120 W` PSU is reserved as a sacred `keepout_psu` (`psu_cuts == 0`, never on any cost-cut list). | `test_hc05_desktop_footprint_and_fabrication_envelopes` |
| **`HC-06`** | **Off-model systemic constraints** | `<= 4` stepper motors (`1 × BTT SKR Pico`), `<= 2` fixed servos (`1` native pin on `2lvl`, `PCA9685` on `3lvl`), `2` USB cameras with unobstructed sightlines, safe `24 V` electronics bay (`>= 18 mm` drum clearance) + wire corridor outside the drum (`r >= drum_r + 10 mm`), existing laptop beside machine, drum `PG5` running torque margin `>= 3×`, helix torque margin `>= 2.5×`, tipping edge margin `> 100 mm`, `drive_under_c3 >= 18 mm`. | `test_hc06_systemic_budget_motors_servos_torque_tipping`, `test_hc_layout_checker_matches_cad` |

## Change log

| Date | Constraint | Change | Approved by |
|---|---|---|---|
| 2026-12-29 | `HC-01` – `HC-06` | Initial Phase-1 contract established for `v0.20` schematic reset (detailed Phase-3 baseline archived at git tag `v0.19`). | Project owner |
