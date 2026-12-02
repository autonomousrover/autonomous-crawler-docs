# Project research context

For system milestones, classification, reader navigation or optional epics/stories,
use Engineering Story and `research/hierarchy.json`. Keep Project, Systems,
Evidence and History as the main-navigation roles. A completed experiment is
supporting evidence; only reviewed acceptance gates determine milestone readiness.

For research planning, notebooks, lineage or Pages work, read `research/README.md`
and the relevant record in `research/registry.json`; use the installed
`research-workflow` skills and project roles in `.codex/agents/`. Import lab-owned
records with `scripts/sync_research.py` from a clean committed lab before publishing.
Register every public HTML route in `research/pages.json`; preserve stable IDs,
tool versions and existing URLs. Run `scripts/build_research.py --check` plus
the Git-object evidence audit before publication. One integration owner writes
the shared register. See `research/README.md` for the exact commands.

Before architectural, hardware, navigation, perception, or energy-management work, read `docs/engineering-handoff.md` and the relevant topic document it links to. Consult `docs/research/001-initial-codex-research.md` for the original discussion and `docs/research/002-context-preservation.md` for the additional user-provided handoff guidance.

Treat prior assistant recommendations, prices, ranges, and calculations as research hypotheses until independently verified. Keep user-stated requirements separate from proposals and record the evidence behind validated engineering decisions.

When adding research, preserve the supplied source alongside the structured handoff. Record its origin, date, and accessible source URL when available. Label summaries and missing material explicitly. A Codex thread UUID identifies the imported Codex source; it is not a substitute for an original ChatGPT transcript or URL.

Use Research Workflow visual-evidence and experiment_visual_recorder for every new
stage publication. Keep research/project.json visual_policy enabled; do not add
new IDs to its legacy exemption list. Completed simulations require a result
figure and a separate actual screenshot, hashed raw evidence and capture source,
time and tool provenance. Audit legacy gaps with visual-audit; preserve historical
software versions when capturing old results later.


For homepage demonstrations, the software usage table and presentation history,
use Engineering Story project-showcase with Pages curator. Preserve confirmed
showcase editions and their declared assets byte-for-byte. The site adapter owns
homepage/History integration; change the builder rather than generated sections.
Keep the software table above system cards and showcase history above the full
research DAG. Usage includes exact-version produced CAD and visualization stages.
