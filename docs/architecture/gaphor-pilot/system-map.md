# Whole-rover systems map

Source: frozen local `research/hierarchy.json`; paths, commit and hashes are in
`bootstrap.json`. This map preserves existing target IDs and acceptance limits.
It represents intended architecture rather than a finished vehicle.

![Existing rover hierarchy](previews/01-system-hierarchy.svg)

| System | Existing subsystems | System outcome and open evidence |
| --- | --- | --- |
| **Navigation and compute** `system-navigation-compute` | Local controller/command path; location/perception; on-demand compute lifecycle | Turn fresh observations into bounded local motion decisions. Real sensor integration, physical outputs, compute switching and route performance remain unaccepted. |
| **Energy** `system-energy` | Solar generation/storage; power distribution/interfaces | Supply and recover power within the agreed mission reserve. Selected-hardware energy, rails, charging and recovery measurements remain open. |
| **Vehicle and motion** `system-vehicle` | Mechanical platform/actuation | Retain the payload and steer/stop within measured terrain limits. Actual geometry, loading, fit, current/temperature, traction and stopping need physical evidence. |
| **Communications** `system-communications` | Command/observation links | Exchange useful fresh information and handle outages locally. Actual coverage, latency, loss and recovery remain open. |

The product root is `product-rover`. Its mission envelope and integrated field
acceptance remain pending. The controller's `host-state-contract` gate passes only
for its archived host replay. That does not pass the controller's physical-output
gate or accept any containing system.

## Cross-system interfaces

![Conceptual system dependencies](previews/02-system-interfaces.svg)

| Interface | Information or physical dependency | Ownership boundary |
| --- | --- | --- |
| Navigation ↔ vehicle | Local bounded commands; actual motion, steering and platform measurements | Local controller retains actuator authority. Exact implementation requires its own interface work. |
| Energy → navigation and communications | Regulated power and energy/availability information | Power subsystem owns rails; compute lifecycle owns readiness and usage policy. |
| Energy → vehicle | Drive power and measured load/current behavior | Actual platform and electrical limits remain to be measured. |
| Communications ↔ navigation | Timestamped observations, operator messages and optional cloud transport | Remote results do not acquire direct actuator authority. |
| Vehicle ↔ terrain | Ground interaction, clearances, traction and disturbances | Route/terrain are external operating conditions, not internal subsystems. |
| Operator ↔ communications | Oversight and manual intervention | Human is an external actor. |

The perception assembly participates in navigation/compute, uses communications,
and ultimately depends on vehicle mounting and energy interfaces. It is not a
fifth independent top-level system. Its isolated demonstrator temporarily
substitutes a human carrier and continuous external power. This does not remove
the rover's energy or motion systems from the product.

Mapping/GIS, CAD, simulation, documentation, stories and research MCP support
engineering development; they are not additional onboard functional systems.
QGIS can hold geographic route/coverage data while Gaphor records architectural
relationships to those inputs.

## Pilot expansion boundary

Only `PER-ASM-01` is expanded into physical/function/interface records. The
human, external power, cellular hotspot, optional cloud interpreter and terrain
stay outside its physical boundary. GNSS integration, switched power, autonomous
route execution, detailed enclosure design and qualification stay outside this
information-management pilot.
