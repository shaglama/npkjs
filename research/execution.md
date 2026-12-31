# Milestone 04 · Execution

The engine and test host at `918ab2699594b30ab2c8d94b7bcf72454bed8b62` ran on x86-64 Linux. The [pin file](../.github/ci/pins.env) specifies Nitpick `2ab8d2c4b258d516400371dc8211d513b915d3cf`, LLVM 20.1.8, Unicode 18.0.0, the archive revision and the expected compiler, library, runtime and input digests. The file itself has SHA-256 `56382e3cfca3f8412a090b4605b65cd990d33e6c794638059ee37e46b55b2c72`.

## Reproduce

Run from the repository root. The last command discards only the stats line when hashing the trace.

```sh
scripts/test.sh
python3 -B tests/limits/replay.py
python3 -B tests/cli/trace_matrix.py
python3 -B tests/cli/session_matrix.py
build/O2/npkjs --trace 256 --stats examples/tickets.js 2>build/tickets.jsonl
head -n -1 build/tickets.jsonl | sha256sum
```

The [ticket counter](../examples/tickets.js) closes over its last number. The loop skips the cancelled request with a labelled continue. The third issued ticket duplicates number 42. Catch records it and breaks out of the loop. The finalizer closes all four requests, including the skipped and duplicate requests. The last request never starts.

Both builds printed `Duplicate ticket = 42` and `Requests closed = 4`. Repeat with `--gc-stress` and with `build/O0/npkjs`. The trace and its summary had SHA-256 `c9cbe2f14fecee4854f817cdf271301813a252527bc62107859f305545ba41fc` in all four runs. The [trace tests](../tests/cli/tracing.py) also compare counters with tracing disabled and verify the completion value, entry reasons and handler count.

| Collection | Instructions | Branches | Handler entries | Work | Peak guest bytes | Requests | Collections | Live cells after teardown |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Default | 181 | 20 | 5 | 345 | 2,708 | 35 | 0 | 0 |
| Forced | 181 | 20 | 5 | 345 | 1,738 | 35 | 35 | 0 |

## Scope of the checks

* Each build passed 3,261 CLI cases, 1,200 [independent trace comparisons](../tests/cli/trace_model.py) and the [native VM fixtures](../tests/unit/core.npk). The stack comparison matched 300 traces across both builds and collection modes. The values replay reproduced all six observations per build.
* The optional session comparison used Node.js v22.22.1. All 8,512 observations per build agreed. The [native fixture](../tests/unit/sessions.npk) independently checks the known differences in [eval declarations](../roadmap/verification.md#eval-declarations) and [strict assignment](../roadmap/verification.md#eval-name-lookup).
* Test262 `3bdf15a6e251c469fea90cc613486b84272785a7` has 54,112 test paths, 103,972 variants and 314 fixtures. Per build the [parser](../tests/test262/parse-baseline.json) matched 49 accepts and 67 errors plus 67 repaired controls. The [Script adapter](../tests/test262/execute-baseline.json) revisited seven raw variants. Four scripts completed and three stopped at their expected parse errors. All three repaired controls threw at runtime. No selected case failed. Controls receive no corpus credit. The two selections overlap.
* The 103,965 variants outside the execution selection remain pending. The [runner notes](../tests/test262/README.md#script-execution) explain the limits of the selection, including the object operations needed by the standard harness. The adapter reported `unsupported` in the harness phase for the original `assert.js` and `sta.js` when tested individually in each build. Each variant currently gets an isolated heap. Cross-realm APIs and general objects remain in [milestone 05](../roadmap/steps/05-objects.md).
* The shell defaults to 64 MiB of guest heap and 67,108,864 work units. The execution probe allows 64 MiB and 1,000,000 work units per session. Inputs are limited to 1 MiB each. The adapter imposes a five-second process deadline.

## Isolation control

Moving session creation before the loop and teardown after it let a later variant see both the lexical and the eval-created global from an earlier one. The [isolation test](../tests/test262/check_execute.py) reported four throws in both local builds. Restoring a fresh session for each variant gave the expected single throw followed by three normal completions. The [verification notes](../roadmap/verification.md#script-adapter-checks) give the reproduction steps.

[Draft #63](https://github.com/shaglama/npkjs/pull/63) applied only that change to the test host at `6999521`. The [hosted job](https://github.com/shaglama/npkjs/actions/runs/53051327058/job/164274184548) passed the existing CLI and parser checks, built the O0 execution probe and failed exactly one of its nine checks. In `test_isolation_in_one_process` all four variants threw. CI stopped at O0. Both builds caught the fault locally. We closed the draft without merging and deleted its branch.
