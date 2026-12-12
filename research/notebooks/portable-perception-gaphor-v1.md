# Native Gaphor portable perception information proof

## Question
Does native Gaphor 3.4.0 preserve and render the shared identities and requirements of the portable perception model?

## Hypothesis
Native load/save/reopen preserves all 56 project identities and eight unverified requirements, with the Pi represented in at least three views. Native export produces seven readable diagrams and a working model report.

## Inputs and assumptions
Input: lab `configs/portable-perception/initial-model.gaphor`, copied from the approved documentary pilot. Native runtime is official Gaphor 3.4.0 macOS ARM, checksum-pinned installer and strict verified signature. Source commit and input/output hashes will be frozen before execution. This is an architecture information model, not measured hardware.

## Procedure
Use the packaged shared-host job dispatcher. Execute the verification script through native `gaphor exec`, then native SVG/PNG export. Retain the round-trip copy, exact versions, IDs, relationships, requirements, errors and manifest. Inspect the exported views and capture a separate actual result view. One attempt and at most one correction; no rename/removal experiment, CAD or clearance checks in this milestone. Source and capture provenance are recorded separately.

## Observations and raw results
Two resource-admitted native attempts were executed and retained. Initial source 7a99fd9782aefb24308febbc4dbaae488a0b032d; corrected source 83201a6. Attempt 1 failed before model load on a storage import. Attempt 2 loaded far enough to pass the input element identity/name/type guard, then failed the verifier count assertion: 139 metadata records versus expected 56 semantic records. Save/reopen, shared-Pi checks and SVG/PNG exports were not reached. See [status](../../docs/architecture/gaphor-pilot/native/status.json), [attempt 1](../../docs/architecture/gaphor-pilot/native/attempt-1/manifest.json), and [attempt 2](../../docs/architecture/gaphor-pilot/native/attempt-2/manifest.json). Dispatcher job IDs are per-gaphor-bounded-attempt-1 and per-gaphor-bounded-attempt-2. Both terminal checkpoints report failed commands, not resource exhaustion.

## Failures and exclusions
The first installer copy failed strict verification because Finder metadata was copied from the DMG. A new copy without resource-fork/extended metadata passes the original signature check. Both setup job receipts are retained outside experimental results. Local historical-artifact hydration was interrupted after a filesystem mapping stall; no source outputs were changed. Full historical validation is assigned to the existing hosted workflow. No hardware, perception accuracy, network performance or mechanical fit is established.

## Interpretation
Native verification is inconclusive because the verifier failed. This does not prove the architecture model is invalid or valid. The single permitted correction was consumed; no third attempt, alternate tool, clearance check or redesign was started. Existing previews are explicitly XML-derived architecture diagrams. Native screenshots/exports are absent, retained as a coverage limitation.

## Limitations
Gaphor model consistency does not prove engineering correctness. The pipeline must report unknown physical dimensions and task limits rather than treating a diagram as hardware evidence.

## Next steps
Publish the documentary pilot with the native result or failure. Exact parts, carrier/head CAD, replay and physical qualification remain separately approved future stories.
