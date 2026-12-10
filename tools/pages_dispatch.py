#!/usr/bin/env python3
"""Dispatch full research validation and packaging on a GitHub-hosted runner."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
VENDOR = Path("tools/pages-dispatch-v0.8.0")
LAUNCHER = VENDOR / "scripts/job_dispatch.py"
POLICY = Path("configs/pages-dispatch-policy.json")
VENDOR_HASHES = {
    LAUNCHER: "517c65631de83c6cda2888d627b73a36398658af0cdf1cd1ef61271d9ef1f604",
    VENDOR / "references/dispatch-policy.json":
        "0e6312ae6049c494d58259f9f1ae59d29ccbc5a18b636dd122aa3581ee4c3398",
}
GIT = ("git", "-c", "gc.auto=0", "-c", "maintenance.auto=false")
HISTORICAL_BRANCHES = "+refs/heads/*:refs/remotes/origin/*"
LAB = Path("_sources/autonomous-crawler-lab")
# The imported record's evidence identity remains immutable after an owner transfer.
LAB_REPO = "https://github.com/pwdel/autonomous-crawler-lab"
LAB_TRANSPORT = "https://github.com/autonomousrover/autonomous-crawler-lab"
GENERATED_PATHS = {
    "engineering/ai-mechanical-review.html",
    "engineering/mechanical-r2/index.html",
    "index.html",
    "engineering/mechanical-r2-preview.html",
    "engineering/solar-cad.html",
    "engineering/interconnect/index.html",
    "engineering/interconnect/publication-manifest.json",
    "engineering/afton/publication-manifest.json",
    "engineering/afton72/publication-manifest.json",
    "engineering/pi-wake-battery/publication-manifest.json",
}
PREPARE_BRANCH = "refs/heads/publish/paused-status-20261206"
PATCH_LIMIT = 128 * 1024
PAGES_MEMBERS = {
    "index.html", "engineering/solar-cad.html", "engineering/interconnect/index.html",
    "assets/pages-transport-manifest.json",
}
PHASES = {
    "research": ("hydrate-docs", "hydrate-lab", "validate"),
    "package": ("hydrate-package-docs", "package"),
}


def write_json(path, record):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(root, *args, env=None):
    print("+", *args, flush=True)
    subprocess.run(args, cwd=root, env=env, check=True)


def git_output(root, *args):
    return subprocess.check_output([*GIT, *args], cwd=root, text=True).rstrip("\n")


def require_sha(value):
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{40}", value):
        raise ValueError("Expected a full Git commit SHA")
    return value


def verify_head(root, expected):
    if git_output(root, "rev-parse", "HEAD") != expected:
        raise ValueError(f"{root.name} HEAD differs from pinned commit {expected}")


def read_lab_pin(root, docs_sha):
    value = json.loads(git_output(root, "show", f"{docs_sha}:research/lab-import.json"))
    if value["repository"] != LAB_REPO:
        raise ValueError("Unexpected repository in the committed Lab import")
    return require_sha(value["commit"])


def pinned_tree_counts(root, docs_sha):
    inventory = subprocess.check_output(
        [*GIT, "rev-list", "--objects", "--no-object-names", "--missing=print", f"{docs_sha}^{{tree}}"],
        cwd=root, env=dict(os.environ, GIT_NO_LAZY_FETCH="1"), text=True,
    ).splitlines()
    missing = sum(line.startswith("?") for line in inventory)
    return {"present": len(inventory) - missing, "missing": missing}


def hydrate_docs(root, evidence, docs_sha, full):
    verify_head(root, docs_sha)
    shallow = git_output(root, "rev-parse", "--is-shallow-repository") == "true"
    depth = ["--unshallow"] if shallow else []
    refs = [docs_sha, HISTORICAL_BRANCHES] if full else [docs_sha]
    run(root, *GIT, "fetch", "--quiet", "--refetch", "--no-filter",
        *(["--tags"] if full else ["--no-tags"]), *depth, "origin", *refs)
    closure = evidence / "docs-tree-closure.json"
    record = {"source_commit": docs_sha, "before_materialization": pinned_tree_counts(root, docs_sha)}
    write_json(closure, record)
    print(json.dumps(record, sort_keys=True), flush=True)

    # Checkout batch-prefetches missing blobs. A size or payload query during
    # packaging could otherwise fetch each missing object individually.
    run(root, *GIT, "sparse-checkout", "disable")
    record["after_materialization"] = pinned_tree_counts(root, docs_sha)
    write_json(closure, record)
    print(json.dumps(record, sort_keys=True), flush=True)
    if record["after_materialization"]["missing"]:
        raise ValueError(f"Pinned Docs tree still has missing objects after materialization: {docs_sha}")
    if git_output(root, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("The Docs history is still shallow")
    verify_head(root, docs_sha)


def hydrate_lab(root, evidence, docs_sha):
    lab_sha = read_lab_pin(root, docs_sha)
    request = {"docs_sha": docs_sha, "lab_sha": lab_sha, "lab_repository": LAB_REPO, "lab_transport": LAB_TRANSPORT}
    write_json(evidence / "sources-request.json", request)
    lab = root / LAB
    lab.mkdir(parents=True, exist_ok=False)
    run(lab, *GIT, "init", "--quiet")
    run(lab, *GIT, "remote", "add", "origin", LAB_TRANSPORT)
    run(lab, *GIT, "fetch", "--quiet", "--tags", "origin", lab_sha, HISTORICAL_BRANCHES)
    run(lab, *GIT, "checkout", "--quiet", "--detach", lab_sha)
    if git_output(lab, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("The Lab history is still shallow")
    verify_head(lab, lab_sha)
    write_json(evidence / "sources.json", request)


def generate_patch(root, evidence, environment):
    if git_output(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("Prepared Pages output requires a clean Docs checkout")
    run(root, sys.executable, "scripts/build_research.py", env=environment)
    changed = set(git_output(root, "diff", "--name-only", "HEAD").splitlines())
    if not changed or changed - GENERATED_PATHS:
        raise ValueError(f"Unexpected generated output paths: {sorted(changed)}")
    if git_output(root, "ls-files", "--others", "--exclude-standard"):
        raise ValueError("The builder produced untracked paths")
    patch = subprocess.check_output(
        [*GIT, "diff", "--no-ext-diff", "--binary", "HEAD", "--", *sorted(changed)], cwd=root,
    )
    if not 0 < len(patch) <= PATCH_LIMIT:
        raise ValueError("Generated Pages patch exceeds its bounded size")
    (evidence / "generated-pages.patch").write_bytes(patch)
    write_json(evidence / "generated-pages.json", {
        "source": git_output(root, "rev-parse", "HEAD"),
        "patch_sha256": hashlib.sha256(patch).hexdigest(),
        "output_sha256": {path: sha256(root / path) for path in sorted(changed)},
    })
    raise RuntimeError("Generated output must be reviewed and committed before Pages validation")


def check_build(root, evidence, environment):
    try:
        run(root, sys.executable, "scripts/build_research.py", "--check", env=environment)
    except subprocess.CalledProcessError:
        if os.environ.get("GITHUB_EVENT_NAME") == "push" and os.environ.get("GITHUB_REF") == PREPARE_BRANCH:
            generate_patch(root, evidence, environment)
        raise


def validate_site(root, evidence, docs_sha):
    verify_head(root, docs_sha)
    lab = root / LAB
    verify_head(lab, read_lab_pin(root, docs_sha))
    environment = dict(os.environ, CRAWLER_LAB_REPO=str(lab),
                       npm_config_cache=str(Path(os.environ["TMPDIR"]) / "npm-cache"))
    run(root, sys.executable, "scripts/sync_research.py", "--lab", str(lab), "--check", env=environment)
    run(root, sys.executable, "scripts/check_research.py", "--source-repo",
        f"{LAB_REPO}={lab}", "--source-repo",
        f"https://github.com/pwdel/autonomous-crawler-docs={root}", env=environment)
    check_build(root, evidence, environment)
    run(root, sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v", env=environment)
    run(root, sys.executable, "-m", "unittest", "discover", "-s", "engineering/tests", "-v", env=environment)
    run(root, "node", "--version", env=environment)
    run(root, "npm", "--version", env=environment)
    run(root, "npm", "ci", "--ignore-scripts", env=environment)
    run(root, "npm", "test", env=environment)
    write_json(evidence / "validated-output.json", {
        path: sha256(root / path) for path in sorted(GENERATED_PATHS)
    })


def archive_site(root, site, artifact):
    # Official upload-pages-artifact@v5.0.0 Linux entry layout and exclusions:
    # https://github.com/actions/upload-pages-artifact/blob/v5.0.0/action.yml
    run(root, "tar", "--version")
    run(root, "tar", "--dereference", "--hard-dereference", "--directory", str(site),
        "-cf", str(artifact), "--exclude=.git", "--exclude=.github", "--exclude=.[^/]*", ".")


def inspect_archive(artifact):
    pages = set()
    entries = 0
    with tarfile.open(artifact, mode="r|") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if (path.is_absolute() or any(part.startswith(".") for part in path.parts)
                    or not (member.isfile() or member.isdir())):
                raise ValueError(f"Unexpected Pages archive entry: {member.name}")
            if member.isfile() and path.as_posix() in PAGES_MEMBERS:
                pages.add(path.as_posix())
            entries += 1
    if pages != PAGES_MEMBERS:
        raise ValueError(f"Missing Pages archive entries: {sorted(PAGES_MEMBERS - pages)}")
    return {"bytes": artifact.stat().st_size, "sha256": sha256(artifact), "entries": entries}


def package_site(root, evidence, docs_sha):
    verify_head(root, docs_sha)
    staging = evidence.parent
    site = Path(os.environ["TMPDIR"]) / "pages-staging"
    artifact = staging / "artifact.tar"
    run(root, sys.executable, "scripts/package_pages.py", "--output", str(site), "--source", docs_sha,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1"))
    print(f"Packaged pinned Docs tree with lazy fetch disabled: {docs_sha}", flush=True)
    archive_site(root, site, artifact)
    receipt = inspect_archive(artifact)
    manifest = site / "assets/pages-transport-manifest.json"
    if json.loads(manifest.read_text(encoding="utf-8"))["source_commit"] != docs_sha:
        raise ValueError("Pages package differs from pinned Docs source")
    receipt.update(source_commit=docs_sha, transport_manifest_sha256=sha256(manifest))
    write_json(evidence / "pages-artifact.json", receipt)


def invoke(dispatch, args, receipt):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = dispatch(args)
    result = json.loads(output.getvalue())
    result["launcher_exit"] = code
    write_json(receipt, result)
    return result


def guard(dispatch, root, evidence, phase, job_id, docs_sha):
    options = ["--workspace", str(root), "--policy", str(root / POLICY)]
    admission = invoke(dispatch, ["check", *options], evidence / f"{phase}-admission.json")
    if admission["launcher_exit"] or admission["status"] != "ready":
        raise RuntimeError(f"Admission denied for {phase}: {admission.get('reasons', admission.get('reason'))}")

    command = [sys.executable, "-B", str(root / "tools/pages_dispatch.py"),
               "_phase", phase, str(evidence), docs_sha]
    receipt = evidence / f"{phase}-terminal.json"
    terminal = invoke(dispatch, ["run", *options, "--job-id", job_id, "--", *command], receipt)
    if terminal.get("checkpoint"):
        checkpoint = Path(terminal["checkpoint"])
        log = checkpoint.with_name("output.log")
        for label, path in (("checkpoint", checkpoint), ("log", log)):
            if path.is_file():
                suffix = "json" if label == "checkpoint" else "log"
                copy = evidence / f"{phase}-{label}.{suffix}"
                shutil.copyfile(path, copy)
                terminal[f"{label}_sha256"] = sha256(copy)
        if terminal.get("scratch_path"):
            terminal["scratch_removed"] = not Path(terminal["scratch_path"]).exists()
        write_json(receipt, terminal)
    if (terminal["launcher_exit"] or terminal["status"] != "succeeded"
            or terminal.get("exit_code") != 0 or not terminal.get("scratch_removed")
            or "checkpoint_sha256" not in terminal or "log_sha256" not in terminal):
        raise RuntimeError(f"Phase {phase} failed; inspect {receipt.name} and its retained output")


def evidence_path(mode):
    # Runner temp holds durable CI outputs separately from the launcher's owned scratch.
    temp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    return temp / f"pages-{mode}-evidence"


def phase_main(root, phase, evidence, docs_sha):
    mode = next(name for name, phases in PHASES.items() if phase in phases)
    if evidence != evidence_path(mode) or not evidence.is_dir():
        raise ValueError("Unexpected Pages phase evidence directory")
    if docs_sha != require_sha(os.environ["GITHUB_SHA"]):
        raise ValueError("Unexpected Pages source commit")
    if phase.startswith("hydrate-") and phase.endswith("docs"):
        hydrate_docs(root, evidence, docs_sha, full=mode == "research")
    else:
        {"hydrate-lab": hydrate_lab, "validate": validate_site, "package": package_site}[
            phase](root, evidence, docs_sha)


def orchestrate(root, mode):
    evidence = evidence_path(mode)
    evidence.mkdir(exist_ok=False)
    summary = {
        "status": "checking", "mode": mode, "python_version": sys.version,
        "runner_os": os.environ.get("RUNNER_OS"), "runner_arch": os.environ.get("RUNNER_ARCH"),
        "github_run_id": os.environ["GITHUB_RUN_ID"], "attempt": os.environ["GITHUB_RUN_ATTEMPT"],
    }
    summary_path = evidence / "summary.json"
    write_json(summary_path, summary)
    try:
        docs_sha = require_sha(os.environ["GITHUB_SHA"])
        summary.update(docs_sha=docs_sha)
        if sys.version_info < (3, 11):
            raise RuntimeError("The runner must provide Python 3.11 or newer")
        hashes = {str(path): sha256(root / path) for path in (*VENDOR_HASHES, POLICY)}
        for path, expected in VENDOR_HASHES.items():
            if hashes[str(path)] != expected:
                raise ValueError(f"Vendored dispatch hash mismatch for {path}")
        summary.update(inputs_sha256=hashes, git_version=git_output(root, "--version"))
        sys.path.insert(0, str(root / LAUNCHER.parent))
        from job_dispatch import main as dispatch

        for phase in PHASES[mode]:
            job_id = f"pages-{summary['github_run_id']}-{summary['attempt']}-{phase}"
            summary.update(phase=phase, job_id=job_id)
            write_json(summary_path, summary)
            guard(dispatch, root, evidence, phase, job_id, docs_sha)
        summary.update(status="succeeded")
    except Exception as error:
        summary.update(status="failed", error=str(error))
        raise
    finally:
        summary["evidence_sha256"] = {
            path.name: sha256(path) for path in sorted(evidence.iterdir())
            if path.is_file() and path != summary_path
        }
        write_json(summary_path, summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in PHASES:
        modes.add_parser(mode)
    phase = modes.add_parser("_phase")
    phase.add_argument("name", choices=[name for phases in PHASES.values() for name in phases])
    phase.add_argument("evidence", type=Path)
    phase.add_argument("docs_sha", type=require_sha)
    args = parser.parse_args(argv)
    if args.mode == "_phase":
        phase_main(ROOT, args.name, args.evidence, args.docs_sha)
    else:
        orchestrate(ROOT, args.mode)


if __name__ == "__main__":
    main()
