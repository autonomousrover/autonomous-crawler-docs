# Controller guide verification

Verified 2026-12-01. Scope: published design explanation and educational browser model. No physical vehicle, connected ESP32, flashed firmware, electrical measurements or braking tests are claimed.

## Requirement evidence

| Requested outcome | Artifact / check |
| --- | --- |
| Simplified schematic | `controller/assets/controller-overview.svg` separates command and power paths; `signal-schematic.svg` identifies U1 pins, Q1/Q2 and pull networks. Both visually inspected in Chrome. |
| Breadboard test layout | `controller/assets/breadboard.svg`, generated from `controller/wiring.json`; terminal CSV includes component leads, jumpers and off-board harness. Upper 40 rows, notch orientation, terminal identities and bus definitions stated. |
| What ESP32 does | Controller page explains bounded requests, pulse generation, throttle effort versus measured speed, supervisor role and future Pi/GNSS additions. |
| Connection to exact model | Worked example names brushed Redcat Ascent-18 HS, RER28451, RER30068, RER21791 and RER31100; explains replacing combined electronics and verifying aftermarket harnesses. Ownership/revision remains an explicit assumption. |
| Remote operation | Local SoftAP sequence, proposed command format, arming/dead-man/freshness contract and separate roles of GitHub Pages and INJORA Link. |
| Interactive explanation | Eight Node behavior tests cover startup, synchronization, ramp/release, bad packets, stale receive-first ordering, timeout, reconnect, physical switch and stop semantics. Browser checks confirm neutral synchronization, release, lost-link latch, reconnect latch and switch reopen/reclose inhibition. |
| Wiring consistency | Five Node topology tests check rail isolation, DIP mapping, series enable path, unused pins and occupied holes. They do not prove voltage/current/thermal suitability or physical contact behavior. |
| Presentation / integration | Chrome desktop and 390 × 844 mobile preview; no page overflow at 390 px. Diagrams open full-size. Home, gallery, hardware note, README and report navigation link to the guide. All local HTML links/assets resolve and all three SVGs parse. |

`npm test`: 19 passing (13 controller tests plus six existing replay tests). `npm run build:controller` regenerates SVG/CSV. A read-only review found a receive-before-expiry defect; its regression failed before the fix and passed after it. Review then found no remaining Important/Critical issues.

Physical qualification remains separate: identify owned hardware, inspect polarity, measure logic levels and endpoints, confirm BEC voltage/current, select rated protection/wiring, test reset/backfeed, implement/verify firmware and an independent watchdog, and measure actual stop/rollback behavior before ground operation.
