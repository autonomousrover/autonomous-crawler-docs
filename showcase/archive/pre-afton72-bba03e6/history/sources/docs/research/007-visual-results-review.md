# Visual experiment review

Source: current Codex conversation, 2026-12-01; no external conversation URL supplied.

## User request

> OK, so did you use our skill to do this or did you just do that based upon patterns? Can you link me to the relevant get out pages to see the results of the experiment just ran I want to ensure there are visual references for everything so that it’s more human readable. I need screenshots and visual references of all of the resultant work.

## Design and implementation plan

Use the research-workflow experiment-notebook and pages-curator contract. Preserve EXP-001's source and results. Register a separate analysis/publication node before rendering; this is not a new simulation.

1. Copy events, summary and run manifest from lab commit ea2df8973e9ece6291877d6fb122f14630e0b34c with exact hashes.
2. Add a regression test requiring coverage of all eight cases and every one of the 466 source rows. Check that inhibited output stays missing rather than becoming a zero pulse, and preserve same-time events.
3. Generate eight SVG/PNG trace figures with Matplotlib: synthetic time in milliseconds, requested ESC pulse in microseconds, permit and discrete state. Capture the actual rendering versions separately from the original Node run.
4. Publish a registered results page with plain-language interpretations, a raw event table per case, source links, workflow links and an index of all resulting work. Link the figures from the controller page and the original notebook's published page through the separate visual-stage record.
5. Capture actual browser screenshots of the results, controller overview, breadboard, program graph, software catalog, notebook and complete graph. Label them publication screenshots rather than experimental measurements. Keep full-resolution downloads and record capture URLs and producing revisions.
6. Run page generation, evidence audits, unit tests and browser inspection. Push the authorized website changes and verify the live artifacts.

Acceptance: eight figures, 466 source rows, explicit scope and units, no hardware claims, stable existing URLs, registered navigation and real screenshot downloads. Do not render live controller demo values as if they were recorded experimental output.
