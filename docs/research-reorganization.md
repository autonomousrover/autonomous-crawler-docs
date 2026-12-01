# Research website organization — 2026-12-01

The experiment repository was organized and pushed first. This migration imports
its committed stage register, preserves its stable IDs and immutable artifact
snapshots, and adds the documentation project's own historical research stages.

## Site structure

- `/` remains the project overview.
- `/experiments/` retains all seven reports and the notebook index.
- `/visuals/` retains the recorded 3-D gallery and its query-string scenario URLs.
- `/controller/` retains the ESP32 proposed bench guide and interactive model.
- `/history/` provides registered notebook pages, the directed graph, a stage
  index, and JSON/Mermaid exports. Planned physical work is distinct from results.

Every existing HTML page receives a generated stage-facts section with its stage
IDs, dates, exact recorded tool versions or disclosed historical gaps, applicable
parts/manuals, and links into the graph. Existing paths/content remain available.
`research/pages.json` owns the URL-to-stage map; `research/source-map.json` owns
source-document registration. All HTML routes and registered notebook pages are
checked for local-link and graph coverage.

## Build and evidence

1. Sync research from a clean, committed lab snapshot. The lab owns its imported
   notebook content; the documentation repo owns website/publication stages.
2. Verify historical artifacts with local Git objects from both repositories.
   Build `/history/` through the vendored, hash-pinned plugin runtime.
3. Generate stage-facts and navigation in place using deterministic markers.
   The existing report builder reapplies these sections when it regenerates a report.
4. Run the existing Node/controller tests, research integration/link tests and
   reproducibility audits. Commit/push only intended files; leave preexisting
   untracked duplicate files untouched. Verify the actual GitHub Pages deployment.

Pages continues publishing the root of `main` through its existing configuration.
Public CI checks the research build and evidence against a public lab checkout;
it needs no access to the private plugin marketplace.
