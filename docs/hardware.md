# Hardware, calculations, and historical estimates

For the practical steering/throttle bench setup, read the [ESP32 controller guide](../controller/index.html) with its schematic, breadboard and remote-control model. The worked Redcat model and aftermarket ESC remain explicit candidates pending identification and bench measurements.

Current V1 hardware shortlist: [commercial crawlers, ESP32-S3 and DigiKey GNSS references](research/003-v1-hardware-sources.md). Power design and GPIO mapping: [power architecture](research/004-power-controls-sources.md). Executed transients and preliminary carrier: [experiment report](../experiments/electrical-pcb.html). The inventory below preserves the earlier discussion; it is not the current V1 bill of materials.

This is an unvalidated planning inventory derived from the [imported Codex discussion](research/001-initial-codex-research.md). No purchase-ready bill of materials exists. Prices below are earlier assistant estimates, not current vendor quotes.

## Candidate components

| Subsystem | Proposed components | Missing specifications |
| --- | --- | --- |
| Vehicle | RC crawler, steering servo, drive motor, motor controller | Dimensions, steering geometry, mass, torque/speed, gearing, braking |
| Compute and perception | Raspberry Pi, camera | Exact models, power, camera calibration, latency |
| Motion sensing | IMU and possibly wheel encoders | Mounting, calibration, slip handling |
| Energy | Solar panel, battery, charge controller, protected power conversion | Voltage/current compatibility, usable capacity, measured duty cycle |
| GPS-free positioning | Three UWB anchor radios and one crawler radio | Exact radio model, firmware, ranging mode, coverage, elevation survey |
| Anchor power | Three panels, batteries, controllers, weatherproof mounts | Shade, draw, reserve duration, enclosure needs |
| Communications | Antennas, access point, optional relay | Link budget, placement, throughput and outage requirements |

## Historical cost discussion

| Earlier estimate | Scope and limitations |
| --- | --- |
| $350–$550 total | Three DIY solar-powered towers plus a fourth UWB radio on the crawler; short mounts; tax/shipping excluded |
| $220 of that total | Four radios at approximately $55 each; exact compatible model requires verification |
| $45–$90 | Three small panels; shade and actual radio draw unknown |
| $45–$120 | Three batteries and charge controllers; electrical sizing unverified |
| $40–$120 | Enclosures, mounts, and wiring; tall freestanding masts excluded |
| $30–$70 | Basic GNSS addition considered earlier as an alternative |
| $250–$450 / $500–$900+ | Earlier RTK rover / base-and-rover hardware allowances |

The tower line-item endpoints sum to $350–$550. That arithmetic does not validate completeness or current pricing. The source separately discusses a roughly $43.80 board with a stated 20 m measuring distance and a different roughly $54.80 product with an advertised 500 m transmission range. Keep those products and the meanings of transmission range and usable ranging coverage distinct. Neither claim has been validated on this route.

## Calculations to carry forward

These reproduce the earlier discussion's illustrative calculations. Substitute measured project values before making design decisions.

- A simplified steady climb requires gravitational force `F = m g sin(theta)`, before rolling losses, obstacles, and acceleration. At 30 degrees this is `0.5 m g`.
- The idealized friction threshold on a uniform incline is `mu >= tan(theta)`; at 30 degrees it is about `0.577`. This does not establish real climbing or rollover capability.
- A 30-degree incline is approximately a 58% grade. Confirm which unit the actual route measurement uses.
- A 1.0 m trail and 0.3 m vehicle leave 0.35 m per side when centered. Map error, localization uncertainty, tracking error, and vehicle motion must be considered within the measured clearance.
- Proposed battery balance: `P_battery = P_solar_delivered - P_drive - P_compute - P_radio - P_other`. Integrate over time with efficiency, charging limits, voltage sag, and reserve accounted for.
- An illustrative anchor averaging 0.25 W consumes 6 Wh/day, or 18 Wh over three sunless days before losses and reserve. The actual draw was not measured.

Record measured mass and center of mass, suspension sweep, steering limits, panel area and mounting, current at startup/stall, voltage sag, converter losses, and usable battery energy. Resolve connector, voltage, and charging compatibility before turning the inventory into a bill of materials.
