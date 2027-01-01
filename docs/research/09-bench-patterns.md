# 09 · Bench patterns and sheet limits

[F] The [pattern generator](../../cad/src/tinysorter_cad/bins.py) unfolds each floor edge with its own rim height and adds four glue tabs. The [fold tests](../../cad/tests/test_project.py) compare the upright rim and slope transitions with the modeled bin. The [exporter](../../cad/src/tinysorter_cad/bench.py) writes nominal millimetres and separates scoring from cutting.

[C] Bounding boxes from the three-level DXF entities, rounded to 0.01 mm, are listed below. Regenerate with `uv --directory cad run tinysorter-cad export-bench` and read each model space with `ezdxf.bbox.extents`.

| Sheet | Width (mm) | Height (mm) | Copies |
|---|---:|---:|---:|
| 45° cardboard | 302.68 | 268.89 | 8 |
| 30° cardboard | 282.60 | 229.58 | 12 |
| 22.5° cardboard | 285.67 | 213.35 | 16 |
| C3 stand | 173.00 | 80.00 | 1 |
| Roller cradle | 384.65 | 230.13 | 1 |
| Calibration pair | 105.00 | 30.00 | 1 |

[C] The cradle leaves 15.35 mm total horizontal allowance on a 400 mm sheet. Check usable work area and clamps before cutting [E]. The [two presets](../../cad/README.md) use different wall heights even when the sector angle matches [F]. Score one sample per level and check the folded fit before batch cutting. Cardboard compression and glue buildup can change the fit [E].
