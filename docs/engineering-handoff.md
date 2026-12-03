# Engineering handoff

Status: active version-one engineering, 2026-12-01. This document summarizes the [imported Codex discussion](research/001-initial-codex-research.md) and the [additional user guidance](research/002-context-preservation.md). It records proposals for evaluation rather than approved engineering decisions.

## Purpose and scope

Develop a fully autonomous outdoor vehicle project and document its planning in a GitHub Pages repository inside a new organization owned by the user. The research concerns an RC crawler with solar energy, camera perception, mapped navigation, radio connectivity, and an open source digital twin.

The user asked for open source simulation of rough-road driving, solar power, recognition using real photographs, antenna-based connectivity, and mechanical sizing. Later questions explored a predetermined track, QGIS, and three solar-powered positioning towers without GPS over approximately 12 acres.

The earlier assistant described a Raspberry Pi, a single camera, and grades up to 30 degrees. Those details are consistent across its responses but the underlying vehicle plan was not included in the imported thread. They need user confirmation before becoming requirements.

## Executed V1 notebook

Read the [published experiment index](../experiments/index.html), [version-one verification record](verification.md), and [lab repository](https://github.com/pwdel/autonomous-crawler-lab). The notebook includes mechanics, drive/navigation, solar/battery, switched-compute supervision, task scheduling, electrical transients, a preliminary routed carrier, and a first motor-energy coupling. Each report links to a committed lab snapshot and distinguishes model outcomes from physical validation.

## Reading map

| Topic | Working record |
| --- | --- |
| Product/system acceptance and supporting research | [System overview](../systems/index.html), [milestone graph](../systems/graph.html), [classified evidence](../systems/evidence.html) |
| Controller-first experiments and processing/power/location choices | [Experimental program](../experiments/controller-program.html), [new user request](research/006-controller-study-request.md) |
| Open-source software by experimental role and actual project use | [Software platforms](../software/index.html) |
| Requirements, assumptions, and unresolved questions | [Requirements](requirements.md) |
| Vehicle software, navigation alternatives, simulation tools, and interfaces | [Architecture](architecture.md) |
| Component categories, provisional costs, and mechanical/electrical calculations | [Hardware](hardware.md) |
| ESP32 steering/throttle schematic, breadboard and remote control | [Controller guide](../controller/index.html), [source record](research/005-controller-bench-sources.md), [verification scope](controller-verification.md) |
| Original source messages and earlier recommendations | [Codex research archive](research/001-initial-codex-research.md) |
| Source preservation and future-session context | [Context guidance](research/002-context-preservation.md) |

## Decisions and evidence

Organization creation is deferred. The user authorizes two public repositories under `pwdel`: `autonomous-crawler-docs` for documentation and Pages, and `autonomous-crawler-lab` for reproducible experiments. They may move into an organization later. Version one uses an ESP32 primary controller, Wi-Fi connectivity, a GPS/GNSS module sourced preferably from DigiKey, and a Raspberry Pi as an externally switched secondary processor. Later cellular connectivity is an extension. Start with inexpensive commercial crawlers and simulate mechanical, energy, computational, drive/control, and PCB integration behavior. Publish experiment notes and update both repositories as work proceeds. Component selection remains provisional until measured hardware confirms model inputs.

Three towers and no GPS are a user-proposed configuration to investigate. Earlier recommendations about radio range and field performance are unvalidated. Preserve the alternative designs until measurements show which can satisfy the route's clearance and availability needs.

The source contains links to open source projects, but no verified paper bibliography. Hardware purchase links, current pricing, supported software versions, licenses, model-weight permissions, and technical citations must be checked before they support an engineering commitment. Citation IDs embedded in the original answers are session-specific and cannot serve as standalone references.

## Proposed experimental sequence

1. Measure the crawler and route: mass, dimensions, trail width, slopes, surface types, clearances, obstructions, and candidate tower positions.
2. Capture photographs and video from the proposed camera position. Label traversability and hazards; evaluate by separate route segments or recording sessions.
3. Create a simple vehicle and obstacle-course model; compare steering, climb, clearance, and stop behavior with measured results.
4. Measure electrical demand while driving, idling, computing, transmitting, and stalled. Compare it with actual solar generation and charging losses.
5. Test a single ranging-radio pair at the intended tower and crawler mounting heights before buying a complete tower system. Record dropouts and range error at measured checkpoints.
6. Test navigation and supervised stop behavior on a short controlled route, including localization uncertainty, camera failure, low power, and lost connectivity.
7. Connect the useful models into repeatable experiments with common units, coordinate frames, timestamps, configurations, and recorded outcomes.

These are proposed experiments, not executed tests. Numerical pass/fail limits depend on the confirmed vehicle and operating environment.

## Source completeness

The available Codex export contains six conversation turns. User and assistant messages are preserved; tools and internal reasoning are excluded. The original ChatGPT conversation, the earlier vehicle plan, any podcast transcript, and a public provenance URL remain unavailable. Add those sources separately when supplied, retaining their origin rather than attributing them to this Codex thread.

## Afton72-hour feasibility, December3,2026

The [audited mission](../history/stages/afton-solar-mission-038.html) now couples state power, official terrain, bounded motor/traction and location/date-specific clear-sky solar input. The [interactive replay](../engineering/afton72/index.html) retains21cases and exact per-step energy/phase ledgers.

Conditional reference outcome:187.5m uphill and33.93m rise completed with assumed charging and ideal parking. This does not establish continuous operation: the always-requested awake Pi is powered for3.50of72hours. The charging-inhibited control stops near156m; low torque,low traction,powered holding,no brake and aged reserve fail separately. The [power budget](../history/stages/afton-power-budget-035.html) and [route study](../history/stages/afton-route-energy-036.html) expose assumptions. The [failed packaging attempt037](../history/stages/afton-solar-mission-037.html) remains preserved.

Priority hardware work is battery/charging/protection and shutdown qualification, unpowered slope holding, measured state currents and duty switching, actual motor/gearing/traction calibration, then route shading. No bench/field acceptance gate is passed by this study. Original trail photos remain local.

## Bounded Pi and shared-pack study, December3,2026

The [new replay](../engineering/pi-wake-battery/index.html) compares116retained21day cases with a common daylight observation requirement. [039](../history/stages/pi-wake-control-039.html) models local ESP32 admission/request-ack/fault isolation; [040](../history/stages/battery-mass-screen-040.html) audits six complete2S packs and replacement mass; [041](../history/stages/pi-battery-mission-041.html) preserves fixedSOC/bounded/forecast outcomes; [042](../history/stages/pi-service-priority-042.html) separately gives pending tasks priority over driving.

Model-supported decision: use bounded Pi sessions, one shared pack and a fixed control/task energy reserve.850mAh is the smallest documented-mass numerical candidate passing the clear Afton service target;2200mAh is the smallest tested candidate passing the declared three-daylow-harvest Afton target. These are bench shortlists, not qualified purchases or autonomous charging designs. Every tested synthetic uphill90%service target still fails, even after service priority improves counts at a distance cost. Larger initialSOC grants extra startingWh; later cycle records track remaining initial-origin energy rather than pretending day7is automatically solar-only.

Review retained15late partial-task continuity defects in12old fixedSOC comparator records; original data is flagged and preserved, while future host code fails work interrupted by isolation. The bounded/service-first producing runs are unaffected. All original72h references reproduced exactly; independent row/energy/input-output auditing and separate actual browser capture provenance accompany the notebooks. The deployed viewer uses a2.835MBdisplay derivative; exact raw evidence remains at immutable lab URLs.

Next decision depends on measured whole-board sleep/poll and bounded task energy, pack/charger/protection and switch/reserve qualification, unpowered slope holding, actual drivetrain calibration and woodland irradiance. Gens ace's retrieved guide requires supervised out-of-model charging; no tested candidate is approved for unattended installed solar charging. System/vehicle acceptance remains pending.
