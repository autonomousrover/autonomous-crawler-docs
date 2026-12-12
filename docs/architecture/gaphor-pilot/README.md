# Portable perception information pilot

The existing Gaphor model records four rover systems, seven subsystems and a portable-perception expansion with two removable modules. This is architecture documentation, not CAD or hardware validation.

- [Frozen interfaces and bounded future stories](interfaces.md)
- [System map](system-map.md)
- [Editable frozen Gaphor input](rover-perception.gaphor)
- [Original story backlog](stories.md)
- [Original source](current-user-source.md)

Native verification results will be recorded separately. Existing lightweight previews are derived from XML; they are not native Gaphor exports or screenshots. Exact parts, fasteners, dimensions and physical performance remain unresolved. The camera is an inherited candidate. No acceptance gate is changed.

## Native outcome

**Inconclusive. Verification stopped after one correction.** Attempt 1 failed on a release-incompatible import; attempt 2 reached a verifier count assertion (139 metadata records versus 56 semantic records). No save/reopen/export, native rendering or mechanical-fit result is established. See [status](native/status.json), [first attempt](native/attempt-1/manifest.json) and [final attempt](native/attempt-2/manifest.json). No further verification is authorized in this milestone. The diagrams are XML-derived previews, not native exports or screenshots.
