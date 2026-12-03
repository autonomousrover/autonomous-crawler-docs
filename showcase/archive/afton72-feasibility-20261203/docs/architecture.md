# Candidate architecture and simulation workflow

## Controller-centered experimental program

The current [software platform reference](../software/index.html) recovers the
shortlist below and distinguishes tools already used from unselected candidates.
The [controller-centered program](../experiments/controller-program.html) starts
with a separately registered host command-state experiment, then plans external
Pi power/wake, direct GNSS wiring, camera capture, edge/cloud/hybrid processing,
fresh-observation integration and a combined interface workbench. Each receives
the same notebook structure and its own evidence boundary.

The ESP32 remains the proposed local actuator owner and can acquire GNSS fixes
directly. A Pi/camera/server supplies observations or bounded requests. An
always-on supervisor operates an external switch/latch to restore power to a
fully-off Pi; OS shutdown and electrical power removal are separate operations.
Capture cadence, cold-start time, radio/retry energy, inference accuracy and
observation age are inputs to compare, rather than assumptions that select a
local or cloud brain in advance. No firmware/hardware or cloud service is
provisioned by the current host replay or research plan.

## Current V1 direction

The user authorizes ESP32 primary control with Wi-Fi and GNSS; the Pi is a secondary computer on a supervised external power path. Read the [sourced power and interface design](research/004-power-controls-sources.md) and [executed experiment notebook](../experiments/index.html). Local control, command freshness and independent drive permission are transport-independent, leaving cellular as a later replacement for Wi-Fi. Current experiments use MuJoCo, SciPy, pvlib, ngspice and KiCad; they have explicit assumptions and are not a calibrated full digital twin. The three-tower GPS-free configuration is an earlier alternative, not the V1 requirement.

## Earlier candidate research

This consolidates proposals from the [original research](research/001-initial-codex-research.md). Tool suitability, interoperability, current releases, and licenses have not been independently verified for this project.

## Vehicle workflow

The proposed onboard workflow uses a stored route, localization inputs, camera perception, a path controller, and a supervisor that can slow or stop the vehicle when confidence or operating margins are insufficient. Connectivity supports monitoring and mission updates; the earlier proposal keeps mission data onboard.

The source discusses three navigation alternatives:

| Alternative | Proposed role | Evidence still needed |
| --- | --- | --- |
| GNSS or RTK with camera and motion sensing | Global progress plus local tracking | Reception, correction availability, heading, and repeated-route error |
| Three UWB anchors with camera and motion sensing | GPS-free local position plus trail tracking | Actual ranging coverage, geometry, elevation handling, and performance after losing a link |
| Camera with local markers such as AprilTags | Trail following and identifiable checkpoints | Visibility, lighting robustness, metric accuracy, and marker coverage |

QGIS was proposed for route preparation, corridors, exclusions, attributes, and log review. Onboard route execution is a separate design task. Keep map coordinates, local metric coordinates, anchor elevations, and vehicle reference frames explicit.

## Simulation candidates from the discussion

| Question | Candidate source projects |
| --- | --- |
| Integrated robot motion, sensors, and control | [ROS 2](https://docs.ros.org/), [Gazebo](https://gazebosim.org/) |
| Detailed vehicle and terrain mechanics | [Project Chrono](https://projectchrono.org/) |
| Mechanical packaging and scene preparation | [FreeCAD](https://www.freecad.org/), [Blender](https://www.blender.org/) |
| Geometry from photographs and synthetic imagery | [COLMAP](https://colmap.github.io/), [BlenderProc](https://github.com/DLR-RM/BlenderProc) |
| Annotation, dataset inspection, and segmentation | [CVAT](https://github.com/cvat-ai/cvat), [FiftyOne](https://github.com/voxel51/fiftyone), [MMSegmentation](https://github.com/open-mmlab/mmsegmentation) |
| Solar and battery modeling | [pvlib](https://github.com/pvlib/pvlib-python), [PyBaMM](https://github.com/pybamm-team/PyBaMM) |
| Propagation, packet behavior, and antenna design | [Sionna RT](https://github.com/NVlabs/sionna-rt), [ns-3](https://www.nsnam.org/), [openEMS](https://www.openems.de/) |

These links are carried over as research leads. Inclusion does not establish that each dependency, dataset, asset, or model weight meets the project's licensing and hardware constraints.

## Proposed integration rules

Use shared vehicle dimensions, mass properties, sensor positions, terrain coordinates, and units. Let one physics engine own vehicle motion per run. Feed perception simulated sensor observations and reserve ground truth for scoring. Record configuration, seeds, timestamps, and results. Replay real recordings through the same processing interfaces where practical.

Start with measured geometry, rigid terrain, a simple energy balance, and measured radio links. Add detailed soil, electrochemical battery, or electromagnetic models when they answer a decision that the simpler experiments cannot resolve.

## Perception evaluation

The earlier discussion proposes segmentation of trail, vegetation, rocks, roots, water, drop-offs, and uncertain areas. Collect real imagery at the intended camera height, label it, and separate evaluation by location or recording session. Measure hazards classified as traversable, false route rejection, boundary error, processing latency, and behavior under glare, blur, dirt, and occlusion.

Treat monocular depth and traversability estimates as hypotheses to test against measured terrain. Still-image recognition, video stability, and closed-loop navigation require separate evidence.
