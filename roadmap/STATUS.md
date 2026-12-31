# Handoff

The [CI bootstrap](https://github.com/shaglama/npkjs/pull/1) and [plan](https://github.com/shaglama/npkjs/pull/4) are on main. [Hosted evidence](../research/baseline.md) records the initial fault checks. Milestone 01 implements a deliberately small expression language. The [README](../README.md) lists its limits.

## In progress

**02.10** in [Source and conformance tools](steps/02-source.md) is on `feat/test262-parse`. The [parse-only checks](../tests/test262/README.md#parse-only-checks) and CLI suite passed offline in both modes. Verify the [new stage](verification.md) with a disposable draft from this branch. On `proof/test262-parse-exit` only, make the decoder treat every nonzero exit as a parse SyntaxError. Confirm `test_unsupported_cannot_pass` fails on GitHub. Close the draft without merging, delete the proof branch and record the failure URL here and in the real PR. Finish the checkpoint on `feat/test262-parse`, rerun `scripts/test.sh` and open that PR against main. Next comes [03.01](steps/03-values.md).

The statement entry point is `src/syntax/parse.npk`. `Script.body` links statements in source order. `Script.roots` still indexes top-level expressions for the temporary arithmetic emitter. `src/syntax/expression.npk` accepts an In flag. `src/syntax/control.npk` handles restricted productions and function-local label lookup. `src/syntax/declarations.npk` checks static name conflicts before lowering. Reuse these rules in 04.01 when adding environments. `Script.cover` holds the first deferred object-literal error until a complete expression or unsupported pattern is identified. Scope those errors to individual patterns when converting covers in 05.08.

[Milestone 01](https://github.com/shaglama/npkjs/pull/6) passed its hosted gates and three negative controls. [Test262 discovery](https://github.com/shaglama/npkjs/pull/10) counts 54,112 test paths, including one without a .js suffix, and 314 fixtures. The [parse baseline](../tests/test262/parse-baseline.json) covers 116 variants, with 103,856 pending for parsing. All 103,972 remain pending for execution.

The VM began using `flt64` ahead of 03.01 after the [optional differential test](../tests/cli/differential.py) exposed lost negative zero. Keep integer execution bounds until 03.02 replaces formatting and literal conversion.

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
