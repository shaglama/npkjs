# Test262 discovery

`scripts/test262.sh` verifies the archive and the selected PyYAML wheel, checks the runner with synthetic outcomes, builds `build/test262.jsonl` and compares its digest and counts with [the baseline](baseline.json). It never executes upstream JavaScript. Production `npkjs` does not use Python or Test262.

The test command needs CPython 3.10–3.14 on x86-64 Linux with glibc, pip and curl. Downloaded files live under `.tools/test262/`. Only the verified wheel is installed into a temporary directory inside `build/`. The [compiler and corpus pins](../../.github/ci/pins.env) and [wheel hashes](../../.github/ci/requirements.txt) control cache reuse.

## How to read the manifest

One line is one path relative to the [pinned repository](https://github.com/tc39/test262/tree/3bdf15a6e251c469fea90cc613486b84272785a7). Records are sorted by path. Tests carry flags, features, ordered includes, locales, any negative expectation and all planned variants. Fixture records are dependency-only. The [runner](runner.py) follows the pinned [interpretation guide](https://github.com/tc39/test262/blob/3bdf15a6e251c469fea90cc613486b84272785a7/INTERPRETING.md).

* The original [.js census](../../research/baseline.md) counted 54,111 candidates. Discovery adds one extensionless file ending in `forofstatementjs` with valid test metadata and the `explicit-resource-management` feature. Keep it visible under its actual name. No claim about edition eligibility follows from discovery.
* The archive includes 314 fixtures, including JSON, binary and extensionless dependencies. The filename marker `_FIXTURE` takes precedence over the suffix. Fixtures never become standalone passes.
* Two module cases also carry `raw`. They run once with the module goal, unchanged source and no harness. Other raw inputs get one unchanged script variant. Ordinary scripts expand to two variants unless restricted by their flags.
* All 103,972 variants are pending. Before running a shard, classify features against the selected edition and host. The adapter must provide a fresh realm and return an observation distinguishing test exceptions, harness errors, timeouts, unsupported features and process failures. The synthetic host in [check.py](check.py) can test these rules but cannot award an engine pass.

## Updating pins

Review the upstream guide and changes to features, flags, supported Python wheels and licenses. Update the pins, run `scripts/test262.sh` and inspect its diff. Reconcile every added and removed path with the previous manifest, including fixtures and nonstandard suffixes. Review any change to variant expansion or expected phases. Commit a new baseline only after accounting for the differences. Never derive the expected digest during a normal CI run.
