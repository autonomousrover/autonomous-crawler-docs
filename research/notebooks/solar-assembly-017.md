# Complete solar, battery and electronics native CAD

## Question
What size, component-level mass and CG result when the full solar and protected compute system is packaged?

## Hypothesis
The preregistered source is [configs/solar/cad-protocol.json](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/configs/solar/cad-protocol.json) at `2d35f048e26a71109bb91038ed5b1433399c5ac6`. Predicted outcomes, all case parameters and acceptance criteria were committed before execution. Later controls and trace corrections have their own registered stages. No numerical result establishes physical acceptance.

## Inputs and assumptions
The [147-row component inventory](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/configs/solar/inventory.csv) gives row-total masses in grams, quantities, inclusion scopes, source links and estimate bases. The base rover excludes the battery and complete payload; each is counted once. Read the [original plan](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/notes/solar-plan.md) and [primary-source findings](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/research/sources/solar-2026-12-02/findings.md). Most assembly masses are allocations. Sensitivity ranges are not measured tolerances or confidence intervals.

## Procedure
[Execution manifest](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/results/solar-packaging/run-manifest.json) records the producing command, source/input/output hashes and applicable versions. Registered cases ran after their input freeze.

- Python 3.11.15 — Producing model / plotting / native CAD runtime
- build123d 0.13.0 — Producing model / plotting / native CAD runtime
- cadquery-ocp-novtk 8.0.1.1.0 — Producing model / plotting / native CAD runtime
- Three.js 0.187.0 — Later interactive native geometry / recorded-data visualization; not simulation engine

Screenshots were captured later from the committed viewer source in the capture metadata. Capture versions do not replace the original execution versions.

## Observations and raw results
Four native CAD cases retain fit failures. Expanded P126 payload: 886.00652g nominal, 1031.40152g high. P105: 1003.78476g nominal, 1160.07976g high. The expanded shell is 190×130×100mm. Service conflicts, native boolean limitations, unrouted leads and actual chassis fit remain unresolved.

![Result figure](https://raw.githubusercontent.com/pwdel/autonomous-crawler-lab/df07e5b304a9616502be2444951a8372ab4fdc0e/results/solar-packaging/expanded-solar-custom-P126/dimensions-top.svg)

![Actual browser screenshot](https://raw.githubusercontent.com/pwdel/autonomous-crawler-lab/df07e5b304a9616502be2444951a8372ab4fdc0e/results/visual-captures-solar-20261202/native-cad-P126.jpg)

[Capture provenance](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/results/visual-captures-solar-20261202/capture-manifest.json). Native exports, raw traces, case outcomes and hashes are registered as artifacts.

## Failures and exclusions
Every executed case remains available. Unknown OEM charging limits, low-light recovery and capacitor-manager startup remain open gates. Old enclosure controls fail. The [native CAD audit](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/notes/solar-packaging.md) distinguishes compound boolean artifacts from confirmed P105 and service conflicts. The [independent motion review](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/notes/solar-dynamics-review.md) identifies wheel interference and seven original cross-slope false passes. Use the [corrected trace classifications](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/results/solar-adjudication/adjudicated-summary.json) for published motion claims. Original summaries remain unchanged.

## Interpretation
The [integrated decision](https://github.com/pwdel/autonomous-crawler-lab/blob/df07e5b304a9616502be2444951a8372ab4fdc0e/notes/solar-feasibility.md) separates energy, protected power, packaging and motion findings. Full-geometry motion is interference-limited. Mass-only controls keep the complete mass and inertia but disable payload contacts, so they do not establish a collision-free installation. Hypothetical charging and sleep schedules do not prove physical energy autonomy.

## Limitations
Actual hardware, torque, traction, route, solar generation and compute demand remain unmeasured. Native panel geometry differs from board envelope proxies. Supplier cables are unrouted. Printed mass uses declared material density; group inertia uses cuboid approximations. Battery limits, protection settings, reserve cold start, mount strength, thermal behavior, EMC, weather sealing and backfeed need circuit and bench qualification.

## Next steps
Measure the actual rover, battery and route. Resolve the charge profile, reserve bias, collision-free mounts, thermal behavior and protection ratings in new registered revisions. No physical system acceptance is claimed.
