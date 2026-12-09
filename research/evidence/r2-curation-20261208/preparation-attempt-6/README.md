# Preserved archive URL diagnostic failure

Run [48229538855](https://github.com/pwdel/autonomous-crawler-docs/actions/runs/48229538855) passed all11 focused dependency fixtures, then stopped on a root-relative slash before writing an archive or committing/pushing. The prior diagnostic omitted its owning source path. The successor collects bounded source-qualified closure failures before any output, keeping every missing/root-relative check fatal. Original artifact16248582886/6055B/SHA7f8de970eaf8193f85a4c486fd4dd694d6a0931ae7189d2a97a645c6e3c1ee41 retained.
