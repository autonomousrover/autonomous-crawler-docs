# Version-one execution and verification record

The owner requested public personal repositories while organization signup is deferred. The current delivery is a reproducible numerical engineering notebook; it is not a calibrated or physically validated vehicle.

## Published locations

- Documentation repository: [pwdel/autonomous-crawler-docs](https://github.com/pwdel/autonomous-crawler-docs).
- Lab repository: [pwdel/autonomous-crawler-lab](https://github.com/pwdel/autonomous-crawler-lab).
- Planning website and experiment index: [GitHub Pages](https://pwdel.github.io/autonomous-crawler-docs/experiments/).
- Lab snapshot for these rendered reports: [`a66a13d70cff`](https://github.com/pwdel/autonomous-crawler-lab/commit/a66a13d70cffb086154cdf66b55ad77e7207804f).

## Requirement evidence

| Requested work | Authoritative evidence |
| --- | --- |
| Public repositories owned by the user, documentation plus experimentation | GitHub repository APIs return public `pwdel` repositories; remotes configured and pushed |
| Pages and polished presentation | Static homepage, generated report index, rover mark, README, contribution guide, descriptions and repository topics |
| Cheap commercial crawler starting points | [Hardware sources](research/003-v1-hardware-sources.md): Redcat Ascent-18 and FMS FCX24S; manufacturer data and unresolved mass/ESC interfaces |
| ESP32 and DigiKey GNSS | Exact ESP32-S3 dev-board and SparkFun MAX-M10S breakout ordering references, antenna/interface notes; live DigiKey commercial data unavailable (HTTP403) |
| Wi-Fi V1, cellular later | [Architecture](architecture.md), transport-independent local command freshness and timeout calculations; no modem purchase or claimed RF validation |
| Pi external off/restart and independent stop | Switched-compute state/fault traces, ngspice Pi power-latch and motor interlock equivalents, sourced external module contracts and PCB pin map |
| Mechanical systems | MuJoCo: 21 grade/friction/root/payload cases, raw CSV and MJCF; generic model with explicit differences from commercial hardware |
| Electromechanical drive/control | SciPy: 7 DC-motor/PI/traction cases, steering model,8 navigation cases,60 seeded sensitivity trials and6 timeout bounds |
| Energy and computation | pvlib: 45 operating points;28 battery runs;8 Pi cycles;7 fault scenarios;4 CPU workloads;2 cold/ready Pi offloads |
| Electrical design |8 real ngspice runs, exact decks, console logs, raw traces and figures |
| PCB connections | Native KiCad 165×100mm routed connector carrier, pin/net CSV, SVG schematic/copper, STEP, local footprints and actual DRC report |
| Connected design boundaries |12 motor-energy/compute/solar replay cases with source trace hashes and conservative first-unserved-load reporting |
| Notes in both repositories and Pages | Lab `notes/`, archived Markdown `docs/experiments/`, generated HTML/figures `experiments/`; clean-tree guard pins the source snapshot |
| Reproducibility and quality |36 tests passed; numerical source SHA-256 inventory matches executed inputs; independent review found no Critical/Important issue in the declared scope |

## Tool and result checks

Python 3.11 with pinned `requirements.txt`; MuJoCo 4.0.1, SciPy 1.17.1, pvlib 0.16.1, ngspice 47 and KiCad 10.0.8 actually executed. The lab records environment versions and exact numerical input hashes in `results/run-manifest.json`. All five numerical runners completed successfully. Battery conservation tests and all 12 replay ledgers pass (reviewed replay residual <2.1e-13 Wh). Actual KiCad CLI DRC returned 0 violations and 0 unconnected pads, with its ignored-check list retained. Scientific figures and preliminary PCB projection were visually inspected.

## Limits and next measurements

The mechanics, motor, perception timing, energy, scheduling and supervision models use stated assumptions. Motor/servo/ESC constants, actual Pi loads, battery usable energy, terrain and RF/GNSS behavior have not been measured. The coupled replay is not a complete synchronized digital twin. No image-recognition accuracy or cellular-radio simulation is claimed in this starting batch.

The PCB is a prototype connector interconnect, not fabrication-ready hardware. Active protection, physical drive cutoff, watchdog gate, Pi latch and off-domain isolation remain external design requirements; generic footprints and no schematic ERC do not establish electrical safety or manufacturability. GNSS alone does not establish narrow-trail accuracy. These limitations are carried into each report.

Next physical evidence: weigh the chosen crawler and payload, identify its actual ESC interface, measure current/torque/steering/rail transients, test Pi shutdown/power-cycle feedback and kill behavior, measure GNSS and Wi-Fi along a supervised route, then replace assumptions and rerun the same experiments.

## Later organization migration

Move or copy both repositories after the organization exists. Preserve Git history if practical, update repository URLs/canonical Pages paths in the homepage and report renderer, and enable Pages under the new owner. No organization or additional account was created during this work.
