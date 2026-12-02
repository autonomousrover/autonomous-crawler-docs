# Research notebook and directed history

Start with the [system overview](https://pwdel.github.io/autonomous-crawler-docs/systems/)
and [milestone graph](https://pwdel.github.io/autonomous-crawler-docs/systems/graph.html).
`hierarchy.json` classifies every record as evidence, integration, reference or
breadcrumb beneath product/system/subsystem targets. Acceptance gates derive
readiness independently of historical execution status. Engineering Story 0.1.0
provides this overlay; Research Workflow 0.4.0 retains notebook/provenance history.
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
Commit and push the generated website; GitHub Pages still publishes the root of
`main`. Preview with `python3 -m http.server 8000` and inspect `/history/graph.html`.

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
