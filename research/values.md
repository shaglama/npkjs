# Milestone 03 · Values and heap

The tested source is `9cdcd9a74f0e2297fd58fd9085beb009958ad0b2` on x86-64 Linux. The [pins](../.github/ci/pins.env) specify Nitpick `2ab8d2c4b258d516400371dc8211d513b915d3cf`, LLVM 20.1.8, Unicode 18.0.0 and the compiler, runtime, library and corpus digests. The SHA-256 of that pin file is `56382e3cfca3f8412a090b4605b65cd990d33e6c794638059ee37e46b55b2c72`.

## Reproduce

Run from the repository root at the tested revision.

```sh
scripts/test.sh
python3 -B tests/limits/replay.py
build/O2/npkjs --stats --gc-stress --heap-bytes 2395 --work-limit 485 examples/operators.js
```

The [replay](../tests/limits/replay.py) saves flags, stdout, diagnostics, exit status, guest counters, elapsed nanoseconds, checkout state and SHA-256 digests in `build/values-replay.json`. Both builds must agree on all six observations. Timing includes process startup and has no pass threshold beyond a ten-second timeout per invocation.

| [Operators demo](../examples/operators.js) | Exit | Output lines | Work | Instructions | Peak guest bytes | Collections |
| --- | --- | --- | --- | --- | --- | --- |
| Default | 0 | 7 | 485 | 41 | 4,576 | 0 |
| Forced collection | 0 | 7 | 485 | 41 | 2,395 | 22 |
| Forced, 2,394 bytes | 6 | 3 | 349 | 22 | 2,343 | 18 |
| Forced, 484 units | 6 | 7 | 484 | 40 | 2,395 | 22 |
| Forced, 2,395 bytes and 485 units | 0 | 7 | 485 | 41 | 2,395 | 22 |
| Forced, 2,396 bytes and 486 units | 0 | 7 | 485 | 41 | 2,395 | 22 |

The two expected refusals identify the join at `7:32` and the final `End` at `11:1`. All runs retained earlier output, verified the heap and left zero live cells after dropping the last roots. The [limits](../roadmap/runtime.md#resource-limits) default to 67,108,864 guest bytes and 67,108,864 cumulative work units. Host storage, parsing and elapsed time are outside these budgets.

## Coverage and controls

* Each build passed 901 CLI cases, the nonblocking help and failed write checks, 256 generated expressions, 1,024 integers, 557 decimals and 11,319 Number powers. The [heap fixture](../tests/limits/budgets.npk) swept 0 through 121 units in each collection mode. It checked the constant types, recovery after refusal, reclamation of an unreachable cycle and the UTF-16 result `🌍3-Infinitytrue`. The [teardown probe](../roadmap/verification.md#heap-teardown) passed 384 iterations per build with a separate 64 MiB process address-space limit.
* In separate disposable copies, change `try_text` to reserve zero payload bytes for strings of at least 4,096 units, or change `begin_instruction` to charge zero. Rebuild the [core suite](../tests/unit/core.npk) after each change. The first edit gave exit 207 and the second 202 in both builds. These extend existing CI stages. [Hosted fault checks](baseline.md) cover the original gates.
* Optional checks passed in both builds. `python3 -B tests/unit/bigint_model.py` checked 15,667 integer cases. `python3 -B tests/unit/coercion_model.py` compared 14 conversions for 3,540 UTF-16 inputs. `python3 -B tests/cli/differential.py` reproduced the [two known reciprocal square root differences](../roadmap/verification.md) with Node.js v22.22.1. Both npkjs results matched the 100-digit reference. No new mismatches, traps or timeouts occurred.
* Test262 `3bdf15a6e251c469fea90cc613486b84272785a7` contains 54,112 test paths and 314 fixtures. Each build matched the [lexical selection](../tests/test262/parse-baseline.json) on 49 accepts and 67 syntax errors, plus 67 repaired controls. The remaining 103,856 variants await parsing coverage. All 103,972 variants await execution, starting with the realm adapter in [04.12](../roadmap/steps/04-execution.md). These counts make no claim of full language conformance.
