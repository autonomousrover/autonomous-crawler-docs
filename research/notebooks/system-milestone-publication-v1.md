# System milestone hierarchy and reader navigation

## Question
Can a reader start with product/system outcomes and trace their acceptance to evidence, while keeping research chronology and detailed experiment URLs intact?

## Hypothesis
Every historical record can be classified under product/system/subsystem targets. Main navigation stays Project, Systems, Evidence and History; a new recent record adds evidence rather than a menu item. Physical system completion requires reviewed physical gates and product completion requires field evidence.

## Inputs and assumptions
Use the existing historical register and user request in docs/research/008-milestone-navigation-request.md. The hierarchy is a separate overlay, not a rewrite of experiment status. Current physical acceptance limits still need to be declared and measured; they are not inferred from completed simulation counts.

## Procedure
Register this publication stage before implementation. Run `python3.11 tools/engineering-story/scripts/milestones.py --root . validate`, then `python3.11 scripts/build_research.py`. Run existing unit, browser-model, link and Git-object evidence checks. Exact publishing/runtime versions and pinned vendored plugin sources are recorded in research/evidence/milestone-publishing-env.json and tools/*/PROVENANCE.json.

## Observations and raw results
Classified all 37 historical records under 12 targets: one finished-product target, four systems and seven subsystems. The only passed gate is the bounded EXP-001 host-model acceptance contract. All product/system targets remain unfinished. The generated site uses four stable main links on all 70 public HTML pages, with acceptance tables, contributing milestones, visual references and supporting research links. Original experiment and historical graph routes remain available. Six versioned browser screenshots document the new presentation, including an expanded evidence fan-in diagram. The original hierarchy, publishing code and tool provenance are pinned to publication commit e63a313edf76e76b98033e9d624c8bff4f863a0a so future changes do not invalidate this historical record.

[Systems and acceptance](https://pwdel.github.io/autonomous-crawler-docs/systems/)

[Milestone graph](https://pwdel.github.io/autonomous-crawler-docs/systems/graph.html)

[Classified evidence](https://pwdel.github.io/autonomous-crawler-docs/systems/evidence.html)

## Failures and exclusions
No original research record, failed case or legacy URL is removed. References and breadcrumbs cannot independently advance readiness or satisfy acceptance. The overlay preserves negative and superseded evidence. System acceptance is not calculated as a percentage of completed documents. No real backlog, external tickets or new vehicle experiment was created.

## Interpretation
Hierarchy answers what the project must achieve; chronology answers how the research unfolded. Completed model results can satisfy precisely scoped model gates without finishing the physical controller, energy system or rover.

## Limitations
The tooling validates structure and evidence tier, not scientific truth. A curator must inspect actual results against every gate before recording pass. Physical thresholds and actual vehicle/route qualifications remain open work. The new agent roles run when selected; installing a plugin does not schedule autonomous activity.

## Next steps
Review the system acceptance pages and proceed with the registered EXP-002 Pi lifecycle experiment. Use optional epic/story skills only when a backlog is requested. Classify future records before publishing so the navigation remains stable.
