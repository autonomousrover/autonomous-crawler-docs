# Epic PER-01: Removable portable perception assembly

- **Milestone:** `system-navigation-compute`; primary subsystem
  `capability-position-perception`. Related interfaces belong to
  `capability-compute-lifecycle`, `capability-mobility` and `capability-wireless`.
- **Status:** proposed engineering epic. Its information-management exploration
  is authored; physical engineering and perception experiments are not executed.
- **Operator value:** carry and evaluate the camera/compute assembly independently,
  then review documented interfaces for eventual rover attachment.
- **Fixed inputs:** Raspberry Pi Zero 2 W; continuously powered and awake; human
  carrier; external cellular hotspot; optional Claude interpretation service.
- **Scope:** two removable physical modules, camera interconnect, power lead,
  mounting/retention hardware, software observation boundary and traceability.
- **Exclusions:** solar/battery sizing, sleep/wake qualification, full enclosure
  redesign, autonomous driving, GNSS qualification, cloud provisioning, paid API
  execution, fabrication, purchasing and website/catalog publication.
- **Existing evidence:** EXP-004, EXP-005 and EXP-006 remain planned in the source
  registry; EXP-009 is generic circuit/host-model evidence with retained failures;
  EXP-028 and R2 are legacy mechanical references, not accepted pilot geometry.
- **Acceptance evidence:** independently reviewed part/interface records;
  dimensioned editable CAD and native exports; physical fit/service observations;
  held-out perception and end-to-end link results against preregistered limits.
  No numerical accuracy, latency, structural or dimensional threshold is invented
  in this backlog. Selecting unknown limits is bounded research in story 01.
- **Definition of done:** every scoped physical part has an identity, disposition,
  source, CAD representation or explicit exclusion; interfaces and results are
  reviewable; unresolved qualification remains visible. Documentation completion,
  experiment execution and milestone acceptance are separate decisions.
- **Integration owner:** main assistant for this local draft. Future experimental
  owners take one story and its files; shared research writes are serialized.

## PER-STORY-01

### Freeze configuration, interfaces and measurement decisions

- **Epic:** PER-01. **Status:** proposed.
- **Gates informed:** `capability-position-perception/sensor-contract`,
  `system-navigation-compute/freshness-contract` and
  `capability-compute-lifecycle/lifecycle-policy`.
- **Operator need:** as the experiment operator, I need one reproducible
  configuration so a model, part or prompt change does not silently expand a run.
- **Prerequisites:** current user source; existing EXP-004/005/006 protocols;
  parts register and inherited EXP-009 candidates.
- **Method/bound:** one Pi revision, one camera candidate and one interpretation
  task; at most two camera options if the inherited candidate is unsuitable.
  Inspect manufacturer drawings plus actual-board photographs/measurements.
  Define the judged corridor, hazard labels and collection geometry. Use a
  development-only scene set to characterize usable distance and latency; declare
  qualification thresholds before scoring a held-out set. If information is
  missing, finish with a named measurement dependency instead of fabricating it.
- **Given/When/Then:** given the selected Pi and candidate camera, when the input
  review finishes, then every scoped part has an exact variant or explicit
  unresolved disposition; dimensions use mm, timing s, mass g and temperature °C.
  Camera pose, connector compatibility, mount datum, permitted observation age,
  scoring rules and failure states are either preregistered or named blockers.
- **Evidence required:** documentation and, where needed, separately planned
  bench measurements. Development observations do not constitute qualification.
- **Failures/exclusions:** unsupported dimensions, incompatible camera cable,
  missing part revisions or unselected task thresholds block downstream work that
  relies on them. No automatic substitute Pi or camera.
- **Done:** frozen BOM/interface sheet, source hashes/revisions, decision log and
  exact next measurement. No project hardware gate is accepted by this story.
- **Next decision:** are the inputs adequate for one carrier and one camera head?

## PER-STORY-02

### Design the removable compute carrier

- **Epic:** PER-01. **Status:** proposed.
- **Gate informed:** `capability-mobility/geometry-loads`.
- **Operator need:** as the assembler, I need a serviceable compute module so the
  Pi can be installed or removed independently of unrelated rover assemblies.
