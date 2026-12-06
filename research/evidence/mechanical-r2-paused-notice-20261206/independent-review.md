# Paused notice publication review

Reviewed `.tools/paused-notice-review.diff` SHA-256 `2bed0c9598490180522d764b861104fda1c9746c416b72629899a1348652a389` against `fcbbf05f1bf59898b4d723ec53ba5460af673c90` on `publish/paused-status-20261206`.

## Spec and method — changes requested

- `scripts/build_interconnect.py:69` strips the notice markers when hashing both interconnect routes. The notice is authorized and canonical on the overview only. An edit inside the same markers on `engineering/interconnect/assets/fixture/review.html` now hashes identically to the original viewer. Scope the normalization to the overview, preferably to the exact canonical annotation, and leave the fixture content hash unchanged. A small in-memory reproduction confirmed identical study hashes for distinct fixture HTML.
- `tools/pages_dispatch.py:199` places temporary `pages-staging` outside launcher scratch. A failed package retains this potentially large private work directory until runner teardown, and its size never counts toward the 2 GiB scratch budget. Put staging under the launcher-provided `TMPDIR` and keep the official artifact tar and evidence under runner temp.

## Quality

Both committed HTML targets have one title and LF line endings. A tiny read-only Python check applied and reapplied the notice and then removed it, recovering the exact original text in both cases. `cmp` matched the launcher and base policy byte-for-byte with the installed v0.8.0 copies. The supplied worker receipt passed 14 tests with `/opt/homebrew/bin/python3.11 -B -m unittest discover -s tests -p 'test_*.py' -v` under `paused-notice-prep-pure-v8-02`; scratch was removed. Independent hosted validation, packaging and live deployment remain pending.

Backend was local read-only inspection. No reservation or process was launched and no scratch was created. Next operation is dispatcher review of the two scoped corrections before the first hosted preparation push.

## Revised diff verdict

Spec and method PASS. Quality PASS. Exact revision SHA-256 `f1420f082f6f500504f68db9256dddd10448e5bf6b65f7d421871d7919d6362e`. Both source-time and derivative interconnect hashes now normalize progress only on the overview. An independent in-memory check confirmed that marker-wrapped changes alter the fixture and default-route hashes. Expanded Pages staging is now under launcher-owned TMPDIR, and the tar and receipts remain under runner temp. The fresh worker receipt passed 16 tests including the staging regression with a synthetic tar. `git diff --check` exited zero. No hosted run was started, no local reservation or scratch was created, and no cleanup remains. Next operation is the guarded hosted preparation push.

## Hosted generated output review

The independent reviewer passed all five outputs from guarded generation run47717157798 at source3ac1950a0a66c49a4a51dcbdaf4cf55c8b8b81df. The artifact ZIP SHA-256 is6315a07b27a22e95f250a8b1826159f1b1f43014d4763cdfe9740bbf2fd96691; the patch SHA-256 is66d698e2d2a233fcad1d5efa16b655ff293048d9199f8b654717598a53f8bbd4. Both pages equal the published baseline plus the authoritative notice and strip to exact baseline bytes. Full parsed manifest comparisons confirmed only the five Afton and one Pi builder input hashes, and the interconnect overview public bytes/hash and precise site-postprocessing provenance changed. Every producer, source, study, dependency and viewer asset entry remains equal. Afton72 has no delta.

The first hosted candidate generation is intentionally a failing check; final validation and deployment remain separate gates. Research stays paused.
