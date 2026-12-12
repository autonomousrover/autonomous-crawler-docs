# Native Gaphor portable perception information proof

## Question
Does native Gaphor 3.4.0 preserve and render the shared identities and requirements of the portable perception model?

## Hypothesis
Native load/save/reopen preserves all 56 project identities and eight unverified requirements, with the Pi represented in at least three views. A controlled rename retains its identity across those representations. Native export produces seven readable diagrams and a working model report. Representation-removal behavior is measured on a copy and a project-ID completeness check must detect any unintended loss.

## Inputs and assumptions
Input: lab `configs/portable-perception/initial-model.gaphor`, copied from the approved documentary pilot. Native runtime is official Gaphor 3.4.0 macOS ARM, checksum-pinned installer and strict verified signature. Source commit and input/output hashes will be frozen before execution. This is an architecture information model, not measured hardware.

## Procedure
Use the packaged shared-host job dispatcher. Execute the verification script through native `gaphor exec`, then native SVG/PNG and HTML export. Retain round-trip and rename/removal copies, exact versions, IDs, queries, errors and manifest. Inspect all views; operate report search/selection and capture a separate actual result view. Source and capture provenance are recorded separately.

## Observations and raw results
Planned; no native model result is claimed at this preregistration.

## Failures and exclusions
The first installer copy failed strict verification because Finder metadata was copied from the DMG. A new copy without resource-fork/extended metadata passes the original signature check. Both setup job receipts are retained outside experimental results. Local historical-artifact hydration was interrupted after a filesystem mapping stall; no source outputs were changed. Full historical validation is assigned to the existing hosted workflow. No hardware, perception accuracy, network performance or mechanical fit is established.

## Interpretation
Pending native execution and visual review.

## Limitations
Gaphor model consistency does not prove engineering correctness. The pipeline must report unknown physical dimensions and task limits rather than treating a diagram as hardware evidence.

## Next steps
Perform the native proof, then freeze parts/interfaces before carrier/head CAD. Physical qualification remains pending.