- **Prerequisites:** story 01's Pi, mounting datum, cable and power interfaces;
  selected manufacturing approach and tolerances; declared mechanical criteria.
- **Scope:** Pi representation, carrier plate, standoffs/fasteners/inserts,
  power-lead retention, compute-end ribbon restraint and cooling provision.
- **Given/When/Then:** given frozen supplier/measurement dimensions and declared
  allowances, when one nominal carrier is modeled and checked, then every scoped
  part appears in the assembly manifest, intentional contacts are identified,
  unintended intersections are reported, and connector/tool/removal sweeps are
  checked against the declared mm allowances. Unknown strength or thermal
  behavior remains unverified.
- **Evidence required:** native CAD/model analysis, then a separate physical
  fit/service test for actual mechanical acceptance.
- **Failures/exclusions:** retain failed clearances and unsupported CAD queries;
  no whole-rover redesign or added cooling device without an explicit decision.
- **Done:** editable CAD, STEP, mm drawing, parts/quantity manifest, provenance,
  service-access views and pass/fail/unknown table. Actual physical results remain
  pending until a preregistered bench test is executed.
- **Next decision:** retain the carrier, revise one interface, or request a missing
  measurement. Compare at most two local mounting variants.

## PER-STORY-03

### Design the removable camera head and interconnect

- **Epic:** PER-01. **Status:** proposed.
- **Gates informed:** `capability-mobility/geometry-loads` and
  `capability-position-perception/sensor-contract`.
- **Operator need:** as the perception tester, I need repeatable camera geometry
  so carried and eventual vehicle recordings have a comparable viewpoint.
- **Prerequisites:** story 01's exact camera/cable and pose requirements;
  story 02's compute-end attachment/connector interface.
- **Scope:** camera representation, bracket/mast, fasteners/inserts, camera-end
  restraint and ribbon route; protection only where the frozen task requires it.
- **Given/When/Then:** given the selected optics, mm pose and vendor cable limits,
  when one head is modeled in its declared positions, then the required viewing
  envelope and adjustment/removal access are represented; cable length, bends and
  restraint are checked without claiming unknown fatigue or branch-impact strength.
- **Evidence required:** native CAD plus subsequent physical pose, capture and
  service observations. Legacy camera-frame CAD is background only.
- **Failures/exclusions:** retain occluded views, route collisions, inaccessible
  fasteners and unmeasured tolerances. No invented lower viewpoint from resized
  human-height images; no full solar roof or rear-camera assembly.
- **Done:** editable head CAD, STEP, mm pose/drawing, interconnect manifest,
  exact parts and failed/unknown checks with source provenance.
- **Next decision:** is the head ready for physical pose/capture testing?

## PER-STORY-04

### Evaluate the carried perception path

- **Epic:** PER-01. **Status:** proposed.
- **Gates informed:** `capability-position-perception/sensor-integration`,
  `system-navigation-compute/freshness-contract` and
  `system-communications/coverage-and-outage` (limited portable scope).
- **Operator need:** as the project owner, I need measured usefulness and response
  age before designing the rover around an assumed working interpreter.
- **Prerequisites:** story 01's frozen task, thresholds, label protocol, privacy
  choices, request budget, camera configuration and independently labeled scenes;
  physical camera fixture; API execution separately authorized before spending.
- **Method/bound:** first screen 30 development scenes, then at most 60 distinct
  held-out scenes from different route segments or sessions. These are workload
  caps, not a statistically sufficient reliability guarantee. Freeze one model,
  prompt and image setting before the held-out run. Separately inject missing,
  late, duplicate and mismatched results and hotspot outage/recovery.
- **Given/When/Then:** given the frozen setup and independent labels, when images
  pass through the actual Pi and optional hotspot/cloud path, then every attempted
  observation has a local capture ID/time, exact image, raw result, acceptance or
  rejection reason and elapsed seconds. Report hazard misses, false blocks,
  uncertainty, deadline misses and coverage by condition against preregistered
  limits. Keep all failures and exclusions.
- **Evidence required:** bench capture/transport checks and a carried outdoor
  observation session. Offline replay alone does not establish live performance.
- **Failures/exclusions:** image blur/occlusion, malformed answers, outages and
  stale responses remain explicit; no actuator control, route success or battery
  autonomy is claimed. Continuous external power removes energy optimization
  from this first experiment, but not real compute/network limits.
