# Test262 discovery, parsing and execution

`scripts/test262.sh` verifies the archive and the selected PyYAML wheel, checks the runner with synthetic outcomes, builds `build/test262.jsonl` and compares its digest and counts with [the baseline](baseline.json). It never executes upstream JavaScript. Production `npkjs` does not use Python or Test262.

The test command needs CPython 3.10–3.14 on x86-64 Linux with glibc, pip and curl. Downloaded files live under `.tools/test262/`. Only the verified wheel is installed into a temporary directory inside `build/`. The [compiler and corpus pins](../../.github/ci/pins.env) and [wheel hashes](../../.github/ci/requirements.txt) control cache reuse.

## How to read the manifest

One line is one path relative to the [pinned repository](https://github.com/tc39/test262/tree/3bdf15a6e251c469fea90cc613486b84272785a7). Records are sorted by path. Tests carry flags, features, ordered includes, locales, any negative expectation and all planned variants. Fixture records are dependency-only. The [runner](runner.py) follows the pinned [interpretation guide](https://github.com/tc39/test262/blob/3bdf15a6e251c469fea90cc613486b84272785a7/INTERPRETING.md).

* The original [.js census](../../research/baseline.md) counted 54,111 candidates. Discovery adds one extensionless file ending in `forofstatementjs` with valid test metadata and the `explicit-resource-management` feature. Keep it visible under its actual name. No claim about edition eligibility follows from discovery.
* The archive includes 314 fixtures, including JSON, binary and extensionless dependencies. The filename marker `_FIXTURE` takes precedence over the suffix. Fixtures never become standalone passes.
* Two module cases also carry `raw`. They run once with the module goal, unchanged source and no harness. Other raw inputs get one unchanged script variant. Ordinary scripts expand to two variants unless restricted by their flags.
* Discovery lists all 103,972 variants as pending. Its counters describe the inventory before either probe runs. The [parse summary](parse-baseline.json) and [execution summary](execute-baseline.json) each reconcile their own selection against that inventory. The selections overlap. Never add their totals.
* The manifest now reports `discovery only` instead of `no execution adapter` for each test. Restoring the original reason on all 54,112 rows reproduced the previous SHA-256, `152a93c469e272ced6f2cf7caa3a9d8b46e46e34bba6f324e0682bdbaf9b2922`. No paths, flags, features, dependencies or expectations changed.

## Parse-only checks

Run `scripts/test.sh` at the repository root. The [selection](lexical.py) lists exact paths and the allowed Test262 feature tags for each production. The [shard runner](parse_shard.py) verifies the inventory and archive digests and reads the original bytes directly from the archive. It accepts only standalone Script cases with ordinary, `onlyStrict`, `noStrict` or `raw` flags. It preserves line endings and metadata. Strict variants prepend `"use strict";\n`. Raw variants keep the original bytes.

The [Nitpick probe](parseprobe.npk) parses one source per process with the same source indexer and Script parser as the CLI. For each valid UTF-8 input it repeats the parse with the UTF-16 reader. Accepted inputs must agree on strictness, node, statement and binding counts, and every unit of raw and cooked text. Rejections must agree on category, message and the corresponding code-unit offset. Disagreement fails the probe. The second parse earns no additional corpus credit. The probe loads no harness and cannot execute the test. Its private output is one tab-separated record containing `npkjs-parse-v1`, `parse`, the outcome and two decimal byte offsets. The half-open span covers the input for `OK` (exit 0), or one Unicode scalar for `SyntaxError` (1) and `Unsupported` (4). Errors at EOF have an empty span. The [decoder](parse_adapter.py) checks the status, record, bounds and empty stderr. Unsupported syntax, timeouts, crashes, invalid UTF-8 and malformed results always fail a selected case.

An upstream negative must specify `parse` and `SyntaxError`. The expected byte location is a local regression check. Each negative in the selection names a source fragment, a replacement and a byte offset within the fragment. The runner locates the last occurrence, adjusts for the strict prefix and checks the exact span. It also parses a separate copy with the fragment repaired. That control must succeed. The original stays intact and the control earns no additional Test262 count.

### Edition 17 coverage by production

These are sampled productions in the [ECMA-262 edition 17 lexical grammar](https://262.ecma-international.org/17.0/#sec-ecmascript-language-lexical-grammar). Counts are variants per build. Feature tags narrow the allowed metadata for the named files. Untagged files still need explicit review.

| Clause | Sample | Allowed feature tags | Accepted | Syntax errors |
| --- | --- | --- | --- | --- |
| 12.2 | Whitespace and the Mongolian vowel separator | `u180e` | 2 | 2 |
| 12.3 | CR, LF, LS and PS in comments and strings | — | 2 | 8 |
| 12.4 | Comment termination | — | 4 | 2 |
| 12.5 | Initial hashbang and line boundaries | `hashbang` | 4 | 3 |
| 12.7 | Identifier starts, parts, escapes and reserved words | `numeric-separator-literal` | 6 | 10 |
| 12.8 | Punctuators and invalid escapes | — | 2 | 6 |
| 12.9.3 | Radix prefixes, separators, BigInts and strict leading zeros | `BigInt`, `numeric-separator-literal` | 12 | 20 |
| 12.9.4 | String delimiters, escapes and strict directives | — | 5 | 4 |
| 12.9.6 | Template substitutions, division and escapes | — | 6 | 6 |
| 12.10 | Semicolon insertion, `for` headers and `throw` | — | 6 | 6 |
| Total | 65 files | | 49 | 67 |

The [parse baseline](parse-baseline.json) reconciles 55 ordinary, 54 strict and 7 raw variants with 103,856 pending variants. The 314 fixtures are separate. All pending paths can be recovered by subtracting the selected paths from `build/test262.jsonl`. No variants are waived. Cases outside this small reviewed set need a production and goal review as support lands. For example, `test/language/expressions/template-literal/division-after-template-tail.js` also uses regular expressions, which await [milestone 07](../../roadmap/steps/07-patterns.md). Module cases await [09.07](../../roadmap/steps/09-modules.md). The [13.01 audit](../../roadmap/steps/13-quality.md) covers unmapped clauses, optional features and later proposals.

### Replaying the selection

After `scripts/test.sh` builds the probes and generates the manifest, rerun just the checks with

```sh
for mode in O0 O2; do
    PYTHONPATH="$PWD" python3 -B tests/test262/check_parse.py "build/$mode/parseprobe"
done
PYTHONPATH="$PWD" python3 -B tests/test262/parse_shard.py
diff -u tests/test262/parse-baseline.json build/test262-parse.json
```

Inspect `build/O0/test262-parse.jsonl` and `build/O2/test262-parse.jsonl` for the exact path, variant, expected and observed results, local control, elapsed nanoseconds and hashes. The seed is null because selection and repairs are deterministic. Each probe has a five-second deadline. The summary excludes timings and compiler output hashes. Its selection digest covers the ordered IDs, section, transformed inputs, expected outcomes, spans and repairs. A changed digest needs review even when counts match.

## Script execution

The [execution selection](execute_shard.py) starts with the seven [§12.5 cases](lexical.py) under `test/language/comments/hashbang/`. All seven specify `raw`. They run once per build with their original bytes, no strict prefix and no harness. Both runners check the same [manifest and archive](corpus.py) and use the same [variant and verdict rules](runner.py).

| Original case | Required observation |
| --- | --- |
| `not-empty.js` | Normal completion |
| `line-terminator-carriage-return.js`, `line-terminator-line-separator.js`, `line-terminator-paragraph-separator.js` | The line terminator ends the hashbang. The block completes normally. |
| `preceding-empty-statement.js`, `preceding-whitespace.js`, `preceding-hashbang.js` | Parse SyntaxError with no evaluated instructions |

This accounts for seven variants, including **four evaluated originals**. The remaining 103,965 are pending. The three separate controls use the same repairs as the parse check. Correcting the hashbang must let each script reach its guard and throw a primitive at runtime. Controls and synthetic scripts receive no credit. `use-strict.js` needs object literals in [05.04](../../roadmap/steps/05-objects.md). The pinned `assert.js` and `sta.js` still encounter unsupported operations. Keep them unmodified. Cases needing host hooks, modules or async execution await the relevant engine and host work.

The [adapter](execute_adapter.py) writes each input to a numbered file under `build/`. The original label travels separately. Each variant gets a fresh [native session](executeprobe.npk). The probe executes any harness files in order, then the case as a separate script using the same globals. It checks parsing independently before evaluation. Even an unexpectedly accepted parse-negative cannot execute. A syntax error in `eval` occurs at runtime. A harness failure cannot satisfy a negative case. The [synthetic cases](check_execute.py) exercise strict and ordinary scripts, includes, isolation after a throw, generated code, unsupported goals, work limits and malformed reports.

The host forces collection before guest allocations and verifies the heap between scripts. Each session has a 64 MiB guest heap and 1,000,000 work units. Each source is limited to 1 MiB. The adapter gives each process five seconds. A diagnostic from the host, an invalid record, a timeout, a trap or a failure to release all roots, guest cells and auxiliary allocations invalidates the process results.

### Replaying execution

Run `scripts/test.sh` first. To repeat the execution stage with the existing probes and manifest, run the following at the repository root.

```sh
for mode in O0 O2; do
    PYTHONPATH="$PWD" python3 -B tests/test262/check_execute.py "build/$mode/executeprobe"
done
PYTHONPATH="$PWD" python3 -B tests/test262/execute_shard.py
diff -u tests/test262/execute-baseline.json build/test262-execute.json
```

Inspect `build/O0/test262-execute.jsonl` and `build/O2/test262-execute.jsonl` for each original and its optional control. The records include input and probe hashes, engine and corpus revisions, byte counts, elapsed nanoseconds, phase, exception category, input index and instruction count. The selection digest covers paths, variants, sections, expected outcomes and input hashes including the controls. Changes require review. Both builds must agree on the observations, including instruction counts.

### Optional object and function probe

After `scripts/test.sh`, run `PYTHONPATH="$PWD" python3 -B tests/test262/object_probe.py`. The [probe](object_probe.py) uses the pinned inventory, unmodified helpers and the Script adapter. It compares both builds for each variant and writes `build/O0/object-probe.jsonl` and `build/O2/object-probe.jsonl`. Match a harness index to the zero-based `harness` list in the record. A helper that throws is an infrastructure verdict. A failed probe process or a difference between builds stops the comparison.

These [14,343 observations per build](../../roadmap/verification.md#destructuring-patterns-slice-2--closes-0508) include all 263 files under `test/language/arguments-object/` and the complete `call` (49 files), `apply` (48 files) and `bind` (100 files) directories under `test/built-ins/Function/prototype/`. The first five Object directories cover `is` (21 files), `hasOwn` (62), `prototype/hasOwnProperty` (63), `prototype/propertyIsEnumerable` (16) and `prototype/isPrototypeOf` (10). The probe also includes all files under `Object/getPrototypeOf` (39), `Object/create` (320), `Reflect/getPrototypeOf` (10), `Object/setPrototypeOf` (12), `Reflect/setPrototypeOf` (14), `Object/getOwnPropertyDescriptor` (310), `Object/getOwnPropertyDescriptors` (18), `Reflect/getOwnPropertyDescriptor` (13), `Object/defineProperty` (1,131), `Object/defineProperties` (632), `Reflect/defineProperty` (12), `Reflect/get` (11), `Reflect/set` (18), `Reflect/has` (10) and `Reflect/deleteProperty` (11), plus the three direct tests of `Reflect`.

The enumeration and assignment selection covers `Reflect/ownKeys` (13), `Object/getOwnPropertyNames` (45), `Object/getOwnPropertySymbols` (12), `Object/keys` (59), `Object/values` (20), `Object/entries` (21) and `Object/assign` (38).

The Object prototype selection also includes `toLocaleString` (12 files), `__proto__` (15), `__defineGetter__` and `__defineSetter__` (11 each), and `__lookupGetter__` and `__lookupSetter__` (16 each).

The integrity selection covers `Object/freeze` (53 files), `Object/isExtensible` (38), `Object/isFrozen` (59), `Object/isSealed` (33), `Object/preventExtensions` (40), `Object/seal` (94), `Reflect/isExtensible` (8) and `Reflect/preventExtensions` (10). The call, construction and iteration selection adds `Reflect/apply` (9 files), `Reflect/construct` (10), `language/expressions/call/spread-*.js` (41), `language/expressions/new/spread-*.js` (41), `language/statements/for-of/*.js` (183) and `language/statements/for-in/*.js` (86). The iterator methods add `Object/fromEntries` (25 files) and `Object/groupBy` (18). The destructuring selection adds `language/destructuring/binding/` (19), `language/statements/{let,const,variable,try,for-in,for-of,for,function}/dstr/` (93, 93, 97, 93, 33, 569, 285 and 186 files), and `language/expressions/{function,arrow-function,assignment,object}/dstr/` (186, 231, 368 and 561 files). These observations are unscored. They do not change the execution selection or its baseline.

## Milestone 02 reproduction

The [pins](../../.github/ci/pins.env) record the digests for Nitpick `2ab8d2c4`, LLVM 20.1.8, Unicode 18.0.0 and Test262 `3bdf15a6`. The [wheel hashes](../../.github/ci/requirements.txt) cover the metadata reader. With verified caches present, `scripts/test.sh` regenerated the identifier tables, manifest and parser summary offline. Both builds matched all selected cases and all 67 controls, with zero failures. The [source limits](../../src/contracts.npk) are 1 MiB and 128 levels of nesting for statements and expressions separately.

In each mode `npkjs -p '2 + 3 * 4'` produced 14, `npkjs examples/first.js` printed 14, −10 and 42 on separate lines, and `npkjs --check examples/first.js` returned silently. The [CLI suite](../cli/check.py) exercises the current grammar including semicolon insertion. The optional `python3 tests/cli/differential.py` comparison passed with Node.js v22.22.1. See the [handoff](../../roadmap/STATUS.md) for the per-step checks.

## Updating pins

Review the upstream guide and changes to features, flags, supported Python wheels and licenses. Update the pins, run `scripts/test262.sh` and inspect its diff. Reconcile every added and removed path with the previous manifest, including fixtures and nonstandard suffixes. Review any change to variant expansion or expected phases. Rerun both selections against the updated inventory and review selected source changes, locations, phases, outcomes and controls. Commit new baselines only after accounting for the differences. Never derive the expected digest during a normal CI run.
