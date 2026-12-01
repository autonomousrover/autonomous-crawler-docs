# Research reorganization verification — 2026-12-01

## Local installation and lab-first sequence

Codex reports `research-workflow@vehicle-research-plugins` version **0.2.0**
installed and enabled from the local marketplace. Both repositories include five
project-scoped custom agents and plugin enablement. Vendored runtime provenance
pins marketplace commit `8a67b2da21a1c2939b9bca6ec059e54aa3c476b1`.

The lab was organized and pushed before the website migration. Its first register
commit is `39a6c8ea15ed375b063f3b95a7478987c1927c85`; a subsequent notebook command
format correction is `99981918adf1d8e03c8b143355aa5900b29bafce`. The website's
`research/lab-import.json` identifies the current publication snapshot.

## Coverage and evidence

- Lab: 16 registered stages, 24 directed relationships, 28 covered source files,
  and 237 historical artifacts verified against actual Git objects.
- Website: 24 stage notebooks, 45 directed relationships, all 12 original HTML
  routes retained, plus stage-fact registration on the new index/graph.
- Site validation covers 38 HTML pages, local links and heading fragments.
- The website audit verifies 264 historical Git artifacts and the local evidence
  files against their recorded hashes. The numerical manifest's original input
  hashes still match the lab; model code/inputs and original raw results were not
  changed by reorganization.
- Six planned measurement stages remain separate from executed simulations/CAD.
  Rollback, failed-stop, compute/power fault, export-warning and failed native
  rendering outcomes remain in the history.

## Checks performed

The lab's full existing suite passes: **49 tests**. Website checks pass:
**five research integration/regression tests** and **19 existing Node tests**.
The plugin update passes **24 integration tests** and marketplace validation.

Read-only review corrected overly strict future stage counts, the initial lab
foundation claim, reproduction-command formatting, future local-artifact sync,
imported metadata divergence detection and nested-404 navigation. Those fixes
have regression checks where behavior is involved.

Browser inspection verified the directed graph, graph-node navigation into a
notebook, and expansion of an existing mechanics page's version/manual/lineage
panel. The original report, figures and interactive-gallery link remain present.

The external availability audit in
`research/evidence/manual-link-audit-2026-12-01.json` records 16 HTTP HEAD checks:
12 returned 200 and four returned 403 access restrictions. Those restricted
responses are not represented as successfully retrieved documents or dead URLs.
The audit checks availability, not hardware compatibility or current pricing.

## Reproduce the organization checks

```sh
python3 scripts/sync_research.py --lab ../autonomous-crawler-lab --check
python3 scripts/check_research.py --source-repo https://github.com/pwdel/autonomous-crawler-lab=../autonomous-crawler-lab
python3 scripts/build_research.py --check
python3 -m unittest discover -s tests -v
npm test
```

GitHub Actions repeats the checks against the exact imported lab snapshot.
GitHub Pages retains its existing root-of-main publication configuration. Live
deployment is verified after the website commit is pushed.
