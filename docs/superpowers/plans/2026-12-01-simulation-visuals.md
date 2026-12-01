# Simulation visuals publication plan

The user requests screenshots and 3-D renditions on GitHub Pages, preferring interactive/playable artifacts when available. Existing publication authorization applies to both personal repositories.

## Selected design

Use actual recorded/reproduced simulation states for an orbitable 3-D crawler replay, not a decorative animation. Provide play/pause, scrubbing, speed selection, scenario selection and camera reset. Include a kinematic navigation replay derived from its real CSV traces. Export the native KiCad carrier to GLB and provide a rotatable bare-board viewer. Keep energy, CPU and electrical results as scientific plots. Every 3-D view has a static rendered poster and an honest description of its source and limits.

The viewer is a self-hosted Three.js bundle with local data and no external CDN dependency. Browser playback interpolates recorded states; it does not rerun physics or change model parameters. Preserve the current forest-green visual style, mobile layout, keyboard controls and reduced-motion preference. WebGL failure leaves the static screenshots and source links available.

## Work and checks

1. Export the 21 existing MuJoCo scenarios with all rendered geometry transforms and verify recorded chassis states against existing CSVs. Export the eight navigation traces with provenance and a documented kinematic rendering contract.
2. Export real KiCad GLB geometry, preserving tool output and board-source hash; verify native dimensions and parser compatibility.
3. Implement the viewer, a screenshot/plot gallery, static fallback and useful source links. Add entry points from the homepage and relevant reports. Keep report generation aware of the persistent gallery links.
4. Test data fidelity, time interpolation, seeking and boundary handling; build the bundled JavaScript and inspect rendering and interactions in Chrome at desktop and mobile sizes.
5. Save static 3-D renditions from the exported geometry as posters, with a source-data manifest and explicit renderer labels. Native MuJoCo GPU rendering is unavailable on this host (CGL connection error); use a headless scientific renderer without changing geometry. Publish lab exports first, then synchronized Pages assets. Verify the live build, asset responses and playable controls.
