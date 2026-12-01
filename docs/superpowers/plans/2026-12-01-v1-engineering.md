# Version-one engineering implementation plan

The user authorizes execution, installation of open source tools, public repositories, and ongoing Pages publication. Execute inline; source research proceeds independently.

## Deliverables and evidence

1. Publish `pwdel/autonomous-crawler-docs` and `pwdel/autonomous-crawler-lab`; enable project Pages for the documentation repository. Evidence: repository APIs, matching pushed commit hashes, successful live HTTP response.
2. Research inexpensive commercial crawlers and DigiKey ESP32/GNSS candidates. Evidence: dated primary-source specifications, exact component identifiers, supplier links, explicit unknowns.
3. Install isolated numerical, solar and rigid-body tools plus ngspice and KiCad. Evidence: executable versions and dependency lock. Use MuJoCo as a macOS-supported rigid-body addition; retain the previously discussed pvlib for solar modeling. ROS/Gazebo and detailed soil models remain future fidelity upgrades, not claims about this batch.
4. Run mechanical experiments across friction, slopes, center of mass, payload, and obstacles; run electromechanical drive/control transients and stopping cases. Evidence: seeded inputs, raw CSV/JSON, figures, expected limiting cases, tests.
5. Run basic solar/battery experiments, compute duty-cycle and Pi wake/shutdown/restart experiments, and Wi-Fi timeout/GNSS navigation sensitivity. Evidence: multiple cases per subsystem with hypotheses, methods, outcomes and limitations.
6. Produce a KiCad carrier-board layout and connectivity map for an off-the-shelf-module prototype. Evidence: native board, exports, net/pin map, DRC report; explicitly distinguish a preliminary layout from a fabrication-ready board and show unresolved routing/footprints.
7. Publish notes and figures to the documentation repository and browsable Pages experiment reports, linking back to exact lab commits. Keep original source context intact.
8. Audit every requested subsystem and publish a reproducibility inventory and next physical measurements. Treat simulation as model evidence, not real-vehicle validation.

## Modeling boundaries

Version one assumes Wi-Fi, ESP32 primary control, GNSS input and a switchable secondary Pi. Hardware-independent interfaces allow later cellular transport. Initial masses, friction, motor constants, power draws and terrain values are declared engineering assumptions until independently measured. No hardware purchases are authorized or performed. Model watchdog/reset, a physical motor-stop input, logic power separation, motor currents and Pi shutdown handshakes; preserve raw failures as well as successes.
