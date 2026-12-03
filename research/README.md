# Research notebook and directed history

Start with the [system overview](https://pwdel.github.io/autonomous-crawler-docs/systems/)
and [milestone graph](https://pwdel.github.io/autonomous-crawler-docs/systems/graph.html).
`hierarchy.json` classifies every record as evidence, integration, reference or
breadcrumb beneath product/system/subsystem targets. Acceptance gates derive
readiness independently of historical execution status. Engineering Story 0.2.0
provides this overlay; Research Workflow 0.5.0 retains notebook/provenance history.
The main menu remains Project, Systems, Evidence and History as new evidence grows.

The public [stage index](https://pwdel.github.io/autonomous-crawler-docs/history/)
and [directed graph](https://pwdel.github.io/autonomous-crawler-docs/history/graph.html)
cover the original source discussion, V1 requirements, hardware/power research,
executed lab suites, CAD/replay/render exports, website publications, controller
proposal and next physical measurements. Every existing HTML route maps to its
stage IDs in `pages.json` and shows stage facts and navigation.

`registry.json` owns stage metadata and lineage; `notebooks/` owns readable
experimental-notebook summaries. Lab-owned IDs/content are synced from the clean
committed lab recorded in `lab-import.json`. Website-owned historical/publication
stages remain here. `source-map.json` registers source documents. Original notes,
simulation pages, gallery query URLs and controller paths are preserved.

## Update after an experiment

First commit and push the lab's code, inputs, tests, results and registered notebook.
With the repositories checked out side by side, from this documentation checkout:

```sh
python3 scripts/sync_research.py --lab ../autonomous-crawler-lab
../autonomous-crawler-lab/.venv/bin/python scripts/build_reports.py --lab ../autonomous-crawler-lab
python3 scripts/build_research.py
python3 scripts/check_research.py --source-repo https://github.com/pwdel/autonomous-crawler-lab=../autonomous-crawler-lab
python3 -m unittest discover -s tests -v
npm test
```

The existing report builder also reapplies research navigation. When visual
exports change, run the existing `sync_visuals.py`/visual build workflow first.
Commit and push the generated website to `main`; the validated Pages workflow
publishes its bounded deployment bundle. Preview source pages with
`python3 -m http.server 8000` and inspect `/history/graph.html`; use the packaged
preview below when checking deployment URL aliases.

`build_research.py --check` verifies deterministic output, all public HTML route
registrations and local links/fragments. `check_research.py` verifies historical
artifact hashes against Git objects from both repositories, source-document
coverage and the vendored runtime. Live external manuals and scientific claims
remain an evidence-review responsibility.

## Stage recording

Use the installed Research Workflow skills and project agents in `.codex/agents/`.
Use one writer for registry changes. Create a new stage for each new experiment;
capture exact producing software versions, parts/manual revisions, source commits,
raw trials, failures, units and limitations. Add its actual source documents and
public routes to the corresponding maps; rebuild navigation from the registry.

Historical unknown authoring/runtime versions are disclosed, not inferred from
today's machine. The browser gallery's dependency versions come from its
committed lockfile. Physical measurements remain planned; numerical simulation,
CAD, replay and publication are separate evidence kinds and stages.

Visual publication uses the visual-evidence skill and experiment_visual_recorder.
The versioned visual_policy freezes the pre-migration IDs; selected old experiments
are migrated and every new experiment is automatically gated. Run
`python3 tools/research-workflow/scripts/research.py --root . visual-audit` before
publishing. Actual captures and later renders retain separate provenance from
historical execution versions.


## Homepage demonstrations and preserved editions

Use project-showcase with Pages curator. `research/showcase-selection.json` owns
the current four highlights; `research/software.json` owns the software catalog.
The site's adapter includes exact-version produced CAD/layout/visualization
stages alongside experimental execution when deriving usage. N/A means no
recorded use; it does not mean a version is installed or recommended.

`research/showcase.json` references immutable edition records and hashes. Archive
source-backed outgoing pages before replacement with `scripts/archive_showcase.py`.
Its HTML navigation is rebased; original homepage source bytes and the exact source
commit are retained separately. Frozen archive HTML remains registered but is
exempt from regenerated menus/stage panels so its appearance and hashes survive.
The surrounding History page links source context, notebooks and edition lineage.
After confirmed deployment, append the new edition using the vendored showcase
CLI and rebuild History. Never reuse an edition ID or mutate its asset paths.

## Bounded Pages deployment

The workflow validates source notebooks and frozen archive hashes, then packages
one committed tree with `scripts/package_pages.py`. Large repeated data and image
assets share a content-addressed pool in the deployment bundle. Original source
and archive bytes remain unchanged in Git; deployed HTML/CSS declare transport
URL variants in `assets/pages-transport-manifest.json`. The bootstrap routes known
same-origin asset requests to byte-identical pool files before viewer code runs.
All experiment HTML URLs remain stable. The package refuses a bundle over900MB;
no original Mapillary photo archive or local COLMAP database is included.

Local publication checks can select the clean pinned lab explicitly with
`CRAWLER_LAB_REPO=/path/to/autonomous-crawler-lab python3 -m unittest discover -s tests -v`.

For viewers that load nested result paths through helper functions, use
`scripts/archive_showcase_v2.py`. It preserves the earlier recorded archiver
and includes only matching assets already in the frozen runtime closure;
missing static imports still fail.

Each packaged HTML page uses a bootstrap filename pinned to the deployment
commit, so a browser cannot reuse an older deployment’s asset map for a new
edition. The original bootstrap path remains available for earlier cached HTML.
