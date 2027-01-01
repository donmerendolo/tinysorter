# 031 · Phase 2 Brief 2B · v0.31.0 · 2027-01-01

[F] The [exporter](../../cad/src/tinysorter_cad/bench.py) writes individual print files, nominal sheet profiles and a preset manifest. Follow the [bench guide](../../cad/README.md) for stock exclusions, calibration and folding. [Report 09](../research/09-bench-patterns.md) records sheet sizes and physical checks still needed.

[C] The three-level pack contains 26 STLs and 6 DXFs. The two-level pack contains 22 and 5 respectively. Audit matched both file sets to their manifests and checked that every non-circular CUT endpoint occurred twice at five decimal places, including arc ends. The [release tests](../../cad/tests/test_project.py) check opposing mesh edges, bed bounds, layers and folded rim geometry.

[F] Two earlier gate attempts failed during runtime-only verification, first with an OCCT null shape and then with Windows paging exhaustion. Both standalone retries passed. [check_nodev.py](../../cad/scripts/check_nodev.py) now runs the same commands serially on Windows to reduce peak memory. The first failure's cause remains uncertain [E].

[C] The [gate](../../cad/scripts/gate.py) recorded 77 cold passes in 27.57 s and warm times of 12.59 / 10.80 / 14.81 s. Median 12.59 s, up 2.51 s from [v0.30](030-split-chute.md). The advisory profile below shows no single test above 1.5 s. Release 84 passed, exact 33 passed, zero warnings, zero unexpected clashes and zero PSU cuts.

```text
0.87s call     tests/test_project.py::test_layout_checker_matches_cad[desktop_3lvl]
0.72s call     tests/test_project.py::test_untouched_v2_channels_c3_c4_and_travel[100.0]
0.65s call     tests/test_project.py::test_untouched_v2_channels_c3_c4_and_travel[80.0]
0.64s call     tests/test_invariants.py::test_drum_rotates_cleanly[desktop_3lvl]
0.55s call     tests/test_project.py::test_chute_interfaces[desktop_3lvl]
0.52s call     tests/test_invariants.py::test_drum_rotates_cleanly[desktop_2lvl]
0.48s call     tests/test_project.py::test_layout_checker_matches_cad[desktop_2lvl]
0.46s call     tests/test_project.py::test_outer_wall_is_one_flat_vertical_plane[desktop_3lvl]
0.44s call     tests/test_project.py::test_chute_interfaces[desktop_2lvl]
0.40s call     tests/test_project.py::test_slack_is_negative_where_a_check_fails
```

[C] All ten stages passed in one uninterrupted run. Runtime-only verification took 118.28 s and matched all four viewer and GLB files byte for byte.
