# Handoff

The [CI bootstrap](https://github.com/shaglama/npkjs/pull/1) and [plan](https://github.com/shaglama/npkjs/pull/4) are on main. [Hosted evidence](../research/baseline.md) records the initial fault checks. Milestone 01 implements a deliberately small expression language. The [README](../README.md) lists its limits.

## In progress

Next is **02.05** in [Source and conformance tools](steps/02-source.md). Extend `src/syntax/scan.npk` with parser-selected lexical goals and longest punctuator matching. Test the same slash and right brace under different goals, then the decimal lookahead for `?.`. Preserve `line_before` through comments. Keep newly recognized but unevaluated forms on the unsupported path. The scanner already handles whitespace, comments and the initial hashbang. Use `is_word` for literal keywords and `name_value` for decoded names. Defer strict, Await and Yield context rules to 02.09.

[Milestone 01](https://github.com/shaglama/npkjs/pull/6) passed its hosted gates and three negative controls. [Test262 discovery](https://github.com/shaglama/npkjs/pull/10) counts 54,112 test paths, including one without a .js suffix, and 314 fixtures. All 103,972 variants remain pending. Only synthetic outcomes exercise the runner so far.

The VM began using `flt64` ahead of 03.01 after the [optional differential test](../tests/cli/differential.py) exposed lost negative zero. Keep integer bounds until 03.02 replaces formatting and literal conversion. Parsing builds a postorder arena, so lowering stays iterative even on long left-associative expressions.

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
