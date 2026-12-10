<p align="center"><img src="assets/logo.png" alt="Autonomous Crawler: a solar-powered trail rover" width="144" height="144"></p>

<h1 align="center">Autonomous Crawler</h1>

<p align="center">A small rover. A measured path to autonomy.</p>

<p align="center"><a href="https://autonomousrover.github.io/autonomous-crawler-docs/">Planning website</a> · <a href="https://autonomousrover.github.io/autonomous-crawler-docs/visuals/">3-D gallery</a> · <a href="docs/engineering-handoff.md">Engineering brief</a> · <a href="https://github.com/autonomousrover/autonomous-crawler-docs/issues">Engineering questions</a></p>

---

We're planning a solar-powered autonomous RC crawler for rough outdoor trails, using open source tools to explore the design before committing to hardware.

The work brings together vehicle mechanics, camera perception, route following, energy management, and wireless positioning. A connected digital twin will help compare design choices against measurements from the real vehicle and terrain.

**Current stage: numerical engineering experiments.** Hardware choices, performance, radio coverage, and cost estimates remain hypotheses to validate. This repository contains planning documents and the website; the [experiment notebook](https://autonomousrover.github.io/autonomous-crawler-docs/experiments/) presents executed simulations. Physical measurements and vehicle firmware remain future work.

## Research history and build organization

Start with the [system overview](https://autonomousrover.github.io/autonomous-crawler-docs/systems/),
[milestone graph](https://autonomousrover.github.io/autonomous-crawler-docs/systems/graph.html)
and [classified evidence](https://autonomousrover.github.io/autonomous-crawler-docs/systems/evidence.html).
The main navigation follows Project, Systems, Evidence and History. Detailed work
includes the [controller-centered experiment program](https://autonomousrover.github.io/autonomous-crawler-docs/experiments/controller-program.html)
and [open-source software reference](https://autonomousrover.github.io/autonomous-crawler-docs/software/).
EXP-001 has executed a host command-state replay; the next registered protocols
cover Pi wake/power, direct GNSS, camera capture and edge/cloud/hybrid processing.
They preserve the proposed local ESP32 actuator owner and distinguish future
physical work from software-model results.

Follow the [directed research history](https://autonomousrover.github.io/autonomous-crawler-docs/history/graph.html)
or [stage notebook index](https://autonomousrover.github.io/autonomous-crawler-docs/history/)
from the original question through requirements, sourced hardware, executed
models, CAD and visual exports, publication and planned physical measurements.
Every existing page includes registered stage facts, recorded tool versions or
explicit historical gaps, parts/manual references and lineage links.

The [research workflow](research/README.md) explains the lab-first publication
sequence, stable stage IDs, source/page maps, historical artifact hashes and the
installed Codex plugin/project agents. Existing public URLs remain available.

## ESP32 steering and throttle controller

The [controller guide](https://autonomousrover.github.io/autonomous-crawler-docs/controller/) explains the ESP32's role, a worked brushed Redcat Ascent-18 HS conversion, a numbered breadboard and signal schematic, and a proposed local Wi-Fi remote. Its interactive command model illustrates arming, bounded pulses and loss of link; it does not control hardware. The owned vehicle/revision and physical compatibility remain unconfirmed.

Run `npm test` for replay/controller tests and `npm run build:controller` to regenerate SVG/CSV from `controller/wiring.json`. No flashed controller firmware is claimed.

## Start here

Read the [executed simulation reports](https://autonomousrover.github.io/autonomous-crawler-docs/experiments/) and inspect the [reproducible lab](https://github.com/autonomousrover/autonomous-crawler-lab).

| Document | What you'll find |
| --- | --- |
| [Engineering handoff](docs/engineering-handoff.md) | Project scope, evidence status, source history, and proposed experiments |
| [Requirements](docs/requirements.md) | User-stated goals, working assumptions, and questions to resolve |
| [Architecture](docs/architecture.md) | Navigation alternatives and candidate open source simulation tools |
| [Hardware](docs/hardware.md) | Component inventory, illustrative calculations, and historical budget estimates |
| [Research archive](docs/research/001-initial-codex-research.md) | The original six-turn Codex engineering discussion |
| [Context preservation](docs/research/002-context-preservation.md) | Keeping source discussions and handoffs useful across sessions |

## Research tracks

- **Move:** steering, suspension, traction, stability, and obstacle clearance on rough terrain.
- **See:** evaluate trail and hazard recognition using real photographs at rover-camera height.
- **Navigate:** compare mapped routes, camera guidance, and GPS-free positioning with three proposed UWB towers.
- **Sustain:** measure drive and compute loads, model solar charging, and plan energy reserves.
- **Connect:** test radio coverage, antenna placement, interruptions, and onboard operation during outages.
- **Simulate:** connect useful physics, perception, energy, and radio models through shared parameters and repeatable runs.

## Proposed roadmap

- [ ] Measure the vehicle, trail, and operating constraints.
- [ ] Build a real-image perception benchmark.
- [ ] Compare a simple vehicle simulation against physical measurements.
- [ ] Measure the energy budget and solar charging behavior.
- [ ] Test one ranging-radio pair along the route before expanding to towers.
- [ ] Run short, supervised navigation experiments and record stop behavior.
- [ ] Connect calibrated models into repeatable mission experiments.

## Take part

Bring a measurement, a reproducible experiment, a useful primary source, or a clearly framed engineering question. Read the [contribution guide](CONTRIBUTING.md) before proposing a change. Keep requirements, research hypotheses, and measured results distinct.

## Website

The site is static HTML and CSS with local images. The simulation gallery includes a locally bundled Three.js player. Preview from this directory:

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000`. GitHub Pages is intended to publish the root of `main`; `.nojekyll` keeps the static files unchanged.

## Provenance

The research archive identifies its original Codex thread and preserves the returned user and assistant messages. The earlier vehicle plan and original ChatGPT transcript have not yet been supplied. Earlier technical recommendations and prices have not been independently verified. See the [source-completeness record](docs/engineering-handoff.md#source-completeness).

## Publish new experiment reports

Commit and push the lab first. With the lab virtual environment installed, run:

```sh
../autonomous-crawler-lab/.venv/bin/python scripts/build_reports.py --lab ../autonomous-crawler-lab
```

The renderer refuses a dirty lab checkout, copies notes into `docs/experiments/`, publishes static HTML and figures in `experiments/`, and pins source links to the lab commit. Commit and push this documentation repository to update Pages. Repository topics and descriptions are configured in GitHub.

## Publish simulation visuals

The [3-D gallery](https://autonomousrover.github.io/autonomous-crawler-docs/visuals/) contains 21 recorded MuJoCo mechanics cases, eight kinematic navigation replays, an orbitable native KiCad carrier, four static 3-D renditions, and six scientific plots. Playback interpolates exported states; it does not rerun physics in the browser. Navigation vehicle geometry is explanatory. The carrier shows a preliminary bare board.

Commit and push updated lab exports first. With both repositories checked out side by side:

```sh
python3 scripts/sync_visuals.py --lab ../autonomous-crawler-lab
npm ci --ignore-scripts
npm test
npm run build:visuals
../autonomous-crawler-lab/.venv/bin/python scripts/build_reports.py --lab ../autonomous-crawler-lab
```

`sync_visuals.py` requires a clean lab checkout, verifies poster hashes and pins the source commit in `visuals/provenance.json`. It copies the data, native GLB and static renditions. Rendering/export commands and their limits are documented in the lab's `notes/visual-replays.md` and `notes/pcb-3d.md`. Commit the generated bundle and assets; Pages requires no Node runtime or external CDN.
## Visual experiment review

Open the [visual review and screenshot gallery](https://autonomousrover.github.io/autonomous-crawler-docs/review/)
for sixteen full-resolution browser captures of the resulting work. The
[EXP-001 visual results](https://autonomousrover.github.io/autonomous-crawler-docs/controller/results.html)
include eight trace figures and all 466 recorded event rows. Rendering is separate
from the original Node replay; producing versions and hashes are recorded in the
[visual publication notebook](https://autonomousrover.github.io/autonomous-crawler-docs/history/stages/controller-results-visuals-v1.html).


## Publishing major interactive experiments

The site uses Engineering Story0.3.1 and Research Workflow0.6.0. Keep the producing lab snapshot committed and clean, then sync it and run both engineering adapters against that same full commit.

```sh
python3 scripts/sync_research.py --lab ../autonomous-crawler-lab
python3 scripts/build_integrated_engineering.py --lab ../autonomous-crawler-lab --revision FULL_LAB_COMMIT
python3 scripts/build_solar_engineering.py --lab ../autonomous-crawler-lab --revision FULL_LAB_COMMIT
python3 scripts/build_research.py
python3 scripts/build_research.py --check
python3 scripts/check_research.py --source-repo https://github.com/autonomousrover/autonomous-crawler-lab=../autonomous-crawler-lab
# research/project.json maps legacy docs/lab evidence URLs to these current clones.
```

Before the build, update `research/publication-plan.json` for each new executed interactive experiment, including a completed planned stage. Record a reasoned feature or retain-current decision and reconcile software usage. Update the three or four cards in `research/showcase-selection.json` when the evidence warrants it. Previews must be registered experiment artifacts, with exact hashes and pinned viewer sources.

The builder enforces this review and automatically preserves the confirmed outgoing showcase when the display fingerprint changes. Its deployment source, timestamp and evidence must come from an observed successful Pages deployment. Copies come from Git objects; frozen pages and native viewers retain their original bytes. A prepared plan always reports `published:false`.

After deployment, verify the hosted controls and responsive layout, capture actual pages with source/time/tool provenance, and record the new confirmed edition. Keep that gallery and its directed replacement history above the full research DAG. Do not rewrite prior runs or imply physical validation. Older breadboard evidence remains linked separately from the featured demonstrations.

## Repository move

This repository moved from `pwdel` to `autonomousrover` on December 9, 2026.
Current repository and website links use the organization. Historical notebooks,
commit-pinned artifact URLs, import manifests and preserved showcase editions
retain their original provenance identities and hashes; GitHub redirects their
repository links. The documentation-selected lab commit is unchanged by the move.
