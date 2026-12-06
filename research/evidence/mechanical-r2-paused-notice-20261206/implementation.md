# Pause notice publication implementation handoff

Source checkout `fcbbf05f1bf59898b4d723ec53ba5460af673c90` on
`publish/paused-status-20261206`. The guarded hosted workflow intentionally remains
the place to hydrate the full sources, generate/verify committed HTML, and publish.
The worker held only small local source edits and test executions. The integration
owner adds source-map ownership and handles commits, pushes, reviews and deployment.

The existing committed Lab selection resolves to
`df07e5b304a9616502be2444951a8372ab4fdc0e`. Dispatch check and run share the same
reviewed production policy and the default host state. Production budget per phase
is 6 GiB free disk, 2 GiB available memory, 4 GiB process-group RSS, 2 GiB owned
scratch, 15 minutes, 4 MiB log, and one concurrent job. The package keeps
`scripts/package_pages.py`'s existing 900,000,000-byte cap. The guarded tar uses
the public Linux entry layout of upload-pages-artifact v5.0.0, then the official
upload-artifact action transports `artifact.tar` for the unchanged Pages deployment.

When the first branch push fails because generated outputs need committing, inspect
the `pages-research-evidence` artifact from that exact push. Its
`generated-pages.json` binds SHA-256 of the small patch and the output paths to
that source commit. Apply a reviewed patch only from the exact source and verify
that it touches a subset of these six paths:

- `engineering/solar-cad.html`
- `engineering/interconnect/index.html`
- `engineering/interconnect/publication-manifest.json`
- `engineering/afton/publication-manifest.json`
- `engineering/afton72/publication-manifest.json`
- `engineering/pi-wake-battery/publication-manifest.json`

The expected HTML deltas are one injected block per current route. Preserve all
existing scientific evidence identifiers, hashes, published designs, archives,
assets, and source selections. The manifests may update only derivative
postprocessing inputs and the interconnect overview's public hash/size. An
unchanged source-time study hash and manifest inventory remain required. Main and
pull requests always require a committed canonical output.

Local verification used the installed v0.8 launcher, default state and local
policy. Job `paused-notice-prep-pure-v8-01` passed all 13 original tests. The final
job `paused-notice-prep-pure-v8-02` passed all 14 tests. Both exited zero and their
scratch directories were removed. The command after the launcher's `--` was
`/opt/homebrew/bin/python3.11 -B -m unittest discover -s tests -p 'test_*.py' -v`.
`git diff --check` on the modified tracked code and workflow reported no errors.
The full hosted build, transport, deployment and live URLs are pending.

## Implementation and final pure-job receipt SHA-256

```
4a653958b593764ec917cf1d0098ccb886b02eabecb3f08c4ed85247526bbde0  .gitignore
83e8e4293e55d524461c059954e718e887e06269865e51c378aafa3e3df43738  .github/workflows/research.yml
4c98bd19e3510b26f128cda6d2cf18d170f5cb11bef6b8a7839d6816e941c335  tools/pages_dispatch.py
93743224334e0ca43fbae32dfa8449ba217c030c6490b4b51c47da2a5ae4ec18  tools/pages-dispatch-v0.8.0/PROVENANCE.json
0e6312ae6049c494d58259f9f1ae59d29ccbc5a18b636dd122aa3581ee4c3398  tools/pages-dispatch-v0.8.0/references/dispatch-policy.json
517c65631de83c6cda2888d627b73a36398658af0cdf1cd1ef61271d9ef1f604  tools/pages-dispatch-v0.8.0/scripts/job_dispatch.py
12ccda62bc573d85c306944df271e160747b75fa0bb5764f70314649c4400ea8  configs/pages-dispatch-policy.json
da0c40c6a2b9dec0f6503388591437f29e74eef5f4b286cc497cc973f9de7eba  scripts/build_research.py
de5cebba9ade3ccb27b80e589e44a02d88f5befbf9494af5daf04375c2ea62c0  scripts/build_interconnect.py
5c6ffbc6c8552b0436954a36aac60313de1e42a61bc615d04dc70dd5bb984a90  scripts/progress_notice.py
317bd31bda209775e17ddd9ffb481acc15574e20730f71f4b33111c311ec4a8c  research/mechanical-r2-progress.json
50944e12000709d1d8564d966d95bf24253603d83cbdb81db387064c3c91231d  docs/mechanical-r2-progress.md
06ea400cee1d65f666c1047b17e720b045f60c73dfb1f6dd447fcbdd4b4b8a50  tests/test_pages_dispatch.py
e240f8d720ba4b0fc554745253fc09a974f23c2e03429c4a3703799d1d8b41f8  tests/test_progress_notice.py
d9ed07af377763361896bfa2aff8e247faa350274cde39067a65b7586c146161  /Users/patrick/.local/state/autonomousrover-dispatch/jobs/paused-notice-prep-pure-v8-02/checkpoint.json
70cea6536c7225dfa26d3a3429823819383bd7f920b27970e2f3da8a251a2110  /Users/patrick/.local/state/autonomousrover-dispatch/jobs/paused-notice-prep-pure-v8-02/output.log
```
