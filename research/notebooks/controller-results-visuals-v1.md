# EXP-001 visual results and publication review

## Question
Can a reader inspect every recorded case, trace its values to immutable evidence, and distinguish executed host results from the proposed hardware workbench?

## Hypothesis
A separate visual publication can preserve all eight cases and 466 event rows, including inhibited outputs and same-time events, with time and pulse units. This is a presentation acceptance claim, not a new controller experiment.

## Inputs and assumptions
Byte-identical events.csv, summary.json and run-manifest.json from lab commit ea2df8973e9ece6291877d6fb122f14630e0b34c are archived under research/evidence/controller-replay with a SOURCE.json hash ledger. The original run used Node 26.13.1. Synthetic milliseconds and illustrative microseconds are inherited unchanged. No model is rerun.

## Procedure
The stage was registered as planned before rendering. Run `MPLCONFIGDIR=/private/tmp/crawler-matplotlib ../autonomous-crawler-lab/.venv/bin/python scripts/render_controller_results.py`, then `python3.11 scripts/build_research.py`. Rendering used Python 3.11.15 and Matplotlib 3.11.2; see the hashed figure manifest. Use the browser to capture the publication screens, saving unaltered JPEGs and source URLs to the visual review page.

## Observations and raw results
Eight SVG figures and matching PNG downloads show requested ESC pulses, permit and discrete state. The page preserves all 466 raw rows in case-specific tables. Startup has two records at time zero; physical-stop pulses stay missing rather than becoming zero. Sixteen unaltered browser screenshots are saved with capture URLs, source revision and input/output hashes. The new visual report links to the original notebook, controller overview, breadboard, focused program, software catalog and full historical graph.

[Visual results](https://pwdel.github.io/autonomous-crawler-docs/controller/results.html)

[Screenshots and visual index](https://pwdel.github.io/autonomous-crawler-docs/review/)

## Failures and exclusions
No source case or recorded row is excluded. No new simulation was executed. Points show records; step lines guide the eye between them and do not add observations. Startup points overlap because their timestamps match, so the table remains necessary. The renderer initially needed a writable Matplotlib cache directory; this does not change the archived inputs or results.

## Interpretation
The figures make the saved host-model result inspectable. Eight passed acceptance cases support only the recorded software state model. Controller diagrams and breadboard drawings remain design proposals. Screenshots document publication appearance rather than physical measurements.

## Limitations
No Wi-Fi transport, MCU firmware, electrical behavior, real vehicle, powered braking or stopping distance is established. The historical Node execution and current Matplotlib rendering are separate producing environments. Browser screenshots can become outdated after future page changes; the capture ledger identifies their source revision.

## Next steps
Use the visual results to review EXP-001, then execute the already registered EXP-002 Pi lifecycle protocol. Require trace figures and readable visual evidence on future executed experiment pages.
