# Research notebook, graph and navigation organization

## Question
How can both repositories preserve research lineage, exact stage facts and navigable publication?

## Hypothesis
One lab-owned research register plus website-owned publication records can preserve stable IDs, raw evidence and existing URLs.

## Inputs and assumptions
The clean committed lab register and existing website Git history are the inputs. No new simulation or physical result is inferred.

## Procedure
Install the local Research Workflow plugin and five project agents. Import committed lab notebooks, register earlier documentation, verify hashes against Git objects, build history and attach stage facts to existing routes.

## Observations and raw results
The generated history exposes notebook, tool/version, part/manual, source/artifact and predecessor/successor links. Validation outputs are recorded in the migration verification note and CI.

## Failures and exclusions
Historical unknown versions remain explicit. Existing untracked duplicate files are outside this migration and were left untouched. Old source gaps and failed experimental outcomes remain in the register.

## Interpretation
This is organization and provenance work, not new evidence of vehicle performance.

## Limitations
Scientific adequacy still needs evidence review; missing historical metadata cannot be reconstructed from today's installed tools.

## Next steps
Add new experimental stages in the lab, commit its evidence, sync and rebuild the website, and verify publication.
