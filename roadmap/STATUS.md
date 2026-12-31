# Handoff

The [CI bootstrap](https://github.com/shaglama/npkjs/pull/1) and [plan](https://github.com/shaglama/npkjs/pull/4) are on main. [Hosted evidence](../research/baseline.md) records the initial fault checks. Milestone 01 implements a deliberately small expression language. The [README](../README.md) lists its limits.

## In progress

Next is **03.02** in [Values and heap](steps/03-values.md). Begin with bit-exact conversion and shortest-output fixtures in both modes. Include halfway cases, 2^53 neighbours, overflow, subnormals, the 1e−6 and 1e21 formatting boundaries, and long literals with separators. Use the [Number probe](../tests/unit/numberprobe.npk) for the bit patterns. Keep the shell's display of −0 separate from JavaScript string conversion.

The scanner already preserves source spans, radix and legacy flags. Replace `integer_constant` in `src/code/lower.npk`, change the constant pool and verifier in `src/code/chunk.npk`, and replace integer output in `src/vm/run.npk`. Remove the temporary `MAX_INTEGER` guards together once both conversion directions pass. Update the CLI fixtures for retired restrictions. Keep BigInt separate for 03.08.

The statement entry point is `src/syntax/parse.npk`. `Script.body` links statements in source order. `Script.roots` still indexes top-level expressions for the temporary arithmetic emitter. `src/syntax/expression.npk` accepts an In flag. `src/syntax/control.npk` handles restricted productions and function-local label lookup. `src/syntax/declarations.npk` checks static name conflicts before lowering. Reuse these rules in 04.01 when adding environments. `Script.cover` holds the first deferred object-literal error until a complete expression or unsupported pattern is identified. Scope those errors to individual patterns when converting covers in 05.08.

[Milestone 01](https://github.com/shaglama/npkjs/pull/6) passed its hosted gates and three negative controls. [Test262 discovery](https://github.com/shaglama/npkjs/pull/10) counts 54,112 test paths, including one without a .js suffix, and 314 fixtures. The [parse baseline](../tests/test262/parse-baseline.json) covers 116 variants, with 103,856 pending for parsing. All 103,972 remain pending for execution.

The [VM](../src/vm/run.npk) now uses tagged values. Number equality came forward from 03.10 to check this representation. Heap handles currently validate shape only. The slot table and checks for stale references come in 03.03.

## Completed steps

| Step | Evidence file from repository root | Reproduce and notes |
| --- | --- | --- |
| 01.01 | `tests/cli/check.py` | `scripts/test.sh` checks stdin, file paths, usage, missing files and help with stdin held open. |
| 01.02 | `src/syntax/scan.npk` | `scripts/test.sh` checks spans, maximal tokens, malformed bytes and bounds. |
| 01.03 | `src/syntax/parse.npk` | `scripts/test.sh` checks subtraction grouping, calls, prefix depth and full consumption. |
| 01.04 | `tests/unit/core.npk` | `scripts/test.sh` checks instruction order, stack depth and malformed chunks. |
| 01.05 | `src/vm/run.npk` | `scripts/test.sh` checks a hand-built subtraction program, range failures, output failure and signed zero. |
| 01.06 | `examples/first.js` | `build/O2/npkjs examples/first.js` prints 14, −10 and 42 on separate lines. Check mode is silent. |
| 01.07 | `tests/cli/arithmetic.py` | `scripts/test.sh` checks 256 generated trees per build. `python3 tests/cli/differential.py` adds local comparisons with Node. |
| 02.01 | `tests/test262/baseline.json` | `scripts/test262.sh` rebuilds the manifest and compares its full digest, counts and original .js census. |
| 02.02 | `tests/test262/check.py` | `scripts/test262.sh` runs synthetic variant, realm, negative phase, timeout, crash and harness checks. |
| 02.03 | `tests/unit/core.npk` | `scripts/test.sh` checks strict UTF-8, sliced surrogate pairs, UTF-16 columns, hashbangs and line endings in comments. Counting bytes instead failed with exit 11. |
| 02.04 | `tests/unit/identifiers.npk` | `scripts/test.sh` regenerates Unicode 18.0.0 tables and compares all 1,114,112 code points in both builds. Allowing a continuation at the start failed with exit 58. `python3 tests/cli/differential.py` checked 94 syntax cases with Node v22.22.1 and exposed an invalid character masked by an unsupported reference. |
| 02.05 | `tests/unit/lexical.npk` | `scripts/test.sh` checks all 57 punctuators, comment line breaks, regex and template boundaries, and repeated offsets under different goals. An offset-only cache failed with exit 60 for a slash and 61 for a brace. Removing the optional chain digit guard failed with 68. |
| 02.06 | `tests/unit/numbers.npk` | `scripts/test.sh` checks raw spelling, base, legacy flags, numeric errors and 512 generated integer conversions per build. Allowing a separator after a prefix evaluated `0x_FF` as 255 and failed the unit check with exit 80. `python3 tests/cli/differential.py` matched Node v22.22.1 on 322 numeric syntax cases. |
| 02.07 | `tests/unit/strings.npk` | `scripts/test.sh` checks escapes, lone surrogates, line endings, strict directives and nested tagged substitutions. A second decoding pass on escaped newlines failed with exit 107. `python3 tests/cli/differential.py` matched Node v22.22.1 on 289 syntax cases and 1,200 raw and cooked UTF-16 pairs. |
| 02.08 | `tests/unit/expressions.npk` | `scripts/test.sh` checks precedence, groups, targets, spread, chain boundaries, nested calls, statement results and depth limits. Flattening groups failed with exit 116. `python3 tests/cli/differential.py` matched Node v22.22.1 on 1,017 expression cases. Call results as assignment targets follow the core profile in [runtime](runtime.md). |
| 02.09 | `tests/unit/statements.npk` | `scripts/test.sh` checks statement trees, semicolon insertion, function boundaries, declarations, labels, line numbers and unsupported execution before effects. Inserting a semicolon after throw incorrectly accepted a line break and failed with exit 137. `python3 tests/cli/differential.py` matched Node v22.22.1 on 577 statement cases. Static name conflicts came forward from 04.01. [Runtime](runtime.md) records pending grammar. |
| 02.10 | `tests/test262/parse-baseline.json` | `scripts/test.sh` matched 49 accepts, 67 parse SyntaxErrors with byte spans and 67 separate repaired controls per build. [Checkpoint and edition map](../tests/test262/README.md#parse-only-checks). [Draft #21](https://github.com/shaglama/npkjs/pull/21) treated every nonzero probe exit as a SyntaxError. The [hosted check](https://github.com/shaglama/npkjs/actions/runs/52964653461/job/163985679373) failed in `test_unsupported_cannot_pass` and on malformed UTF-8, depth and size limits. Closed without merging. |
| 03.01 | `tests/unit/values.npk` | `scripts/test.sh` checked value tags, nominal handles, binary64 and 601 CLI cases per build. Forcing both zero signs to +0 failed with exit 156. Interchanging `Generation` and `HeapSlot` failed with `NITPICK-TYPE-007`. `python3 tests/cli/differential.py` matched Node.js v22.22.1 on 2,624 binary64 pairs per build. [Draft #23](https://github.com/shaglama/npkjs/pull/23) removed `nsz` from the forbidden flags. The [hosted check](https://github.com/shaglama/npkjs/actions/runs/52966831520/job/163992880837) failed on `fadd nsz`. Closed without merging. |
