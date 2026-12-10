import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pages_dispatch as pages


class PagesDispatchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.evidence = Path(temp.name)
        self.sha = "a" * 40

    def test_admission_denial_stops_phase_without_submitting_a_run(self):
        def dispatch(args):
            self.assertEqual(args[0], "check")
            print(json.dumps({"status": "denied", "reasons": ["unknown memory telemetry"]}))
            return 2

        for phase in ("hydrate-docs", "hydrate-lab", "validate", "package"):
            with self.subTest(phase=phase), self.assertRaisesRegex(RuntimeError, "Admission denied"):
                pages.guard(dispatch, ROOT, self.evidence, phase, "pages-1", self.sha)
            self.assertEqual("denied", json.loads(
                (self.evidence / f"{phase}-admission.json").read_text())["status"])
            self.assertFalse((self.evidence / f"{phase}-terminal.json").exists())

    def test_dispatch_reuses_policy_and_preserves_terminal_evidence_and_cleanup(self):
        checkpoint = self.evidence / "launcher" / "checkpoint.json"
        checkpoint.parent.mkdir()
        checkpoint.write_text('{"status":"succeeded"}')
        log = checkpoint.with_name("output.log")
        log.write_text("validation log")
        calls = []

        def dispatch(args):
            calls.append(args)
            if args[0] == "check":
                print(json.dumps({"status": "ready"}))
            else:
                print(json.dumps({
                    "status": "succeeded", "exit_code": 0, "checkpoint": str(checkpoint),
                    "scratch_path": str(checkpoint.parent / "removed-scratch"),
                }))
            return 0

        pages.guard(dispatch, ROOT, self.evidence, "validate", "pages-1", self.sha)
        self.assertEqual(calls[0][1:], calls[1][1:5])
        self.assertEqual(calls[0][1:], ["--workspace", str(ROOT), "--policy", str(ROOT / pages.POLICY)])
        self.assertEqual(calls[1][5:8], ["--job-id", "pages-1", "--"])
        self.assertNotIn("--state-root", calls[1])
        terminal = json.loads((self.evidence / "validate-terminal.json").read_text())
        self.assertEqual(pages.sha256(log), terminal["log_sha256"])
        self.assertEqual(pages.sha256(checkpoint), terminal["checkpoint_sha256"])
        self.assertTrue(terminal["scratch_removed"])

    def test_source_pin_is_read_from_committed_docs_and_verified_for_all_validation(self):
        lab_sha = "b" * 40
        pin = json.dumps({"repository": pages.LAB_REPO, "commit": lab_sha})
        with patch.object(pages, "git_output", return_value=pin) as git:
            self.assertEqual(lab_sha, pages.read_lab_pin(ROOT, self.sha))
        git.assert_called_once_with(ROOT, "show", f"{self.sha}:research/lab-import.json")
        with patch.object(pages, "read_lab_pin", return_value=lab_sha),                 patch.object(pages, "verify_head") as verify,                 patch.object(pages, "check_build") as builder,                 patch.object(pages, "sha256", return_value="out"),                 patch.object(pages, "run") as run,                 patch.dict(os.environ, TMPDIR=str(self.evidence)):
            pages.validate_site(ROOT, self.evidence, self.sha)
        lab = ROOT / pages.LAB
        self.assertEqual([(ROOT, self.sha), (lab, lab_sha)], [call.args for call in verify.call_args_list])
        self.assertEqual(str(lab), builder.call_args.args[2]["CRAWLER_LAB_REPO"])
        for call in run.call_args_list:
            self.assertEqual(str(lab), call.kwargs["env"]["CRAWLER_LAB_REPO"])
        audit = next(call for call in run.call_args_list if "scripts/check_research.py" in call.args)
        self.assertIn(f"https://github.com/pwdel/autonomous-crawler-docs={ROOT}", audit.args)
        install = next(call for call in run.call_args_list if call.args[1:3] == ("npm", "ci"))
        self.assertIn("--ignore-scripts", install.args)

    def test_transferred_lab_uses_new_transport_without_changing_import_identity(self):
        lab_sha = "b" * 40
        root = self.evidence / "docs"
        root.mkdir()
        with patch.object(pages, "read_lab_pin", return_value=lab_sha), \
                patch.object(pages, "git_output", return_value="false"), \
                patch.object(pages, "verify_head") as verify, \
                patch.object(pages, "run") as run:
            pages.hydrate_lab(root, self.evidence, self.sha)
        lab = root / pages.LAB
        commands = [call.args for call in run.call_args_list]
        self.assertIn((lab, *pages.GIT, "remote", "add", "origin",
                       "https://github.com/autonomousrover/autonomous-crawler-lab"), commands)
        self.assertIn((lab, *pages.GIT, "checkout", "--quiet", "--detach", lab_sha), commands)
        self.assertEqual("https://github.com/pwdel/autonomous-crawler-lab", pages.LAB_REPO)
        verify.assert_called_once_with(lab, lab_sha)

    def test_generation_refuses_unexpected_files_and_fails_with_receipt_for_allowed_patch(self):
        allowed = "engineering/solar-cad.html"
        candidate = b"bounded generated patch"
        output = ["", "showcase/archive/edition/index.html"]
        with patch.object(pages, "git_output", side_effect=output), patch.object(pages, "run"):
            with self.assertRaisesRegex(ValueError, "Unexpected generated output"):
                pages.generate_patch(ROOT, self.evidence, {})
        self.assertFalse((self.evidence / "generated-pages.patch").exists())
        with patch.object(pages, "git_output", side_effect=["", allowed, "", self.sha]),                 patch.object(pages, "run"), patch.object(pages, "sha256", return_value="out"),                 patch.object(subprocess, "check_output", return_value=candidate):
            with self.assertRaisesRegex(RuntimeError, "reviewed and committed"):
                pages.generate_patch(ROOT, self.evidence, {})
        receipt = json.loads((self.evidence / "generated-pages.json").read_text())
        self.assertEqual(hashlib.sha256(candidate).hexdigest(), receipt["patch_sha256"])
        self.assertEqual({allowed: "out"}, receipt["output_sha256"])

    def test_main_and_pull_requests_cannot_run_candidate_generation(self):
        for event, ref in [("push", "refs/heads/main"), ("pull_request", pages.PREPARE_BRANCH)]:
            with self.subTest(event=event, ref=ref),                     patch.dict(os.environ, GITHUB_EVENT_NAME=event, GITHUB_REF=ref),                     patch.object(pages, "generate_patch") as generate,                     patch.object(pages, "run", side_effect=subprocess.CalledProcessError(1, "build")):
                with self.assertRaises(subprocess.CalledProcessError):
                    pages.check_build(ROOT, self.evidence, {})
                generate.assert_not_called()

    def test_package_hydrates_pinned_tree_after_fetch_leaves_blobs_missing(self):
        origin = self.evidence / "origin"
        clone = self.evidence / "sparse"
        evidence = self.evidence / "pages-package-evidence"
        origin.mkdir()
        evidence.mkdir()
        local_git = dict(os.environ, GIT_ALLOW_PROTOCOL="file")

        def git(root, *args, offline=False):
            environment = local_git.copy()
            if offline:
                environment.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
            return subprocess.check_output([*pages.GIT, *args], cwd=root, env=environment,
                                           text=True, timeout=20).strip()

        git(origin, "init", "--quiet")
        git(origin, "config", "uploadpack.allowFilter", "true")
        git(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
        (origin / "bootstrap.txt").write_text("bootstrap")
        (origin / "payload.txt").write_text("committed payload")
        git(origin, "add", ".")
        git(origin, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
            "commit", "--quiet", "-m", "sparse checkpoint fixture")
        sha = git(origin, "rev-parse", "HEAD")
        payload_oid = git(origin, "rev-parse", "HEAD:payload.txt")
        git(self.evidence, "clone", "--quiet", "--filter=blob:none", "--no-checkout",
            origin.as_uri(), str(clone))
        git(clone, "sparse-checkout", "set", "--no-cone", "/bootstrap.txt")
        git(clone, "checkout", "--quiet", "--detach", sha)
        self.assertIn("?" + payload_oid,
                      git(clone, "rev-list", "--objects", "--missing=print", sha + "^{tree}", offline=True))

        def hydrate_command(root, *args):
            # Model a successful history fetch that leaves the payload promised.
            if args[len(pages.GIT)] != "fetch":
                git(root, *args[len(pages.GIT):])

        with patch.dict(os.environ, local_git | {"RUNNER_TEMP": str(self.evidence), "GITHUB_SHA": sha}), \
                patch.object(pages, "run", side_effect=hydrate_command):
            pages.phase_main(clone, "hydrate-package-docs", evidence, sha)
        inventory = git(clone, "ls-tree", "-rl", sha, offline=True)
        self.assertNotIn("BAD", inventory)
        self.assertEqual("committed payload", git(clone, "cat-file", "blob", payload_oid, offline=True))
        receipt = json.loads((evidence / "docs-tree-closure.json").read_text())
        self.assertEqual(sha, receipt["source_commit"])
        self.assertEqual(1, receipt["before_materialization"]["missing"])
        self.assertEqual(0, receipt["after_materialization"]["missing"])

    def test_incomplete_tree_fails_hydration_with_retained_counts(self):
        counts = {"present": 2, "missing": 1}
        with patch.object(pages, "verify_head"), patch.object(pages, "git_output", return_value="false"), \
                patch.object(pages, "run"), patch.object(pages, "pinned_tree_counts", return_value=counts):
            with self.assertRaisesRegex(ValueError, "missing objects after materialization"):
                pages.hydrate_docs(ROOT, self.evidence, self.sha, full=False)
        receipt = json.loads((self.evidence / "docs-tree-closure.json").read_text())
        self.assertEqual({"source_commit": self.sha, "before_materialization": counts,
                          "after_materialization": counts}, receipt)

    def test_package_matches_official_pages_tar_and_refuses_unsafe_or_missing_entries(self):
        archive = self.evidence / "artifact.tar"
        def make_tar(entries):
            with tarfile.open(archive, "w") as output:
                for entry in entries:
                    member = tarfile.TarInfo(entry)
                    member.size = 1
                    output.addfile(member, io.BytesIO(b"1"))

        make_tar("./" + name for name in pages.PAGES_MEMBERS)
        self.assertEqual(len(pages.PAGES_MEMBERS), pages.inspect_archive(archive)["entries"])
        for extra in (".git/config", ".github/workflows/research.yml", "../escape"):
            make_tar([*pages.PAGES_MEMBERS, extra])
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "Unexpected Pages archive entry"):
                pages.inspect_archive(archive)
        make_tar(["index.html"])
        with self.assertRaisesRegex(ValueError, "Missing Pages archive entries"):
            pages.inspect_archive(archive)
        with patch.object(pages, "run") as run:
            pages.archive_site(ROOT, self.evidence / "site", archive)
        command = run.call_args_list[-1].args[1:]
        self.assertIn("--dereference", command)
        self.assertIn("--hard-dereference", command)
        self.assertIn("--exclude=.[^/]*", command)
        self.assertEqual(".", command[-1])

    def test_package_stages_under_owned_scratch_and_retains_runner_archive(self):
        runner = self.evidence / "runner"
        evidence = runner / "pages-package-evidence"
        scratch = self.evidence / "scratch"
        evidence.mkdir(parents=True)
        scratch.mkdir()
        site = scratch / "pages-staging"
        artifact = runner / "artifact.tar"

        def package_command(root, *args, env=None):
            self.assertEqual((env or {}).get("GIT_NO_LAZY_FETCH"), "1")
            self.assertEqual(args, (sys.executable, "scripts/package_pages.py",
                                    "--output", str(site), "--source", self.sha))
            manifest = site / "assets/pages-transport-manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({"source_commit": self.sha}))

        def make_archive(root, source, output):
            self.assertEqual((source, output), (site, artifact))
            with tarfile.open(output, "w") as archive:
                for path in pages.PAGES_MEMBERS:
                    member = tarfile.TarInfo(path)
                    member.size = 1
                    archive.addfile(member, io.BytesIO(b"1"))

        with patch.dict(os.environ, TMPDIR=str(scratch)), patch.object(pages, "verify_head"), \
                patch.object(pages, "run", side_effect=package_command), \
                patch.object(pages, "archive_site", side_effect=make_archive):
            pages.package_site(ROOT, evidence, self.sha)
        receipt = json.loads((evidence / "pages-artifact.json").read_text())
        self.assertEqual(receipt["source_commit"], self.sha)
        self.assertEqual(receipt["sha256"], pages.sha256(artifact))
        self.assertEqual(receipt["transport_manifest_sha256"],
                         pages.sha256(site / "assets/pages-transport-manifest.json"))
        self.assertFalse((runner / "pages-staging").exists())

    def test_internal_phase_rejects_wrong_path_and_unknown_mode(self):
        with patch.dict(os.environ, RUNNER_TEMP=str(self.evidence), GITHUB_SHA=self.sha),                 patch.object(pages, "package_site", new_callable=Mock) as package:
            with self.assertRaisesRegex(ValueError, "Unexpected Pages phase evidence directory"):
                pages.phase_main(ROOT, "package", self.evidence, self.sha)
            package.assert_not_called()
        with patch("sys.stderr", new=io.StringIO()), self.assertRaises(SystemExit):
            pages.main(["maintenance"])
