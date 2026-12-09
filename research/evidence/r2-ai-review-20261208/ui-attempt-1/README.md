# Preserved first publication UI-check failure

Run48209086669/job147980410103 at8d512363 failed before browser/toolchain startup. The Git add subcommand does not accept --no-cone; the checkout already declares non-cone mode. Both admission and actual cleanup were verified. Original provider ZIP4203B SHA922cbf371901dd84c6130ad3b7720682acc02320938c61da3c6232cd3b4430c6 is retained unchanged.

The correction removes that one unsupported flag. Source checkout mode, shared resource guard, geometry, UI/data checks and all engineering acceptance gates remain unchanged. A new source/run must verify the corrected path; this failed run is never retried or relabeled passed.