- **Done:** planned notebook before execution, immutable inputs/raw outputs,
  accuracy/timing report, representative result figure, actual capture and
  source/tool provenance following Research Workflow. No paid calls in this draft.
- **Next decision:** proceed with cloud interpretation, preregister a local-model
  challenger, revise capture/task, or reject this candidate.

## PER-STORY-05

### Review the assembly against the rover integration envelope

- **Epic:** PER-01. **Status:** proposed.
- **Gates informed:** `system-vehicle/platform-envelope` and
  `capability-mobility/geometry-loads`.
- **Operator need:** as the integration owner, I need credible interfaces so the
  isolated module can join the vehicle without restarting the entire design.
- **Prerequisites:** reviewed module outputs, their mass/CG and service envelopes;
  actual platform dimensions or explicitly bounded unresolved measurements.
- **Given/When/Then:** given module CAD and coarse vehicle/other-module envelopes,
  when the nominated installation is checked, then attachment, connector/removal
  access, cable movement, lens view and vehicle motion conflicts are reported in
  mm and g, with pass/fail/unknown verdicts against declared limits.
- **Evidence required:** coarse native integration model followed by physical
  fit/motion measurements for gate acceptance.
- **Failures/exclusions:** no vehicle fit pass based solely on assumed dimensions;
  no automatic larger enclosure, new battery or wholesale wiring redesign.
- **Done:** integration drawing, interface revision, conflict/unknown list,
  source hashes and next measurement. Existing acceptance verdicts stay unchanged
  until separate evidence review.
- **Next decision:** integrate this interface revision or return one bounded issue
  to the module owner.

## PER-STORY-06

### Verify the Gaphor information-management pilot

- **Epic:** PER-01. **Status:** partially executed documentary exploration.
- **Targets supported:** `product-rover` and `system-navigation-compute` as
  architecture/reference context. No hardware gate is accepted.
- **Operator need:** as a person or agent reviewing one module, I need reusable
  identities and retrievable relationships rather than reconstructed context.
- **Prerequisites:** native model, hashed source snapshot, pinned Gaphor 3.4.0
  runtime and admitted executing host. This draft has no installed Gaphor runtime.
- **Given/When/Then:** given the same Pi element in three views, when its native
  name changes on a copy, then all three views retain one UUID/project ID and show
  that name after save/reopen. Given a camera dependency query, when it runs, then
  the camera head and capture requirement appear in its potential review scope.
  Given the requirement query, then all eight pilot requirements remain unverified.
- **Native procedure:** capacity-check and run runtime setup through the packaged
  dispatcher; open the native file; inspect seven views; exercise rename,
  representation removal, save/reopen and export on a copy. Re-run `pilot.py check`
  and both component queries. Inspect actual exports and capture the application
  or report with recorded source/tool/time before any publication.
- **Bound:** at most two diagnosed runtime attempts or 30 minutes. If blocked,
  retain exact errors/versions and a resume command. No environment dependency
  installation or native-export retry bypasses denied resource admission.
- **Evidence required:** documentary model inspection, native application
  round-trip/export and query output; these do not establish physical perception.
- **Executed:** stdlib XML/reference/source-preservation/shared-identity checks,
  XML rename serialization and dependency queries. See `verification.json` and
  `queries/`. These are not native Gaphor runtime tests.
- **Remaining:** Gaphor open/save/export and visual inspection. Dependency setup
  was not launched after the shared-host admission denial. No actual application
  screenshot or HTML report is claimed.
- **Done:** native-file hash, exact application/runtime versions, actual checked
  views/export, query outputs, preservation of project records after view edits
  and an explicit adopt/revise/reject assessment. Current assessment is conditional
  pending native verification.
- **Next decision:** does Gaphor improve bounded subsystem retrieval enough to
  retain it as the architecture relationship authority?

## Handoff rule

One active story, one frozen input revision and one reviewable outcome per task.
New findings enter a decision list. Each handoff identifies owned files, input
hashes, exact command/run handle, result paths, failures and the next command.
Heavy CAD, installation, export or capture uses the packaged job dispatcher on
the actual executing host. No automation or external publication is configured
by this backlog.
