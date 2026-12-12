# Frozen portable-perception boundary, December 12, 2026

This is a documentation and information-management pilot. Native model identity is frozen to the original 56 semantic records, 83 dependencies, seven views and eight unverified requirements. No acceptance gate changes.

| Module or external actor | Responsibility | Interface | Unknowns retained |
| --- | --- | --- | --- |
| Compute carrier | Pi Zero 2 W and its removable mounting support; acquisition and observation packaging | Camera connection; external regulated power; Wi-Fi to hotspot; observation output | Carrier geometry, exact connector/cable variant, fasteners, thermal limits, observation schema and freshness thresholds |
| Camera head | Camera and removable mounting/pose support | Image connection to Pi; mechanical datum to future carrier/platform | Camera Module 3 Standard remains inherited candidate; cable length, mounting dimensions, field of view/pose and strain relief unqualified |
| Human carrier | Carries and safely supports the demonstrator | Physical support and service access | No mass, vibration or impact qualification |
| External power | Continuously powers the awake Pi | Regulated input and cable | Unlimited available energy is a scope assumption; voltage/current delivery and thermal adequacy still need hardware verification |
| External hotspot | Provides network transport | Wi-Fi and cellular backhaul | Connectivity, security and performance not tested |
| Optional cloud interpretation | Interprets an observation | Network request/response | No paid inference, accuracy claim or latency claim |
| Future rover | May carry the two modules | Mechanical datum and observation consumer | No platform dimensions, enclosure-fit verdict or vehicle-control authority established |

Power and network providers are external fixtures in this pilot. The two removable assemblies form a portable perception subsystem with compute and camera modules. They do not introduce a new top-level rover system. Gaphor owns architecture relationships; the existing hierarchy owns system acceptance; future CAD will own dimensions.

## Execution boundary

One native verification attempt and at most one correction across this milestone. No reset by changing tool, agent, subtask or blocker. A remaining failure is published as a limitation and ends verification. Publication workflow failure also stops for a checkpoint; no automatic tooling investigation. CAD, clearance, replay and hardware work require separate stories and approval.

## Later stories, not started

1. Freeze exact camera/cable/fasteners and a dimensioned interface contract.
2. Design only the compute carrier: one design pass and at most one correction; retain any failed checks.
3. Design only the camera head under the same bound.
4. Check the two modules against an explicitly measured platform, separately from enclosure redesign.
5. Demonstrate real capture, transport and observation freshness before physical qualification.

Each later story needs its own inputs, deliverable, acceptance evidence and stop condition. The original six stories remain parent/backlog records, not completion claims for this pilot.

## Correction ledger

Initial native attempt failed before loading the model: the verifier imported `storage` from `gaphor.storage`, as shown by newer documentation, but release 3.4.0 exports load/save on the package itself. The single correction changes that import to `from gaphor import storage`, confirmed against the pinned release source. No model or acceptance threshold was changed. Attempt 2 is final; any remaining failure is retained and ends verification.
