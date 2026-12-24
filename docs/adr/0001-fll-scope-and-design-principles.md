# ADR 0001 · FLL scope and design principles

> **Superseded in architecture, control board and audience by [ADR 0002 · Inverted drum architecture](0002-inverted-drum-architecture.md)** (2026-12-24, `Proposed`). The rest of this document is kept as written in Session 1. What is called "trommel" here is now renamed the internal-helix rotary tube (inverse Archimedes screw).

- **Status:** `Proposed`
- **Date:** 2026-12-23
- **Decider:** project owner
- **Evidence:** [Sorter V2 audit](../research/01-sorter-v2-audit.md) and [analysis of the seven ideas](../research/02-design-principles-and-cost-impact.md)

## Summary

We propose designing `tinysorter` for FIRST LEGO League (FLL) teams: a machine with **one layer, 12 bins and zero servos**, built on a cheap flat structure, keeping Sorter V2's C-channels.

The first prototype would be **tier A**, with the board and electronics laid out so upgrading to tier B requires no rework.

Nothing has been built. Before drawing the machine, answer the [open questions](#open-questions) and pass tests P1 to P5.

## Context

- **V2 solves a different problem.** It is built to sort high volumes, with up to ten layers and its own dedicated computer. Even with a single layer it costs about 1,534 USD, because the fixed base—not the layers—drives the cost.
- **An FLL team sorts little and varied.** Out of a SPIKE Prime set, about 490 pieces (88%) can pass through the machine, fitting cleanly into 11 categories plus one review bin.
- **V2's structure is heavy.** 46% of its printed plastic only holds things up. Every rotating cable exists solely to drive doors that a single layer does not need.
- **FLL is ending in its current format.** The 2026–2027 season will be the last. FIRST is preparing new programs compatible with SPIKE sets through 2028–2029. SPIKE products were withdrawn from sale in June 2026, making complete sets even more valuable to maintain.

## Proposed decision

### Scope

| | In scope | Out of scope, for now |
|---|---|---|
| Audience | FLL teams, their successors and school LEGO robotics | Selling parts and sorting for third parties |
| Pieces | Rigid, loose, up to 80 mm in any direction | Rubber, electronics, longer pieces and joined pieces |
| Sorting | 11 categories plus one review bin per pass | Splitting every part reference and color in one pass |
| Throughput | 4 to 7 pieces per minute | Beating a human sorting by hand |
| Operation | On a table, supervised by an adult, with internet | Unattended operation |

### The seven principles

Each principle carries a rule that can be checked in a design review.

| # | Principle | Rule | Accepted exception |
|---:|---|---|---|
| 1 | Separate function from structure | No printed part supports another module | The stator, which carries its motor and lamp |
| 2 | Reduce what moves | One layer and 0 servos. At most 4 steppers and 1 DC motor | None |
| 3 | Nothing moving on something moving | No cable, sensor or adjustment crosses a rotating joint | Tier C's door, with no electronics |
| 4 | Keep channels C2, C3 and C4 | Same rotor, stator, lamp and 80 mm drop as V2 | Stator motor holes (P0 fault) and legs |
| 5 | Trommel as low loader | Enters the machine only if it passes P2 and P3 | If it fails, C1 returns |
| 6 | Make it smaller | Every new part fits on a 220 × 220 mm bed. Base is 560 × 560 mm excluding trommel | The 240 mm stator |
| 7 | Simple, cheap parts | Only M3 and M5 in 5 lengths. Off-the-shelf board and power supply. Existing laptop | 4K camera, if P5 demands it |

Any change that breaks a rule requires its own ADR.

### Motors and board

We would use an **SKR Pico**, which drives four stepper motors. The trommel would use a **DC motor**.

The reason is motor count. Trommel, C2, C3, C4 and chute add up to five—one more than the board supports. Running the trommel on DC leaves four steppers, or three without C3, so C3 can be added later without changing the board.

The alternative is a stepper trommel without C3. That also totals four, but consumes every driver and blocks the upgrade to tier B.

## Architecture options

Material costs with a ±20% margin, excluding printer and tools. V2 includes its Orange Pi; A, B and C assume an existing laptop. The prudent budget adds 15% contingency and 40 for shipping.

| | V2, 1 layer | A · Lite | B · Core | C · 2 layers |
|---|---|---|---|---|
| Cost | 1,534 USD · 1,689 EUR | **601 USD · 647 EUR** | 732 USD · 782 EUR | 904 USD · 953 EUR |
| Prudent budget | 1,804 USD · 1,982 EUR | **731 USD · 784 EUR** | 881 USD · 940 EUR | 1,079 USD · 1,136 EUR |
| Feeder | C1 to C4 | Trommel, C2 and C4 | Trommel, C2, C3 and C4 | Same as B |
| Separation drops | 3 | 2 | 3 | 3 |
| Bins | 12 or 18 | 12 | 12 or 18 | 24 to 36 |
| Servos | 1, rotating | 0 | 0 | 1, fixed |
| Stepper motors | 5 | 3 | 4 | 4 |
| Print time | 351 h | About 100 h | About 130 h | About 160 h |
| Main risk | Cost and size | Two drops may not suffice, plus trommel | Trommel may not meter cleanly | Lever may not fit in 20 mm gap |
| Best if | You want to sort now with zero redesign | You want to learn fast and spend little | P1 shows three drops are required | Two passes prove inconvenient in practice |

### Recommendation: tier A, ready for B

1. **It is the cheapest option** and tests the two biggest unknowns early: two drops and the trommel.
2. **Upgrading to B adds parts rather than replacing them.** The plate reserves space for C3 and the board leaves one driver free. B costs about 131 USD more, of which 89 USD is the 4K camera.
3. **C can wait.** A second pass on the pins bin delivers over 20 categories with no extra hardware.

## Licensing stance

- **No third-party files are committed.** Basically's material stays local only. See [attribution](../../ATTRIBUTION.md).
- **Geometry derived from V2 inherits CC BY-NC-SA 4.0**: credit the source, non-commercial use only, share alike.
- **Patches to V2 software or firmware keep MIT + Commons Clause.**
- **Nothing is copied from the four unlicensed companion repositories** without written permission.
- **A license for our original content is still undecided.** We propose CC BY-NC-SA 4.0 for designs and docs (matching V2) and MIT for code not derived from V2.

This summary is not legal advice.

## Accepted risks

| Risk | Why we accept it | Warning sign and response |
|---|---|---|
| Two drops may fail to singulate | V2 says two are likely sufficient, and a belt variant already runs that way | Over 2% doubles in P1: add C3 |
| The trommel has no test evidence | Testing costs about 80 USD and C1 remains available | P2 or P3 fails: revert to C1 (+40 cm loading height) |
| The stator does not fit 220 mm | Only 2 or 3 parts per machine | Outsource printing to a 256 mm bed |
| Stall detection is lost | V2's board includes it, for about 100 USD more | Position drift: home more often and, if needed, enable SKR Pico DIAG jumpers |
| The reject tray is lost | With no door, the chute always ends over a bin | Bin 12 takes over that role; requires a patch validated in P7 |
| Maintaining a V2 patch | Without it, startup aborts with fewer than five motors | Pin a V2 commit and update only deliberately |
| Internet and external API dependency | Training our own model is out of scope | School firewall blocks it: verify before buying |
| Audience may shrink | SPIKE sets will stay in classrooms for years | Revisit scope once 2027–2028 programs are published |
| Prices may move ±20% | Mixes catalog, shop and estimate figures across dates and regions | Re-quote before purchasing |

## Open questions

Without an answer, we proceed with the default. The first eight block the CAD.

| # | Question | Default | What it changes |
|---:|---|---|---|
| 1 | Which sets must be sorted? | SPIKE Prime 45678 | EV3 or mission models require repeating the size analysis |
| 2 | Are 12 bins per pass enough? | Yes | With 18, pieces over 50 mm are lost |
| 3 | Start with tier A? | Yes, ready for B | Cost, print time and test order |
| 4 | Is the trommel mandatory or optional? | Optional | With trommel: 1.05–1.15 m mouth on a 75 cm table. With C1: 1.50 m |
| 5 | Which printer is available? | 220 × 220 mm; stators outsourced | At 256 mm everything fits. At 180 mm rotors and gears must also be outsourced |
| 6 | Can boards be cut and drilled? | Store cuts and home drill | Without that, stick to 2020 extrusion |
| 7 | Which laptop, OS and network? | Can boot Ubuntu 24.04, with internet | Otherwise the Orange Pi returns (+~245 USD) |
| 8 | Maximum budget? | 784 EUR (tier A prudent budget) | Decides whether B is feasible |
| 9 | Who operates it and with what supervision? | Ages 9–16 with an adult | Guards, table height and stop button |
| 10 | Is FLL the only target? | No: successors and school robotics too | Longevity and framing |
| 11 | License for original content? | As proposed in this ADR | Without one, nobody else can reuse it |
| 12 | Contact Basically? | Yes, before reusing anything from the four unlicensed repos | Also clarifies fundraising by sorting |

## Consequences

If accepted:

- CAD starts with the base, doorless chute and channel mounts. The trommel is drawn as a separate module.
- V2's layer modules, top interface and rotating electronics will not be compatible.
- Four software changes on top of V2 must be maintained: accept fewer than five motors, route discards to the review bin, link C2 straight to C4 without C3, and add a firmware profile combining feeder and chute on the SKR Pico.

If rejected, the safest fallback is building a 1-layer V2 as published.

## Conditions to move to `Accepted`

1. Answers to questions 1 to 8, or explicit acceptance of their defaults.
2. Results of [tests P1 to P5](../research/02-design-principles-and-cost-impact.md#9-tests-before-cad), recorded in the devlog.
3. Approval by the project owner.

In the meantime, we can draw only what the tests themselves require: the trommel cradle and flights, the test chute and the channel mounts.
