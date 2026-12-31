# Working on npkjs

1. Read [the handoff](roadmap/STATUS.md) and [the plan](roadmap/README.md). Run `python3 scripts/check-roadmap.py` to locate the next step. Inspect the current branch, uncommitted work and any open PR first.
2. Change only this repository. Sibling projects are read-only references. Keep builds, caches and temporary fixtures in `build/` or `.tools/` here.
3. Use a feature branch and pull request. Never push to main. Merge only a current PR with passing CI. Follow [verification](roadmap/verification.md) when adding a gate.
4. Write the engine and host in Nitpick. Add a small test for the intended result and one for the failure path. Run `scripts/test.sh` at the repository root.
5. Keep README claims current. Record evidence and the next action in the handoff, including partial progress if interrupted. Reduce suspected compiler bugs here.
