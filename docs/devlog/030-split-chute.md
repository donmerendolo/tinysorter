# 030 · Phase 2 Brief 2A · v0.30.0 · 2027-01-01

[F] The [bench guide](../../cad/README.md) covers the bonded chute, 3 mm shafts, first-flap stops and MG995 rails. The second flap has a pivot only. [Report 08](../research/08-chute-joints.md) records print checks and the loss of removability. No physical measurements are available [F].

[C] The [sequential gate](../../cad/scripts/gate.py) passed all ten stages. Cold 75 tests in 25.65 s. Warm 10.32 / 9.97 / 10.08 s, median 10.08 s (+0.44 s against 9.64 s). Release 80 passed, exact 33 passed, zero warnings. Both presets had zero unexpected clashes and no PSU cuts. Seven renders passed the size guard and four runtime exports matched byte for byte.

[F] Audit reviewed both chute sheets and the [interface tests](../../cad/tests/test_project.py). The flow tests use the assembled shell while the motion sweep includes the shaft and stop arm. Brief 2B will cover cardboard patterns and bench exports.
