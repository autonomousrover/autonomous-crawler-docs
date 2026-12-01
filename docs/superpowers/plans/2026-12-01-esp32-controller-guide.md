# ESP32 controller guide implementation plan

**Goal:** Publish the practical ESP32 controller design, breadboard wiring and remote-control explanation requested by the user.

**Architecture:** Static HTML/CSS follows the existing notebook. Source JSON defines the breadboard nets and SVG/CSV exports. A small pure JavaScript state model powers an explicitly educational controller demo.

**Tech stack:** Python standard library for SVG/CSV generation and electrical topology checks; native browser modules and Node test runner.

## Tasks

1. Record source-backed model, stock interface limits, candidate ESC/servo, buffer datasheet and ESP header allocation in `docs/research/005-controller-bench-sources.md`.
2. Write failing tests for disarmed startup, neutral-only arming, bounded PWM, throttle ramp, dead-man release, 250 ms freshness timeout, physical-stop latch and no automatic rearm. Implement `controller/control-model.js` and tests.
3. Define `controller/wiring.json`, generate schematic/breadboard SVG and CSV via `scripts/build_controller_diagrams.py`, and validate connected rows, component pin mapping, disabled unused channels and separation of 5 V/6 V/pack power. Diagrams must remain readable without JavaScript.
4. Build `controller/index.html`, `controller/controller.css`, `controller/demo.js` with component roles, exact Redcat conversion, connection tables, local Wi-Fi control procedure, firmware contract and bench acceptance steps. Add entry links on home, gallery, README and hardware notes.
5. Run model/topology tests, link/asset checks and render inspection at desktop/mobile sizes. Obtain focused review. Commit/push Pages and verify deployed diagrams, model behavior and source files.

No firmware upload, vehicle operation, component purchase or unmeasured physical qualification is claimed by this documentation task.
