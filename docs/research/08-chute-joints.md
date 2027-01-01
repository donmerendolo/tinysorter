# 08 · Chute joints and print orientation

[F] The [chute model](../../cad/src/tinysorter_cad/chute.py) uses external splice plates across the split and visor seams. The sills and aprons print separately. Adhesive assembly sacrifices removability. Replacing a bonded lip may require rebuilding its section [E].

[C] The [release tests](../../cad/tests/test_project.py) check 20 prints for three levels and 16 for two. Across these preset instances the largest extent is 207.5 mm, the smallest sampled wall is 1.172 mm and calculated unsupported area is zero. Sampling cannot certify every local thickness. A separate solid probe checks the former thin visor edge at both sides [F].

[C] Translating a splice 0.1 mm into each mating surface gives at least 25 mm³ intersection per split or visor mate and 33 mm³ per sill mate. This checks contact geometry. Bond strength remains unknown [E].

[E] Dry-fit the actual horn and shaft before bonding. Check free movement and stop contact by hand, then test repeated impacts on a spare bonded joint. See the [assembly sequence](../../cad/README.md).
