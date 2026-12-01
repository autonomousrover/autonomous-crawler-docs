# Engineering handoff

Status: research consolidation, 2026-11-30. This document summarizes the [imported Codex discussion](research/001-initial-codex-research.md) and the [additional user guidance](research/002-context-preservation.md). It records proposals for evaluation rather than approved engineering decisions.

## Purpose and scope

Develop a fully autonomous outdoor vehicle project and document its planning in a GitHub Pages repository inside a new organization owned by the user. The research concerns an RC crawler with solar energy, camera perception, mapped navigation, radio connectivity, and an open source digital twin.

The user asked for open source simulation of rough-road driving, solar power, recognition using real photographs, antenna-based connectivity, and mechanical sizing. Later questions explored a predetermined track, QGIS, and three solar-powered positioning towers without GPS over approximately 12 acres.

The earlier assistant described a Raspberry Pi, a single camera, and grades up to 30 degrees. Those details are consistent across its responses but the underlying vehicle plan was not included in the imported thread. They need user confirmation before becoming requirements.

## Reading map

| Topic | Working record |
| --- | --- |
| Requirements, assumptions, and unresolved questions | [Requirements](requirements.md) |
| Vehicle software, navigation alternatives, simulation tools, and interfaces | [Architecture](architecture.md) |
| Component categories, provisional costs, and mechanical/electrical calculations | [Hardware](hardware.md) |
| Original source messages and earlier recommendations | [Codex research archive](research/001-initial-codex-research.md) |
| Source preservation and future-session context | [Context guidance](research/002-context-preservation.md) |

## Decisions and evidence

The user has requested a new GitHub organization they own, named Autonomous Crawler, and a Pages planning repository. The chosen slug is `autonomous-crawler` and the intended repository is `autonomous-crawler.github.io`. A simple crawler logo and polished repository/site presentation are authorized. No specific chassis, navigation stack, positioning radio, panel, battery, or perception model is approved by the available discussion.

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
