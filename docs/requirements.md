# Requirements and open questions

Source: [original Codex research](research/001-initial-codex-research.md) and the current project request. Status labels describe the available evidence, not engineering validation.

## User statements

| Statement | Status |
| --- | --- |
| Establish a new GitHub organization owned by the user | Requested; display name Autonomous Crawler, slug `autonomous-crawler` |
| Create a GitHub Pages repository for autonomous-vehicle project planning | Requested |
| Explore a fully autonomous crawler project | Project goal; operating limits needed |
| Prefer open source tools for a full simulation/digital-twin workflow | Explicit research constraint |
| Simulate rough-road motion, solar usage, photo recognition, antenna connectivity, and sizing | Explicit research scope |
| Explore staying on a predetermined track using QGIS or another mapping tool | Requested investigation |
| Consider three solar-powered positioning towers with no GPS over 12 acres | Earlier alternative; V1 now assumes GNSS and Wi-Fi |
| Preserve source discussion and a structured engineering handoff for future sessions | Requested documentation approach |

The phrase “six linear acres” appears in the source. Acres are an area measure; route length and property dimensions must be measured rather than inferred from that phrase.

## Current authorized V1 work

Two public personal repositories, with documentation and Pages in `pwdel/autonomous-crawler-docs` and executable experiments in `pwdel/autonomous-crawler-lab`. ESP32 is primary, GNSS is included, Wi-Fi is available, cellular is a later extension, and the Raspberry Pi is an externally switched secondary system. Research inexpensive commercial crawlers and DigiKey parts; install and run subsystem simulations, vary experiments, record notes and publish updates to both repositories. See the [execution plan](superpowers/plans/2026-12-01-v1-engineering.md) and [reports](../experiments/index.html).

## Assumptions awaiting confirmation

- RC crawler chassis, Raspberry Pi compute, one camera, and solar-assisted operation.
- Terrain containing rough trails and inclines up to 30 degrees.
- A route whose edges and obstacles require tighter accuracy than property-scale position alone.
- A local operating environment rather than road-vehicle autonomy. Exact access, supervision, people/animal exposure, and recovery procedures are unspecified.

## Engineering questions

1. What are the chassis type, steering geometry, dimensions, mass, payload, battery, and motor/controller specifications?
2. What are the actual route length, minimum width, steepest uphill/side slopes, overhead clearance, and surface conditions?
3. What speed, mission duration, availability, intervention rate, and energy reserve define success?
4. Is avoiding GPS a firm constraint or a preferred design to compare against alternatives?
5. Can the proposed tower sites maintain useful ranging links along the route through vegetation and terrain?
6. What localization and tracking error can fit within the remaining vehicle clearance?
7. What should happen after ambiguous localization, an obstacle, camera failure, a depleted battery, or a lost communication link?
8. What measurements, source imagery, existing vehicle plan, and original ChatGPT transcript can be added?
9. Which additional source materials and experimental results should be added to the public planning site as the project develops?

## Proposed acceptance evidence

Choose numerical limits after measuring the platform and route. Record navigation error at surveyed checkpoints, hazardous perception errors, stop behavior, mission completion, interventions, electrical consumption, charge recovery, and radio outages. Associate every result with its configuration and source data.
