# Verification and release policy

## Today's gates

Run `scripts/test.sh` from a clean checkout. It checks the roadmap and [Test262 inventory](../tests/test262/README.md), then runs the byte seed, Nitpick core tests, generated arithmetic and CLI fixtures at both optimization levels. A separate [lexical selection](../tests/test262/README.md#parse-only-checks) compares parser observations, repaired controls and reconciled variant counts in both builds. Parse checks alone give no execution credit. The [execution selection](../tests/test262/README.md#script-execution) checks actual Script completions, parse negatives and separate controls under forced collection. The optional `python3 tests/cli/differential.py` uses a local Node.js as a second opinion. To exercise all downloads locally without installing packages, use `NPKJS_CI_SKIP_APT=1 .github/ci/setup-tools.sh` first. The default local toolchain script only bootstraps Nitpick. Local LLVM must already be present. Delete only the affected ignored cache under `.tools/` after diagnosing a mismatch. Changing a pin requires rebuilding cold, confirming provenance and comparing results with the old pin.

[The core binary](../tests/unit/core.npk) without arguments runs all checks in one process. The [gate](../scripts/test.sh) gives each group ten seconds. Run `build/O0/core base < build/identifier-flags.bin` for the base checks and `build/O0/core objects` for object and realm fixtures. The `core` selector still runs both together. CI runs `base` in four invocations. `scripts` covers dynamic compilation, sessions and exception handling. `execution` checks functions, calls and control flow. `data` covers values, budgets and heap operations. `syntax` consumes the identifier flags and checks the parser and bytecode, including the expected output `5`. The gate runs `objects-0` through `objects-7` separately. Group zero includes all fixed object fixtures. Each group measures the successful realm and accessor runs before testing every allocation index and work allowance whose remainder modulo eight matches that group. The combined `objects` selector runs every cutoff.

Run `build/O0/core sweep-0` through `sweep-2047` separately for the [source refusal sweeps](../tests/unit/eval_source.npk), then repeat at O2. Group the fixtures by source byte length modulo 16. Each fixture runs in 128 shards, each of which measures the successful execution in both collection modes. For a work allowance, allocation index or code limit `i`, the unique shard is `16 * (i % 128) + (length % 16)`. This interleaves expensive late cutoffs and halves the number of repeated measurements compared with the previous 256 measurements per fixture. Require silent success from the object fixtures and each sweep, and `5` from the base checks. An unknown selector must exit 2.

[Builds](../scripts/build.sh) check the LLVM IR emitted by Nitpick and the output of `opt` before lowering. The [flag check](../scripts/check-fp.awk) rejects [LLVM fast-math flags](https://releases.llvm.org/20.1.0/docs/LangRef.html#fast-math-flags) and function attributes that relax floating-point behavior. It targets the textual form emitted by the pinned tools. Run `bash tests/unit/check-fp.sh` to exercise the policy. For a failing build, inspect the reported IR line and compare it with the unoptimized file.

The [core tests](../tests/unit/values.npk) exercise the value tags and Number edge cases on CI. For an independent comparison, `python3 tests/cli/differential.py` also sends the [Number probe](../tests/unit/numberprobe.npk) all 576 pairs of 24 boundary values and 2,048 random bit pairs with seed 6554369. It compares negation, reciprocal, addition, subtraction, multiplication, division and remainder with Node.js. Each non-NaN result must have identical bits. NaN payloads may differ. The three predicates cover SameValue, SameValueZero and the common Number comparison for strict and abstract equality. The test reports the mode, seed, input words and both result rows on mismatch.

The [conversion tests](../tests/unit/conversion.npk) cover halfway rounding, overflow, subnormals, both decimal formatting switches and radix examples. On CI the [arithmetic suite](../tests/cli/arithmetic.py) uses seed 5132363 and CPython as an independent reference. It compares both text and the bits recovered from the text. Exact rational midpoints with tiny perturbations exercise the discarded digits. The [CLI suite](../tests/cli/check.py) also checks conversions that fill the 1 MiB source budget.

The optional differential run checks decimal printing and readback in the Number probe, including conversion of −0 to `"0"`. It rotates bases 2 through 36 across pairs. For finite nonzero nondecimal values, a Python `Fraction` model tries both neighbouring digit sequences at each precision and rounds the resulting ratios back to binary64. Separate shell cases compare with Node.js at every representable power of two and its neighbours, plus random bit patterns and decimal literals of up to 1,080 digits using seed `0x30502`.

The [heap fixtures](../tests/unit/heap.npk) run in the existing Nitpick core suite. They exercise table and root growth, stale and mistyped references, generation retirement, nested scopes and deferred cleanup on a Nitpick error. Budget tests cover the initial footprint, capacity retained after release, a one-byte shortfall and reservations through the largest signed 64-bit total. The large reservations simulate payload charges without requesting that much memory from the host. The [handoff](STATUS.md) records three independent mutations and their failure codes.

The [guest string tests](../tests/unit/guest_strings.npk) separate indexing from iteration, slice and rejoin a surrogate pair, force intern collisions and rehashing, release all atoms, drop the parser before pool verification and reject a recycled constant. Tight budgets cover both lowering and VM failures. [CLI tests](../tests/cli/check.py) compare every UTF-16 code unit in order with Python's UTF-16LE decoder using replacement, then check a 1 MiB program. The optional Node.js run uses seed 207 for literal generation. Compare the complete output byte stream for 2,416 executions because a string can contain its own line breaks.

The [collector fixtures](../tests/unit/collection.npk) compare the survivors of all 512 three-vertex directed graphs under all eight root sets with an independent two-hop calculation. They reuse the same three slots throughout. A larger graph checks depth, width, cycles, a second sweep and final root release. Separate checks drop the parser before collection, exercise all root sources, collect at a full byte budget, invalidate handles and corrupt heap metadata. The CLI joins 8,700 strings while a computed prefix remains on the stack and a suffix is reachable only through the constant pool.

The [allocation tests](../tests/unit/allocation.npk) compare delayed and forced collection, both on success and with each of eight guest reservations refused. They check the completion, diagnostic offset, roots, heap invariants, post-sweep retained bytes and reuse after failure. Separate cases cover one-byte budget boundaries, a full slot table during execution, callback error unwinding, a stale pool entry and replacement of owned fields. These tests run in the existing core suite.

The core [Symbol fixtures](../tests/unit/symbols.npk) switch between two realm root tables with a collection in between. They check all 13 well-known identities, local and registered Symbols, private names, implicit conversion errors and explicit conversion with NUL and unpaired surrogates. The empty key and a single NUL have the same hash. Register both, then retrieve one from an equal string in a different cell. Insert 1,025 keys, check the 4,096 buckets and repeat the lookups in reverse without guest allocation. The first insertion must succeed at its exact combined budget and leave the registry untouched one byte below it. Corrupt a stored hash and a description generation independently to check the verifier and mark rollback.

The [BigInt tests](../tests/unit/bigints.npk) cover both input grammars, signed quotient and remainder, negative shifts, sign extension, partial widths, mixed numeric types and error outcomes. They round-trip a 4,098-bit integer through decimal, print `2 ** 1000000` in hex and check refusal of expensive dense work before allocation. For `3 ** 45`, reserve three result limbs and three scratch limbs. The exact budget succeeds and releases the scratch charge. One byte less must fail without losing either operand. Force collection during root growth, inject refusals, then retry and verify the heap.

For a larger independent comparison, run `python3 -B tests/unit/bigint_model.py` from the root. The [model](../tests/unit/bigint_model.py) divides absolute values and restores signs, computes remainders from the quotient and truncates widths modulo powers of two. Seed 776 generates 15,667 cases per build including a 5,001-bit shift count. The [Nitpick probe](../tests/unit/bigprobe.npk) invokes the primitives directly, forces collection during operations, verifies the heap and checks reclamation after each case. A short input must fail. These observations give no Test262 execution credit.

The [primitive conversion fixtures](../tests/unit/coercions.npk) check the 255 halfway values in ToUint8Clamp, signed zero, non-finite inputs, wrapping and index bounds. They distinguish ordinary array indices from canonical numeric spellings and check that Symbol keys survive conversion. Simulated object calls force collection while a receiver is pinned, change the VM root table on return, reject out-of-order and repeated completions, and check cleanup on guest errors and budget refusals.

Run `python3 -B tests/unit/coercion_model.py` to compare the [conversion probe](../tests/unit/coerceprobe.npk) with a local Node.js. Seed 777 covers 3,540 length-prefixed UTF-16 inputs, including both neighbours of every byte midpoint, signed prefixes, code units with ASCII low bytes, lone surrogates and a rounding decision more than 2,000 places past the decimal point. Compare signed zero explicitly. Each row checks canonical numeric index, Number, seven typed-array conversions, integer truncation, length, index and both 64-bit BigInt conversions. The [driver](../tests/unit/coercion_model.py) rejects differences in status, row count or output and checks that incomplete input records fail.

The [operator fixtures](../tests/unit/operators.npk) distinguish strict NaN comparison, SameValue and SameValueZero, check symbol and object identity, and refuse stale or incomplete constants and malformed instructions. Run a Unicode join around a computed BigInt and a BigInt-to-String comparison under both normal and forced collection. Refuse each of 18 reservations in turn. Require the source byte offset, empty completion, balanced roots and a valid heap. Also fail display, then successfully reuse the verified chunk. The [CLI suite](../tests/cli/check.py) checks that operator exceptions preserve earlier effects and prevent later ones.

The [environment fixtures](../tests/unit/environments.npk) walk real parsed layouts and exercise reads, initialization and assignment through the record API. Check both ordinary and `typeof` access before initialization, including the distinct missing-name case. Keep strings alive through nested entry under forced collection and reclaim them on pop or overwrite. Refuse each body reservation and work charge separately and retry on the same heap. The optional [syntax comparison](../tests/cli/differential.py) checks 360 strict declaration combinations against Node.js, covering script, function, parameter, block, switch and loop boundaries.

The [reference tests](../tests/unit/references.npk) discard the parse arena and verify the chunk, corrupt its scope, slot and target information and execute it repeatedly. They check that `x += (x=5, n++, 8)` resolves the outer target exactly once. Duplicating the `resolve_binding` call for `Op.Target` must fail with exit 32 even if the answer is unchanged. In both collection modes, refuse each of eight VM reservations and try all work budgets from 0 through 39 on a nested BigInt update. Require a clean stack and a successful retry with the same chunk after each refusal.

The [CLI cases](../tests/cli/references.py) check hoisting, shadowing, assignment order, numeric update results, strict and constant writes, exact error columns and the [balance demo](../examples/bindings.js). Run `python3 -B tests/cli/differential.py` after the suite for 401 focused cases and 700 generated nested expressions per build (seed 402). Each program gets a fresh Node.js Script context. Compare ordered output and either the final completion or the thrown error class against npkjs with collection forced before each guest reservation.

The [branch fixtures](../tests/unit/branches.npk) match source spans and actual successors to static stack maps. They reject out-of-range destinations, jumps across initialization and joins that disagree on value depth or reference identity. A legal backedge exhausts nine work units exactly. Check trace truncation, skipped references, all five refused VM allocations and successful retry under forced collection. The [shell tests](../tests/cli/branches.py) cover 10,000 logical operators, nested conditionals and each cutoff in `true ? 1 : 2`. In disposable copies, force `And` to evaluate the right operand and then separately accept different target chains at an equal-height join. Expect exits 52 and 64 respectively.

The [Node comparison](../tests/cli/differential.py) includes 780 cases for observable branch order, conditional results, constant stores and errors plus 500 nested expressions generated with seed 403. Run each case with forced collection in both builds.

The [power cases](../tests/cli/arithmetic.py) compare all 2,101 integer exponents from −1,076 through 1,024 on base two, 8,188 integer powers including exact halfway products, six roots and 1,024 generated powers with seed `0x310`. Use exact integer or rational arithmetic for the first two sets and 100-digit Decimal arithmetic on exact binary64 inputs for the others. Check the printed decimal and the recovered bits in both builds.

The [control flow tests](../tests/unit/flow.npk) check backedge counts, completion slots, switch and loop scopes, and rejection of jumps into siblings or across initializers. A labelled loop with a switch runs under every work limit from 0 to 129 in both collection modes. Refuse each of its 15 VM reservations under forced collection. Retry the same chunk after every refusal. In a disposable copy, sending a `for` continue to the condition instead of its update changes four iterations to five and must exit 73.

The [shell fixtures](../tests/cli/control.py) check labelled loops, a middle default, TDZ errors, empty and abrupt results and bounded endless loops. Compare the [Mandelbrot program](../examples/mandelbrot.js) to the [Node.js output](../tests/cli/mandelbrot.txt) in ordinary and forced collection modes. To reproduce the picture independently, run `node examples/mandelbrot.js > build/mandelbrot.txt` and `cmp tests/cli/mandelbrot.txt build/mandelbrot.txt`. The Node.js comparisons include 755 statement cases and another 500 nested loops and switches with seed 404.

The [capture tests](../tests/unit/captures.npk) check private recursive names, parameter shadowing, captures of later declarations and lookup through an intervening function. They also check that iteration over an outer expression skips all child bodies. A loop variable appears in a switch discriminant and a separate lexical of the same spelling appears in the case probe. In a disposable copy, make `note_capture` skip owners of kind `RecordKind.Block`. The scope test must exit 160 in both builds. The private-name assignment test uses an object in the record API under forced collection.

The [managed closure tests](../tests/unit/closures.npk) call the record API on parsed layouts. They check a read through a different activation of the same layout, a saved assignment target across a nested call, sibling updates, independent factory calls, grandchild access, private-name cycles and captured `const` writes. In both ordinary and forced collection modes, refuse each of 16 reservations, try all work limits from 0 through 16 and retry on the same heap. Verify reclamation of the recursive cycle. The three-cell context test checks the exact heap boundary and one byte on either side.

The loop test stores three closures and reads 0, 1 and 2 for the captured `let` and 3 for the shared `var`. Refuse each of the three reservations for a two-cell iteration copy. The previous values must remain readable. In a disposable copy change the final `set_binding_slot` in `next_iteration` to store `prior` instead of `fresh.value`. The first saved closure then sees the final value and the core test must exit 40 at both optimization levels. Run `python3 -B tests/cli/check.py` with each modified shell. In the loop with two saved `read` functions, `b()*10+a()` returns 22 and fails the expected result of 1.

The [function grammar tests](../tests/cli/functions.py) exercise lexical goals, nested strictness, depth cutoffs, 4,096 sibling functions and located refusals. The optional Node.js comparison covers 1,040 function expressions in script contexts, including escaped identifiers, duplicate parameters and early errors. Those comparisons check syntax only.

The [call fixtures](../tests/unit/calls.npk) corrupt entries, parameter counts, declaration targets, visible cells, call arity, cross-body jumps and a return in an uncalled function. The trace for recursive compound assignments must match the verified frame-local heights. For a factory returning a closure over two block functions, refuse each of 30 reservations and try work budgets 0–120 in both collection modes. Every failure must unwind the stack, permit a clean sweep and allow the same chunk to run again. The [CLI tests](../tests/cli/functions.py) check the result 41 at 2,972 bytes with forced collection and a located refusal one byte below it. They also exercise the 256-call boundary, 4,096 arguments and 1,024 consecutive calls.

The [parameter fixtures](../tests/unit/parameters.npk) corrupt copy sources, formal positions, binding order, skip destinations, default visibility and the transition into the body. A factory returns a closure that calls a function from an earlier default. The result 232 distinguishes the original parameter, a body variable and a later default. Try work allowances 0–64 and refuse each of 20 allocations under both collection modes. Require a clean heap and a successful retry on the same chunk after each refusal.

The [CLI cases](../tests/cli/parameters.py) cover a list of 2,048 defaults, nested initializers at the parser depth limit, strict directives, argument evaluation order and escaping closures. Recursive defaults can reach 256 calls and fail at 257 before any function body starts. A 4 KiB guest heap must support 1,000 factory calls with pressure retries and also with forced collection. In a disposable copy replace `r.value` with `UNDEFINED` in the `copy_from` write in `instantiate`. The check for `function f(a=2,b=++a){var a;return a*10+b} f()` must fail with NaN in place of 33. The [optional comparison](../tests/cli/differential.py) checks 480 default parameter syntax cases and 1,000 execution cases, including 400 generated programs with seed 406.

The [rest fixtures](../tests/unit/rest.npk) reject inconsistent positions, malformed access widths and an operand pop through an element target. With no external roots, build a nested array, store a self-reference at index 4,294,967,294 and refuse a truncation. Verify unchanged storage and a successful retry. Execute a default closure over a later rest binding with work budgets 0–75 and each of 18 refused reservations in both collection modes. The closure must return the same array after a nested call updates an element.

The [CLI suite](../tests/cli/rest.py) covers 4,096 actuals, sparse writes, logical assignment, invalid lengths and 1,000 cycles of arrays and closures within 4 KiB. Run `node examples/median.js` for an independent check of both medians. In a disposable copy of [`parameter_value`](../src/vm/environment.npk), change `values[slot...stop]` to `values[first...stop]`. Both builds must fail the first rest case with 3 instead of 2. The [Node.js comparison](../tests/cli/differential.py) checks 512 rest signatures and 1,000 executions, including 500 generated sequences of operations through aliases with seed 4062. A further 384 nested assignments with seed 43 exercise short circuits and receiver replacement across calls.

The [arguments fixtures](../tests/unit/arguments.npk) check metadata before dispatch and collect an escaped arguments object with no other roots. Both single-argument fixtures retain the object and the original values function. The mapped object also keeps one cell and the called closure. Its unmapped counterpart keeps the shared thrower, its two property keys and its empty name. Refuse a `length` edit, retry and reclaim a cycle. Sweep work budgets 0–57 in both collection modes. Refuse each of 14 allocations in a mapped callback and each of 17 in a default with a body `var arguments`. Run the same chunk again after every refusal. The core runner labels these failures `arguments fixture failed` and uses fixture-local exit codes.

The [CLI checks](../tests/cli/arguments.py) include 512 shared cells, 4,096 repeated formals and 1,000 escaped callbacks in 4 KiB. In a disposable copy remove `!l.strict &&` from [`mapped_arguments`](../src/resolve/layout.npk). The second arguments case, run on its own, must then fail on both builds with 7 instead of 1. The [Node.js comparison](../tests/cli/differential.py) checks 1,177 cases per build, including 400 sequences of updates through escaped references with seed 4063.

The [receiver fixture](../tests/unit/receivers.npk) swaps in instructions with the same stack effect but no matching method reference. Verification must fail before execution. A branch inside two nested method calls on the right side of a compound assignment must report three pending references. The fixture also drops the last local reference to the receiver while evaluating arguments and calls another method during default initialization. Run with work budgets 0–75 and refuse each of 14 allocations separately. Retry on the same heap in both collection modes. Check cleanup, a fresh global receiver on the next execution and rejection of duplicate `GlobalThis` slots.

The [CLI cases](../tests/cli/receivers.py) cover plain, grouped and detached calls, writable `globalThis`, error timing, 256 nested invocations and 1,000 calls in a 4 KiB heap. In a disposable copy of [the interpreter](../src/vm/run.npk), change `frame.destination < frame.callee` to `frame.destination < 0i64`. The grouped call in the third case must produce `false` instead of `true` on both builds. The [Node.js comparison](../tests/cli/differential.py) checks effects, completions and errors for 2,088 cases per build under forced collection, including 400 nested calls with alternating bases using seed 4064.

The [arrow fixture](../tests/unit/arrows.npk) checks that closures in a default and in a method body share the same receiver. Substitute the script receiver or a dynamic `This` read and require rejection before dispatch. Run an escaping nested arrow at work budgets 0–62 and refuse each of its 22 allocations under both collection modes. Reuse the chunk after each failure. The [CLI cases](../tests/cli/arrows.py) check line breaks before `=>`, 2,048 defaults, depth boundaries, shadowing and 1,000 escaping closures at [the exact heap boundary](#arguments-iterator). Compare `node examples/pipeline.js` with the [demo](../examples/pipeline.js) under `--gc-stress`.

Repeat the strict aliasing fault above. The arrow returned by `function f(x){'use strict';return ()=>{arguments[0]=7;return x}} f(1)()` must expose the fault by returning 7 instead of 1 in both builds. Run `python3 -B tests/cli/differential.py` to compare 1,136 syntax cases and 1,920 arrow executions per build with Node.js. The executions use forced collection and vary receivers, strictness, shadowing and parameter lists.

The [exception fixture](../tests/unit/exceptions.npk) corrupts protected ranges, skip branches, handler entries and throw heights in an uncalled function. Verify rejection before guest work. Keep one caught error rooted, check its original location and message charge after collection, then release it. For a closure thrown through a default, sweep work budgets 0–72 and refuse each of 25 allocations. For a generated error interrupting a compound assignment, sweep 0–62 and refuse each of 17 allocations. Retry each failure on the same heap with both collection modes.

The [CLI cases](../tests/cli/exceptions.py) exercise 128 nested handlers, 256 frames, 1,000 thrown closures and 1,000 generated errors in separate 2,560-byte runs. Under forced collection `try{missing}catch(e){e}` needs 439 bytes including the script frame. One byte less stops at catch entry. In a disposable copy of [the interpreter](../src/vm/run.npk), initialize the catch name from `vm.operands[base]` instead of `vm.operands[base + 1i64]`. The first case must fail with NaN instead of 8 on both builds. Compare the [order demo](../examples/orders.js) with `node examples/orders.js`. The [optional differential suite](../tests/cli/differential.py) compares 1,312 exception cases per build, including 500 nested calls with seed 407.

The [finalizer fixture](../tests/unit/finalizers.npk) corrupts cleanup endpoints, skips and `Resume` in an uncalled function. Check that a labelled break traces three edges through two cleanups to its destination. The map at each landing must show a single result and no saved references. In both collection modes, retry after every refused reservation and work cutoff on the same heap.

| Pending completion | Work allowances | Allocation requests refused in turn |
| --- | --- | --- |
| Closure returned while cleanup mutates its cell | 0–41 | 15 |
| Runtime error during compound assignment | 0–54 | 15 |
| Labelled continue across two cleanups | 0–91 | 13 |

The [CLI cases](../tests/cli/finalizers.py) cover 128 simultaneous cleanups, 256 nested calls, and two 2,560-byte runs with 1,000 returned closures or 1,000 errors. Compare the [checkout demo](../examples/checkout.js) with `node examples/checkout.js`. For the 04.07 fault, edit a disposable copy of [dispatch](../src/vm/run.npk). When `Throw` sees a pending return, replace the thrown value with the saved operand just below `base` and dispatch a return. The first finalizer case must fail with 1 in place of 2 on both builds.

To exercise the combined stack bound independently of call depth, generate `function h(x){return x} function f(n){if(n)return h(` followed by 5,000 copies of `1,` and then `f(n-1));return 0}f(207)`. The suspended calls retain all the earlier arguments. Run with `--stats -p` and check for 1 and a clean final collection. Changing the final argument from 207 to 210 must give `LimitError: stack limit exceeded` and exit 6. This large case is an optional local stress test.

`python3 -B tests/cli/differential.py` compares 1,020 call completions, logs and error classes against Node.js under forced collection, including 640 generated callback sequences with seed 405. A separate shell fixture checks the seven moves printed by [Hanoi](../examples/hanoi.js). Run `node examples/hanoi.js` for the independent result. For a restricted global function declaration, the CLI fixture expects the `TypeError` specified by [GlobalDeclarationInstantiation](https://262.ecma-international.org/17.0/#sec-globaldeclarationinstantiation). Node.js v22.22.1 in a fresh VM context reports `SyntaxError` for `function undefined(){}`. Keep this disagreement explicit and separate from the differential cases.

The optional [differential suite](../tests/cli/differential.py) compares results with Node.js for 5,000 primitive pairs and predicates, 2,304 comparisons near rounded integers, 3,072 Number bitwise expressions, 1,664 BigInt operations and joins, 159 special powers and 19 guest exceptions. For six square roots and reciprocal square roots, compare npkjs exactly to the nearest result and report any Node difference. Node.js v22.22.1 gives a value one unit in the last place below the nearest result for both `2 ** -0.5` and `0.5 ** -0.5`. [ECMA-262 permits approximation](https://262.ecma-international.org/17.0/#sec-numeric-types-number-exponentiate) for these finite powers.

The suite runs [scripts/unicode.sh](../scripts/unicode.sh) to check the [generated identifier tables](../src/source/identifier_data.npk). The script verifies [DerivedCoreProperties.txt](https://www.unicode.org/Public/18.0.0/ucd/DerivedCoreProperties.txt) against the [pin](../.github/ci/pins.env) on every run. Once cached in `.tools/unicode/`, the data can be used offline. Run `scripts/unicode.sh --write` to regenerate, then review the diff and [license](../src/source/UNICODE-LICENSE.txt). The [generator](../scripts/identifiers.py) merges adjacent intervals for Nitpick. It also expands the original ranges into a flat reference map with the ECMAScript additions. To replay the core checks after a build, run `build/O0/core < build/identifier-flags.bin` and repeat for O2. A mismatch reports the first decimal code point.

The [workflow](../.github/workflows/ci.yml) runs on hosted Ubuntu for every PR and push to main. Checkout persists no credentials. Cache keys include the compiler and setup files. Downloads and restored tool outputs are verified. Keep hosted checks deterministic and within the 30-minute limit. Split oversized suites into explicit shards with a final required `gates` aggregate that fails on absent, failed or cancelled shards. No timing, sibling checkouts, local analysis tools or external services are assumed on PRs.

For every new CI stage prove the assertion can fail. Plant one behavior-changing error on a disposable branch built on the candidate. Open a draft against that branch's clean base. Confirm the intended stage failed for the intended reason on GitHub. Record the URL, offending edit and assertion in the real PR. Close without merge and delete the proof branch. Do not accept build failures as proof of semantic checks. A new case in an existing stage can use a local mutation and a retained regression fixture.

### Execution traces

The existing CLI suite runs [trace checks](../tests/cli/tracing.py) and a [tree evaluator](../tests/cli/trace_model.py) on both builds. No external JS runtime is required. Run `scripts/test.sh` at the repository root. For just the model, run `python3 -B tests/cli/trace_model.py build/O0/npkjs` and repeat for O2. Adding a decimal seed runs one program.

Seeds 411000 through 412199 yield 1,200 distinct programs. The generator uses Boolean, null, undefined and small integer leaves, short circuits, comparisons, conditional and comma expressions, if/else, switches, loops with an unconditional break, throws, catches and finalizers. The evaluator operates directly on these trees. A separate printer supplies source to the shell. Compare completion kind, printed result or thrown value, the ordered branch and handler decisions, successor PCs and totals under forced collection. The corpus gives 894 normal completions, 306 throws, 8,096 completed branches and 563 handler entries per build. An independent local check with Node.js v22.22.1 agreed on all 1,200 results and throws.

A mismatch saves the seed, source, expected completion, events, error and invocation in `build/trace-failure-<mode>-<seed>.json`. In a disposable copy, after `pc = ins.operand` in [dispatch](../src/vm/run.npk), advance `pc` by one when `op == Op.Jump` and the destination opcode is `Op.Neg`. With seed 411000 the program `-(true?1:2);` still has a valid result stack. Both faulty builds produced 1 instead of −1 and wrote the reproducer. Discard the copy.

Check the [ticket demo](../examples/tickets.js) with and without tracing in both collection modes. It prints ticket 42 and four closed requests, returns 42 and leaves zero live cells after collection. Within each collection mode require the same seven statistics with tracing on and off. Across modes require identical traces with 187 instructions, 20 branches and five handler entries. For a transfer through two finalizers compare every prefix, including a zero-step budget, with the full run. At the CLI maximum, run `--trace 65536 --stats --work-limit 65536 -p 'while(true);'`. Raising the work limit by one must change `truncated` from false to true with exactly 65,536 retained steps in both runs. Both exit 6.

### Diagnostic stacks

The [native fixture](../tests/unit/diagnostic_tests.npk) rejects out-of-range names, mismatched function kinds and invalid traces before allocation. Confirm that a broken message charge fails heap verification. Run a generated error through a closure in cleanup, then rethrow it, sweep the object and release the chunk. Check all three locations in the surviving diagnostic. Retry on the same heap after each of 18 allocation refusals and run with work allowances 0–42 in both collection modes.

The [CLI cases](../tests/cli/diagnostics.py) compare exact JSON bytes at both optimization levels, including CRLF, U+2028, astral columns, escaped identifiers, invalid filename bytes, normal and overriding finalizers, earlier stdout, and stats order. A script plus 15 calls fits. One more call sets `truncated`. Check the deepest permitted recursion too. A host refusal during thrown-value display must leave no guest frames. The [driver tests](../tests/cli/check.py) send diagnostics to `/dev/full` and require exit 3.

Run `python3 -B tests/cli/trace_matrix.py` after `scripts/test.sh` for an optional [cross-build comparison](../tests/cli/trace_matrix.py). It generates 2,940 call chains with distinct names, CRLF separators and an astral character on each function line. There are 420 chains apiece for plain calls, `Function.prototype.call`, `Function.prototype.apply`, bound functions, `new`, `Reflect.apply` and `Reflect.construct`. The Reflect construction chains use a distinct new target at each retained frame. For strict calls that replace a frame they use `Reflect.apply`. The generator computes offsets and columns while assembling each source. For 1,176 chains the generator selects all or alternating function callers for strict tail calls. Omit replaced frames before applying the 16-frame limit. It checks the entire diagnostic against those locations and requires zero live cells after collection for every build and collection mode.

The native conversion test exercises an abrupt `Conversion.String` request. The [diagnostic tests](../tests/cli/diagnostics.py) install a function called `toString` at array index zero and as a named method on an ordinary object. Calling it explicitly must print 91 and throw 92. Throwing the container must produce `[Array]` or `[Object]` with no stdout. For the 04.08 fault in a disposable copy, change [dispatch](../src/vm/run.npk) immediately before the `Throw` case to replace a thrown array with its first element and execute `Call` with zero arguments. Require the unexpected 91 and the changed exception on both builds. The [accessor fixture](../tests/unit/accessors.npk) also installs a throwing `toString` getter. An explicit read throws 91. Reporting the object must still produce `[Object]` and a single script frame.

To repeat the 04.08 memory check, use `ulimit -v 65536` in a subshell for each build. Both runs must print the iteration count and report `liveAfterGC` of zero. Expect allocation retries in the longer run.

```sh
for mode in O0 O2; do
    (ulimit -v 65536 && timeout 30s "build/$mode/npkjs" --stats --heap-bytes 2560 -p \
        'let n=0;for(let i=0;i<100000;++i){try{try{missing}finally{++n}}catch{}}n') || exit 1
    (ulimit -v 65536 && timeout 30s "build/$mode/npkjs" --stats --gc-stress --heap-bytes 2560 -p \
        'let n=0;for(let i=0;i<10000;++i){try{try{missing}finally{++n}}catch{}}n') || exit 1
done
```

### Indexed object environments

The [native tests](../tests/unit/with_tests.npk) check that an array has a `values` member and that its initial unscopables mask hides it. They reject a corrupt parent link, plain block entry, a detached call opcode and a guest load of the hidden binding. The escaped arrow in `take` reads a captured variable while updating the captured array’s length twice. It returns 16 in 36 instructions with 13 resolutions and 64 execution work units. Exercise work allowances 0–65 and all 19 allocation requests in both collection modes. Each refusal must unwind completely and allow a retry against the same chunk and heap.

The [CLI cases](../tests/cli/with_scope.py) check all 16 initial array exclusions, mapped and unmapped arguments, fallback references, grouping and receivers, one-time base evaluation and jumps through nested records. A chain of 128 statements passes and 129 fails during parsing. Repeat the final 1,000-closure test under 64 MiB with 25,000 iterations. At both levels, `--stats --heap-bytes 4096` must show pressure retries. With `--gc-stress` there must be one collection per request. Both runs print 125000 and finish with zero live cells.

For the indexed portion of 04.09, in a disposable copy of [`with_member`](../src/vm/environment.npk) return true immediately after the property presence check. Run `python3 -B tests/cli/check.py` with each mutated binary. The `let at=6` case must now exit 4 at column 44 instead of returning 14. See also the [indirect eval fault](#eval-name-lookup). The [optional Node.js comparison](../tests/cli/differential.py) covers 1,040 cases with nested records and escaping arrows, 192 receiver and argument-order cases and 768 programs combining two to nine levels of scopes, calls and handlers with seed 40901.

### Cross-script calls

The [ownership fixture](../tests/unit/ownership.npk) runs in the existing core suite. On one 8 KiB heap, compile functions returning 17 and 29 with identical local body IDs. Entry through the second plan with the first closure must fail before a root reservation or record push. In a disposable copy, remove only `f.owner != q.owner` from [enter_closure](../src/vm/environment.npk). At both optimization levels the fixture must fail with exit 3. For a boundary check, start the disposable heap's `last_code` at 2,147,483,646. Register a script, refuse two further registrations with exit category 6, then run the first script successfully.

In a [program](../src/code/program.npk), run the exported closure from the other script and require 17. Exercise calls in both directions, default arguments, strict, sloppy and method receivers, implicit globals, string and BigInt pools, absent owners and registration after a failed compilation. Alternate scripts on a recursive call, cross eleven finalizers and check the source of every frame in the truncated trace.

The `rethrow` case compiles and runs both scripts on one budget. Exercise allowances 0–65 and all 29 allocation refusals in ordinary and forced collection modes. Successful dispatch reaches a guest `ReferenceError` in 27 instructions and 64 work units. After closing the program and collecting the heap, compare JSON for three frames in two files, including exact UTF-16 columns. A missing source must prevent rendering. Run `python3 -B tests/cli/trace_matrix.py` for the single-source CLI contract. The indirect-eval fault remains part of 04.09.

### Persistent script sessions

Run `scripts/test.sh`. The [session fixture](../tests/unit/sessions.npk) alternates two live heaps and collects between entries. Check isolation, escaped names, lexical conflicts, function replacement, reads before initialization, strict writes, captured arrays, source ownership across a throw and growth through 48 additional scripts. Reject a candidate that clears the declaration flag on a top-level lexical. Verify zero active records between entries and zero live cells after closing and collecting, including immediately after an uncaught exception or exhausted work budget.

Run `retry` in both collection modes. The plain second entry costs 69 work units and 21 guest reservations. The indirect eval case costs 172 work units and 24 reservations. Deny every smaller allowance and each allocation separately. Verify that the new global names appear together or remain absent, even if the outer script has started. Reset the meter and check that the earlier reader sees 1 before publication or 42 after it. Retry a refused declaration. A later lexical can shadow an eval-created property.

Exercise [per-entry compilation](engine.md#persistent-script-sessions) through old functions, aliases, nested eval, a locally supplied `eval` parameter, `with` and saved constructors. Alternate sessions and collect after failed parses, declaration conflicts and growth of the source and code tables. Check the [strict assignment](#eval-name-lookup) and [conflicting eval declaration](#eval-declarations) cases independently of Node.js. A strict unresolved target must throw after its right operand writes 41. A conflict at the end of the declaration list must leave the old global `y` intact.

Each of these changes in a disposable copy failed the [fixture](../tests/unit/sessions.npk) at both levels. Apply them separately and discard the copies.

* In `isolation` use `@a` in place of `@b` for the first `typeof sum` check. The second session observes the first one's function and returns code 3.
* In [dispatch](../src/vm/run.npk) change the test that selects `child.outer` to `goal.kind == SourceKind.Direct || globals != NIL`. Indirect eval and the constructor see the caller's 7 in place of the global 40. The sum changes from 87 to 21 and `compilation` returns 53.
* In [global_target](../src/vm/lookup.npk) pass `operands: NIL` when pinning a new global. The last call in `generated_scopes` relies on the operand stack to keep its callee alive through 64 new names. The fixture returns 70.

Run `python3 -B tests/cli/session_matrix.py` with a local Node.js supporting `vm.constants.DONT_CONTEXTIFY`. This avoids changes to global property attributes from a proxy. The [matrix](../tests/cli/session_matrix.py) builds the [native probe](../tests/unit/sessionprobe.npk) at both levels. For every sequence, create a fresh context in the reference and a fresh session in the probe. Run seven separate scripts, continuing after guest exceptions. Compare each number, undefined result or exception category. Check 81,340 observations per build across 640 ordinary sequences, 256 with generated reads, 320 with generated declarations or writes, 768 with data property assignments and updates, 128 with method calls, 1,008 with accessors, 256 with property presence and deletion, 576 with name deletion, 720 with optional chains, 256 with console changes, 128 with array length conversions, 96 with wrapper prototype edits, 240 with String wrappers, 512 with accessors on primitive receivers, 64 with Symbol registry and binding changes, 224 with conversion getters, 52 with well-known keys, 512 with tag getters, 512 with object data properties, 384 with literal methods and accessors, 384 with object spread, 512 with array literals, 512 with array properties, 512 with array descriptors, 512 with prototype changes, 512 with ordinary children of arrays, 512 with inherited array descriptors and 512 with array iterators. Compare 81,308 observations directly with Node.js v22.22.1 and check the [32 strict tag receivers](#object-tags) separately. Host errors and unexpected values fail the comparison.

### Guest source

The [native fixture](../tests/unit/guest_source.npk) exercises both collection modes. Run `scripts/test.sh`. Check a literal containing each lone surrogate boundary, then use the same unit in an invalid identifier. The three external bytes `ed a0 80` still fail UTF-8 validation. A template containing NUL, an astral pair and non-ASCII units with delimiter-like low bytes checks raw input and CRLF normalization. A quoted string at the 1 MiB source limit must round-trip all 65,536 unit values. Reject the same source with one extra space before charging for the copy.

In `generated`, a VM concatenation produces another script containing U+D800. Compile it, call its exported function from a third script and expect 42. In `mixed` the first frame of a guest error points at offset 24, line 2, column 8. Its file caller points at byte offset 22, line 2, column 9. Render after teardown. For `'one';'two'` charge 11 input units plus six cooked units. Exercise work budgets 0–18 and refuse each of the three allocations during registration. Each failure must leave both tables empty and allow a successful retry on the same heap.

For an additional local matrix, run `build/O0/parseprobe` and `build/O2/parseprobe` on `/*😀*/`, a line break, `let NAME='TEXT';`, the same line break and `NAME`. Use the product of eight names (`a`, `π`, `漢`, `𐐀`, `\u{10400}`, `\u0061`, `a` with U+0301, `a` with U+200C), five line endings (CR, LF, CRLF, LS, PS), eight contents (`a`, `😀`, NUL, `漢𐐀`, U+0127 followed by U+015C, `\uD800`, `\u{10ffff}`, `\x00`) and four suffixes (empty, `+`, `😀`, `;0b2`). Only the empty suffix accepts. The other three errors point to EOF, the emoji and the final digit respectively. Expect 1,280 cases per build.

The existing [Test262 probe](../tests/test262/parseprobe.npk) checks both readers for each selected script and each repaired control. Keep the [external baseline](../tests/test262/parse-baseline.json) unchanged. For a local fault, substitute U+FFFD for unpaired surrogates in the guest branch of [source_point](../src/source/view.npk). Both disposable builds must fail the first literal check with exit 2. Check the [indirect eval fault](#eval-name-lookup) separately.

### Compilation during execution

Run `scripts/test.sh`. The [native fixture](../tests/unit/active_compile.npk) exercises both collection modes. In `growth`, a function returns a computed BigInt through a finalizer. Each loop iteration has another BigInt and an assignment target live across a method call to the runner. The table grows from one script to 21. After collection, pass the returned closure into another entry and require 42. In a disposable copy replace both `operands: e.live.operands` entries in [lowering](../src/code/lower.npk) with `operands: NIL`. Require the active compilation fixture to exit 2 at both optimization levels.

The `retry` case starts its counters after the first registration. Execution takes 76 work units and 20 guest reservations on the pinned target. Sweep allowances 0–77 and refuse each reservation. After a refusal, verify that all frames unwound, only verified code remains and the same heap can run the entry again. The entry costs 6,079 retained bytes, including the decoded `run` declaration and the new identifier capacity. Both scripts together cost 10,170. Check both thresholds and the adjacent values around the second one. Repeated caught syntax errors must eventually exhaust a 12,288-byte allowance while leaving just the original code unit.

Check a rethrown syntax error at UTF-16 offset 7 after an astral character and CRLF, a restricted global function at offset 9, and a generated reference error passing through a finalizer that compiles another script. Verify that invalid arguments are catchable and that an unsupported expression bypasses both catch and finally. The CLI uses its single-chunk entry when a script cannot obtain `eval`. Run `python3 -B tests/limits/replay.py` and `python3 -B tests/cli/trace_matrix.py` to compare counters and diagnostics across builds.

An optional local comparison covers 320 programs per build in each collection mode. Substitute a quoted script for `child`, one callee expression for `runner` and a cleanup statement for `cleanup` in this template. Compare the integer completion with Node.js `vm.runInNewContext`. Give the outer context a `run` binding that calls `vm.runInNewContext` with the child source and a fresh context. These cases exercise only results independent of receiver identity.

```js
var run
let x = 123, n = 0
function call(...a) {
    try { return 1 + runner(child) }
    catch (e) { return e === 3 ? 64 : 72 }
    finally { cleanup }
}
call(run) + n
```

* Run with and without a top-level `"use strict"` directive.
* Use `run`, `a[0]`, `(0,run)` and `(s=>run(s))` as the callee.
* Use `let x=40;x+2`, `function f(n){return n*2}f(17)`, `try{throw 17}catch(e){e+3}finally{4}`, `throw 3`, `missing`, `)`, `typeof x==='undefined'?5:0` and `'undo';5n+7n===12n?9:0` as child sources.
* Leave cleanup empty or use `n++`, `n+=run('2')`, `return run('11')` or `try{run('throw 7')}catch(e){n+=e}`.

### Eval calls

`scripts/test.sh` runs the [native fixture](../tests/unit/eval_tests.npk) and [shell cases](../tests/cli/eval_calls.py). Check that a grouped call protects its reference around an indirect call. Corrupt the name flag, load operand or call instruction and require rejection before execution. Compare distinct standalone executions on one heap, then compare multiple entries and a generated script in a single program. Refuse each reservation in `var eval;eval(41+1)`, check the heap and rerun on it. Both collection modes must return 42 on retry.

In a disposable copy remove the slot equality check in [eval dispatch](../src/vm/run.npk) but keep the builtin tag, call form and name checks. The fixture installs another function with the same tag into a global variable named `eval`. Both builds must now fail with exit 14 because they report a direct call. Check [indirect eval scope](#eval-name-lookup) separately.

For a pressure check, evaluate this program with `--stats --heap-bytes 4096 -p` and repeat with `--gc-stress`. Expect 10000 and zero survivors in each mode. Confirm allocation retries under pressure and one collection per request under stress.

```js
function box(...a) { return a }
let e = eval, n = 0
eval = 0
for (let i = 0; i < 10000; i++) {
    let a = box(e)
    if ((a[0])(a, box(i)) === a) n++
}
n
```

`python3 -B tests/cli/differential.py` compares 1,216 cases per build with a local Node.js. The first 1,152 combine strict and sloppy code, eight callee forms, twelve argument choices and six possible trailing effects. Another 64 overwrite the binding during the call. Compare identity inside the script and check completion, output order and error class outside it.

The [CLI suite](../tests/cli/eval_calls.py) runs 14 string calls again after replacing `'1'` with `'typeof localProbe'` and wrapping the script in `{let localProbe=42; … }`. Compare the displayed values with `String(vm.runInNewContext(source))` in Node.js. Seven display `number`, seven display `undefined`. One nested call evaluates the string `"undefined"` a second time and returns the primitive.

### Eval source

Run `scripts/test.sh`. The [shell cases](../tests/cli/eval_calls.py) cover both call forms, strict directives, escaped arrows, a method receiver retained through a default parameter, extra arguments, UTF-16 input and catchable errors. The [sequence demo](../examples/sequences.js) alternates two generated closures. Compare `node examples/sequences.js` with `build/O2/npkjs --gc-stress examples/sequences.js`. Both end with `9,34,985`.

The [native tests](../tests/unit/eval_source.npk) run in the core gate. An entry in strict mode catches a direct legacy-octal syntax error, then indirect eval parses the same source and yields 8. Require 42 overall, three retained sources, two code units and a refusal from a later native invocation. In disposable copies remove `direct &&` from the computation of `Compilation.strict` in [dispatch](../src/vm/run.npk). The fixture must exit 2 at both optimization levels. The [lookup fault](#eval-name-lookup) changes scope independently of strictness.

The growth case uses 22 code units. It drops the caller's array binding before compiling a second arrow that inherits the array as its receiver. It also keeps an assignment target and BigInt operand live during table growth. The retry case measures work, guest allocations and retained bytes from a successful script. Test every work allowance through the measured cost plus one, each allocation refusal, and both sides of the retained byte boundary. Check the heap and repeat the execution on it after work or allocation failure. Repeat with forced collection.

The shell accepts 524,288 UTF-16 spaces and refuses one more at the caller. On a 4 KiB heap hold the first of 201 generated closures, discard each subsequent result with `void` and call the first closure. Keeping the loop completion alive during each copy of the captured loop binding takes 5,184 bytes on the pinned build. At 5,183 bytes the third generated script must report a heap limit. Require result 2, allocation retries under pressure, a collection per request under stress and zero survivors. The [diagnostics cases](../tests/cli/diagnostics.py) check a file, stdin, virtual inputs, syntax errors, rethrows and callbacks. Verify UTF-16 spans after a surrogate pair, with byte spans for the outer frame.

`python3 -B tests/cli/differential.py` adds 1,024 string eval cases to the Node.js comparison. Cross two caller modes, six call forms, twenty strings and four later argument lists. Another 64 cases compare receiver identity in ordinary calls and method calls.

### Eval name lookup

Run `scripts/test.sh`. The [shell checks](../tests/cli/eval_calls.py) cover decoded names, parameters and defaults, nested calls, escaped cells, mapped arguments, `with` receivers, strictness, uninitialized lexicals, read-only bindings and missing globals. The [native fixture](../tests/unit/eval_source.npk) keeps an assignment pending in a returned arrow while a direct call compiles an indirect call. A failed parse leaves a gap between source and code indices. Require 42 from 45 sources and 44 units, including the entry. The [retry case](#eval-declarations) also exercises the tables that receive new declarations.

In a disposable copy change the direct branch that selects `child.outer` in [dispatch](../src/vm/run.npk) to accept `SourceKind.Indirect` too. At both optimization levels `let x=3;function f(){let x=7;if(false)eval(0);return (0,eval)("x")}f()` must change from 3 to 7. The dead direct call forces the compiler to capture `x`. Without it the caller has no cell to search and the faulty VM still prints 3. To reproduce 7 on the shorter probe as well, set every layout's `eval_visible` flag in [declaration analysis](../src/syntax/declarations.npk) after `prepare_eval` when `can_eval` is true.

Run `python3 -B tests/cli/differential.py`. The 1,288 additional comparisons cover 1,200 calls across two caller modes, six call forms, five scopes and twenty bodies, 48 object environment cases and 40 global writes and reads. Run each in a fresh Node.js context and in both npkjs builds under forced collection.

Check `"use strict";try{x=(0,eval)("x=2")+1}catch{}x` independently. [Assignment evaluation](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html#sec-assignment-operators-runtime-semantics-evaluation) saves an unresolved reference to `x` before the indirect call creates the global with value 2. [PutValue](https://tc39.es/ecma262/multipage/ecmascript-data-types-and-values.html#sec-putvalue) throws for that strict reference. The catch leaves 2 in the global. Node.js v22.22.1 returns 3. Preserve the specified result when changing the comparison runtime.

### Eval declarations

Run `scripts/test.sh`. The [CLI checks](../tests/cli/eval_calls.py) cover hoisting, intervening lexicals and `with`, mapped parameters, default expressions, recursion, shadowing and strict isolation. Two different names with hash 599395108 must still select different cells. The [diagnostic test](../tests/cli/diagnostics.py) requires a rejected declaration to point to the generated name and preserve both caller frames. The catch-binding conflict follows the main specification. Optional legacy web changes are outside this profile.

The [native fixture](../tests/unit/eval_source.npk) checks that closures created before eval retain two separate variable tables after their callers return, a failed parse and twenty more compilations. Require 42 with 24 sources and 23 code units. The retry case declares two locals, captures a parameter, writes a new global and returns an arrow that uses a saved receiver. On the pinned build it costs 235 work units and 42 managed allocation requests. Test allowances 0–236, every refusal and retained bytes 12,568–12,570 in both collection modes. Restore each refused work or allocation budget and run again on the same heap.

The pressure case retains the first invocation's reader through 100 more calls. At 10,613 bytes the second insertion in `<eval:2>` must report the heap limit. At 10,614 bytes require result 42 and zero survivors. With `--gc-stress` require one collection per allocation request. At replacement the old and new tables both count against the limit.

In disposable copies run each fault at `-O0` and `-O2`, then discard the copies.

* Skip the `l.extensible` branch in `intervening` in [lookup](../src/vm/lookup.npk). Run `let x=3;function f(){let g=()=>x;eval("var x=7");return g}f()()*10+x` under forced collection. The result must change from 73 to 33. Replacing the body with `eval("var x=7");return eval("()=>x")` still gives 73 because that read walks across scripts.
* Remove the rejection of `eval_declaration` operands from the load and target checks in the [verifier](../src/code/chunk.npk). Run the core fixture with `build/identifier-flags.bin` on stdin. It must exit 21 when a direct target could access a staging slot.

Run `python3 -B tests/cli/differential.py`. The 1,608 declaration comparisons include 1,536 combinations of caller strictness, call form, outer and local bindings and declaration body. The other 72 check default parameters, arrows and ordinary functions. Compare output, completion and exception class under forced collection in fresh contexts. Check three differences from Node.js v22.22.1 independently.

| Case | npkjs | Node.js | Rule |
| --- | --- | --- | --- |
| `let x=7;function f(){x=eval("var x=1;3");return x}f()+":"+x` | `1:3` | `3:7` | [Assignment](https://262.ecma-international.org/17.0/#sec-assignment-operators-runtime-semantics-evaluation) resolves the target before evaluating the right operand. |
| `let x=1;try{(0,eval)("function y(){};var x")}catch{}typeof y` | `undefined` | `function` | [EvalDeclarationInstantiation](https://262.ecma-international.org/17.0/#sec-evaldeclarationinstantiation) checks all global lexical conflicts before creating functions. |
| `function f(x=eval("var arguments=4")){return arguments}try{f()}catch{42}` | `42` | `4` | [FunctionDeclarationInstantiation](https://262.ecma-international.org/17.0/#sec-functiondeclarationinstantiation) creates `arguments` in the parameter environment before evaluating the default. It blocks the declaration. |

### Function constructor

Run `scripts/test.sh` at the root. The [constructor cases](../tests/cli/constructors.py) exercise the call and `new` forms, aliases, shadowing, argument effects, signature restrictions, global scope and lifetime. Run `node examples/differences.js` and `build/O2/npkjs --gc-stress examples/differences.js`. Both start with the cubes from 0 to 125 and end with `6  6  6`.

For [diagnostics](../tests/cli/diagnostics.py), check a parameter error at offset 19 in `<Function:1>` and a body error on line 3. A later rethrow preserves the original frames. A nested failure in `eval` shows the generated script, the caller named `anonymous` and the entry script. The call site after a surrogate pair uses UTF-16 offsets inside the constructed function and byte offsets in the entry script.

The 26 units of wrapper text count toward the source limit. A single body of 524,262 spaces fits. One more space must exit 6 at the call. The [native tests](../tests/unit/eval_source.npk) reject an invalid `Construct` stack effect. A failed parameter parse followed by a successful construction and twenty further compilations leaves 23 sources and 22 code units. The retained function returns 42. The next native entry must still refuse the constructor with no new registration. [Host input tests](../tests/unit/eval_tests.npk) distinguish an explicit `var Function` from an implicit read.

Exercise each work allowance through the successful cost plus one, every allocation refusal and both sides of the retained code threshold. Run normally and with collection before each allocation. On the pinned toolchain the constructor with a default and escaping arrow costs 92 work units, 24 requests and 9,437 retained bytes. Converting a BigInt body costs 61 units, 15 requests and 8,102 retained bytes. Require a clean retry on the same heap after work or allocation refusal.

Run `python3 -B tests/cli/differential.py`. For each build, 1,536 programs cross two strictness modes, eight call forms, six parameter lists and sixteen bodies. Another 320 cross two call forms, twenty parameter strings and eight bodies. Require the same output order, completion and exception class as a fresh Node.js context under forced npkjs collection.

In disposable copies at both optimization levels, test the following faults and discard the copies.

* Apply the [indirect scope fault](#eval-name-lookup) to both `SourceKind.Indirect` and `SourceKind.Dynamic`. For `let x=3;function f(){let x=7;if(false)eval(0);return Function("return x")()}f()` the result must change from 3 to 7. Require the same change for indirect eval.
* In [parse_dynamic](../src/syntax/parse.npk) extend the parameter view to the whole source, stop the parameter list at `RParen`, require that token in place of EOF and omit the advance from EOF to the closing parenthesis. Now `try{new Function("/*","*/ ) { return 42")()}catch{1}` changes from 1 to 42. The comment crossed from the parameters to the body.

### Function source conversion

Run `scripts/test.sh`. In [the constructor cases](../tests/cli/constructors.py), use the same object for two positions and have it produce a parameter name on its first conversion and a body on its second. A later argument expression must be able to change the first object's method. A parameter method can also replace the body's method. A throw in either phase must prevent parsing. Check that a strict tail call at the 256-frame boundary makes room for the conversion method and that construction at the same depth exits 6.

[The accessor fixture](../tests/unit/accessors.npk) first denies the script permission to compile. The argument expression adds ten to the counter and the getter must leave it at ten. Then allow compilation. The getter deletes itself and compiles a method with `eval`. The returned function must still accept the previously converted parameter after collection. Install `Function` as a setter and check both the assigned object's identity and the member span of a failed conversion. The [native sweeps](../tests/unit/eval_source.npk) refuse each allocation and each shorter work budget, then retry on the same heap.

The [trace](../tests/cli/tracing.py) must show one tail call to the constructor. Both its conversion method and generated script use the vacated depth. The [diagnostic tests](../tests/cli/diagnostics.py) distinguish throws during conversion from syntax errors in the generated source, including a conversion that already published an eval source.

Run each source below with `--gc-stress --stats -p`. Each returns `42`. Supply both exact limits, then raise both by one and require identical counters. Hold one limit fixed and sweep the other. Try every smaller work allowance, heap allowances from zero in steps of 17 and one byte below the peak. Each refusal must exit 6 with empty stdout and no live cells after collection.

| Source | Work | Peak bytes | Collections |
| --- | ---: | ---: | ---: |
| `let p=Object(),b=Object();p.toString=()=> 'ar'+'g';b.toString=()=>b;b.valueOf=()=> 'return '+ 'arg+1';new Function(p,b)(41)` | 454 | 11,574 | 71 |
| `let p=Object(),b=Object();p.toString=()=> 'n'+'ame';b.toString=()=>eval("'return '+'name'");Function(p,b)(42)` | 452 | 11,614 | 70 |
| `'use strict';let a=Object(),b=Object();a.toString=()=>Function(b);a.valueOf=()=> 'return 42';b.toString=()=> 'return 1';Function(a)()` | 479 | 11,568 | 71 |

In [the optional Node comparison](../tests/cli/differential.py), vary two strictness modes, eight call forms, six parameter methods and eight body methods. Check all 768 programs for call order, completion and error class under forced collection. For a larger list, increase the repeated argument count in the CLI fixture from 512 to 4,096. Expect `4138`, 32,791 instructions, 98,633 work units and 8,249 collections.

In separate disposable copies, apply each fault at O0 and O2. Verify `42` in both unmodified controls.

1. Omit `Op.Call` from the string hints in [conversion lookup](../src/vm/primitive.npk). For `let a=Object();a.valueOf=()=> 'return 1';a.toString=()=> 'return 42';Function(a)()` expect `1`.
2. Keep the outer `Op.Construct` when [dispatch](../src/vm/run.npk) calls a source method. For `let a=Object();a.toString=()=> 'return 42';try{new Function(a)()}catch{7}` expect `7` because the arrow is not a constructor.

### Strict tail calls

Run `scripts/test.sh`. The [map tests](../tests/unit/calls.npk) check nested forward jumps, a method pair, an argument call and a protected range. Corrupting the pair or redirecting a jump into a different stack state must fail verification. The [shell tests](../tests/cli/tail_calls.py) distinguish tail positions from pending operations, compare the 256-frame boundary with direct and indirect eval, and keep older references, defaults and receivers live under forced collection. The [circle demo](../examples/circle.js) counts 78,539,847 squares. Check that count independently with `sum((math.isqrt(20000**2 - i*i) + 1)//2 for i in range(1, 20000, 2))`. Node.js v22.22.1 hit its default stack limit at the full radius. With radii 1, 2, 7, 128 and 900 both npkjs builds matched its output under forced collection.

Run the following at both optimization levels. Expect 500000500000 with a peak guest footprint of 976 bytes, 15,000,017 instructions and 22,000,057 work units. A strict non-tail sum that adds each term after the call still reaches the depth limit at 257 active calls.

```sh
for mode in O0 O2; do
    (ulimit -s 512 && "build/$mode/npkjs" --stats --heap-bytes 1024 -p \
        '"use strict";function sum(n,a){if(n===0)return a;return sum(n-1,a+n)}sum(1000000,0)')
done
```

The [retry fixture](../tests/unit/eval_source.npk) discards a saved throw, calls `Function`, then replaces a plain call with an indexed method whose default runs a closure. Check every work allowance from 0 through 134, all 29 allocation refusals and either side of 14,674 retained bytes in both collection modes. Successful execution costs 133 units and returns 42. Check the [diagnostic matrix](#diagnostic-stacks) separately. Run `python3 -B tests/cli/differential.py` to compare 16 expression and handler contexts, four call forms, eight outcomes and three shallow depths with Node.js. The deep cases have independent expected results. To check overlapping moves, pass the integers 0 through 16,383 as separate arguments. Compare the first and last arguments and length for a plain call, an indexed method and a default followed by rest. Both builds matched Node.js under forced collection.

In a disposable copy, remove the `m.handler >= 0` guard from `mark_tail_calls` and rebuild. Both builds must fail the cleanup test. In `"use strict";let c=0;function f(){try{return g()}finally{c++}}function g(){return 41}f()+c` the missing increment changes 42 to 41. The adjacent catch test sends the throw to the outer catch and changes 42 to 0. Discard both faulty binaries.

### Finalizer results

`python3 -B tests/cli/differential.py` checks 1,920 finalizer cases per build with forced collection. Compare the result, console output and exception class. The generator covers 1,120 combinations of function exits and catch arms, 288 loop exits and 512 nested cleanups using seed 4072.

Two additional results are checked separately against [TryStatement evaluation](https://tc39.es/ecma262/multipage/ecmascript-language-statements-and-declarations.html#sec-try-statement-runtime-semantics-evaluation) and [ForBodyEvaluation](https://tc39.es/ecma262/multipage/ecmascript-language-statements-and-declarations.html#sec-forbodyevaluation). Run the expressions with `-p`. Keep the required results fixed when comparing with another Node release.

| Source | npkjs | Node.js v22.22.1 | Reason |
| --- | --- | --- | --- |
| `for(let i=0;i<1;i++)try{4}finally{inner:{break inner}}` | `4` | `undefined` | The label consumes the break inside cleanup. The finalizer finishes normally, so the loop receives 4. |
| `try{try{4}finally{throw 3}}catch{}` | `undefined` | `4` | The throw replaces 4. The outer catch is empty and supplies undefined. |

### Property descriptors

Run `scripts/test.sh`. The [native fixtures](../tests/unit/descriptors.npk) exercise creation, conversion between data and accessor properties, explicit clearing of a getter, a closure with the same code but a different identity, and a final write that freezes a property. They also reject stale handles, incomplete strings and internal sentinels. Redefine a frozen string from a distinct ten-unit copy. Nine work units must fail without consuming any, and ten must succeed while retaining the first handle. Repeat with equal two-limb BigInts. Neither comparison may allocate guest storage.

In a disposable copy of [the validator](../src/object/descriptor.npk), change `d.writable ?? (previous.writable ?? false)` to `d.writable ?? false`. Build `tests/unit/core.npk` at each level and feed it `build/identifier-flags.bin` from the suite. Both binaries must report `property descriptor fixture failed` and exit 3 on the value-only update. Discard the modified copy.

Run `python3 -B tests/unit/descriptor_model.py` with Node.js. The [driver](../tests/unit/descriptor_model.py) pairs 93 initial states with 357 proposals on both extensible and non-extensible objects. It creates a fresh object per case, applies `Reflect.defineProperty` and reads the property back even on refusal or TypeError. The [Nitpick probe](../tests/unit/descriptorprobe.npk) checks each initial property, runs validation without guest allocation and repeats the transition on a heap object under forced collection. Compare the direct result, the stored operation's status and every final field. Reject a truncated record, a non-digit, an invalid flag and a partial starting property. This is a native comparison and adds no Test262 execution credit.

### Ordinary objects

Run `scripts/test.sh`. The [object fixtures](../tests/unit/ordinary_tests.npk) check numeric boundaries, distinct Symbols with the same description, equal strings in different cells and deletion followed by recreation. Traverse a chain of 4,097 objects with the exact work budget and one unit less. Corrupt a link to form a cycle. Both the verifier and the bounded lookup must reject it. In a simulated getter detach the receiver from the prototype and collect. Only the receiver and callee should survive. Check nested cleanup, repeated completion and a thrown result.

Refuse insertion, replacement, deletion, a prototype change and prevention of extensions in turn. Compare the header, both entries and all charges after each refusal. Sweep all work budgets below the six-unit insertion. Reserve both old and new one-entry vectors, then try again one byte short. Also check that two live [script sessions](../tests/unit/sessions.npk) have independent receiver properties and that replacing `globalThis` leaves the original receiver intact. Replay `python3 -B tests/cli/session_matrix.py` after changing receiver allocation.

In separate disposable copies run `check_ordinary` at both optimization levels. Give Symbols the same rank as non-index strings in `key_rank` and require exit 12. Replace the setter edge with `UNDEFINED` in `entry_edge` and require exit 31. Discard both copies.

The [realm fixtures](../tests/unit/realms.npk) run with normal and forced collection. Check the prototype links, function names, lengths, descriptor flags and key positions. Change an intrinsic’s own properties, call it again through an alias and close that session while another is live. Check direct eval and constructed functions against the original identities. Refuse every allocation and each smaller work budget during preparation. Collect the partial graph, check that no pins or auxiliary bytes escaped and retry on the same program. The [scope tests](../tests/unit/heap.npk) check duplicate pins and reject stale, out-of-order and outermost commits.

Run `check_realms` in disposable copies at both optimization levels. Make `builtin_of` return `Builtin.None` when the slot owns auxiliary bytes. Require exit 3. Separately, skip the reverse `constructor` definition in `pair`. Require exit 11. Discard each copy.

### Receiver and assignment checks

Run `scripts/test.sh`. The [write fixtures](../tests/unit/property_sets.npk) cover inherited data, a distinct receiver with its own conflicting descriptor, primitive receivers, missing setters and throws. Force refusal while growing the setter root stack. Retry, detach the prototype, collect and verify that exactly the selected setter, receiver and argument survive. Check out-of-order and repeated completion. For an inherited write using two equal five-unit strings, sweep work allowances 0 through 9 and refuse table growth at 10. Retry at 10 and verify the new key and value survive collection.

Run `python3 -B tests/unit/property_model.py` with Node.js. The [driver](../tests/unit/property_model.py) varies nine descriptor states, six receivers, extensibility and three keys including a Symbol and the last array index. The [probe](../tests/unit/propertyprobe.npk) checks the getter and setter requests against the expected receiver and argument, then supplies normal or throwing results. Compare presence, read and write outcomes, all three objects’ own descriptors, deletion and subsequent presence. Reject malformed input records with exit 2.

In disposable copies, run `check_ordinary` and `check_property_sets` at both optimization levels. In the returned getter request substitute the receiver’s prototype for the receiver. Require exit 33. Make the same substitution in the setter request alone and require exit 23. Separately pass the lookup start to `write_own_data` in place of the receiver. Require exit 14.

### Saved member checks

Run `scripts/test.sh`. The [shell cases](../tests/cli/members.py) cover inherited data and methods, an argument replacing a callee, a detached method, strict and sloppy writes, computed keys, an indirect eval method and dynamic access to the Function constructor. Check that a simple store runs its right side before object key conversion, while a compound read fails first. A skipped member access with a 1 KiB heap must succeed. Reaching the same member must refuse allocation and release all guest cells.

For a local budget replay, run the following with `--stats --gc-stress -p` at both optimization levels.

```js
let Make=Object;Make.prototype.read=function(){return this.total};let a=Make();a.total=40;let b=a;let key="total";a[key]+=eval("a=Make();key=0;2");b.read()
```

Each build returned 42 with 347 work units and 7,006 peak bytes. Sweep work limits from 0 through 347, then heap limits from 0 in steps of 37 below the peak plus 7,005 and 7,006. Each smaller limit gave exit 6 with no output on stdout. Both exact limits succeeded. Every run finished with zero live cells.

The [diagnostic tests](../tests/cli/diagnostics.py) catch and rethrow strict writes to read-only properties. For compound assignments and updates, walk from the store through the `Read` map to the original member span. Using the operator span alone made a caught update fail the saved error's offset check.

The [realm checks](../tests/unit/realms.npk) also expose the receiver, `Function` and `eval` before a later script first reads a property. Refuse every allocation and each smaller work allowance for that script. Check that setup either committed completely or left all three identities untouched. Collect and retry on the same program. In disposable copies at both optimization levels, skipping restoration of the Function constructor made `check_realms` exit 54. Inverting the strictness check in `write_member` made the sloppy `Function.length++` case exit 1.

Run `python3 -B tests/cli/session_matrix.py` for [cross-script comparisons](../tests/cli/session_matrix.py). The member cases combine six keys, four initial property states, eight operations, two strictness modes and direct or evaluated source. The right side can rebind the base and key and overwrite the old property. Compare the expression result, call count, original and replacement objects and inherited value after intervening collections. For method calls, vary grouping, strictness, inheritance and argument effects. Check the receiver of the original call and invoke the current method again through both aliases.

### Accessor calls

Run `scripts/test.sh`. The [accessor fixtures](../tests/unit/accessors.npk) install JavaScript closures and built-ins through native descriptors. Check the receiver, argument count and result for inherited reads, assignments, logical assignments, updates and getters that return methods. Exercise defaults, nested calls, a setter that makes 2,000 strict tail calls, generated code and denial of compilation. A throwing setter must run its finalizer once and report the member span in the caller. Recursive reads must stop at the call limit and leave the session usable.

At the handoff to call dispatch, detach the prototype and collect using only the VM operands. Check that the holder and key die while the receiver, callee and any argument survive. For a BigInt postfix update, refuse each allocation in turn and replay every smaller work allowance. After each failure check the roots, collect and retry on the same program. Run with normal and forced collection.

Run `python3 -B tests/cli/session_matrix.py`. The probe and Node.js install identical functions on `Object.prototype`. Vary absent, returning and throwing getters and setters across fourteen expressions, two starting values, both strictness modes and direct or evaluated source. Compare the result or exception category, the order of reads, right-hand side effects and writes, both objects and the final base and key.

For an exact depth check after building the session probe, run this command at each optimization level.

```sh
build/O0/sessionprobe --accessor \
  '(function(){if(this.g>0){this.g--;return this.x}return 41})' \
  '(function(v){if(this.s>0){this.s--;this.x=v}else this.n=v;return 0})' \
  'let a=Object();a.g=255;a.s=255;0' 'a.x++' 'a.n' 'a.s' 'a.g'
```

Expect five lines containing 0, 41, 42, 0 and 0 in order. Setting either counter to 256 and the other to zero must give only the first line and exit 6 with `call depth limit exceeded`.

In disposable copies repeat the [wrong receiver checks](#receiver-and-assignment-checks) with `check_accessors` at both optimization levels. Substituting the prototype in the getter request must give exit 2. Changing only the setter request must give exit 3. Separately, make `publish_result` publish the return value for every call, including setters. The assignment test must give exit 3.

### Property presence and deletion

Run `scripts/test.sh`. The [member cases](../tests/cli/members.py) distinguish grouped references from comma expressions, inherited data from own properties, holes from `undefined` and strict from sloppy deletion. The [diagnostic tests](../tests/cli/diagnostics.py) check that a rethrow preserves the `in` or member span. The [native fixtures](../tests/unit/presence.npk) reject malformed instruction widths and an operation that would consume a saved target. They also exercise a throwing getter and a getter that deletes itself during a compound assignment.

For an escaped mapped arguments object, refuse the copy at work limits 0 and 1 and then refuse the reservation at 2. The old cell must remain reachable. Retry with exactly 2 units. After collection the arguments object, its closure and the original values function survive. Refuse deletion of `callee`, check that the closure survives, then delete it successfully. Repeat with the iterator and confirm only the arguments object remains. Delete its length, remove the last remaining index and insert a self-reference. Verify the heap after each change.

Run `python3 -B tests/cli/session_matrix.py` with Node.js. Compare eight keys, three own states, two prototype states, both strictness modes and direct or evaluated deletion. Check 64 more sequences with mapped, strict, default-parameter and rest storage. The accessor cases also test `in`, deleting inherited and own properties and evaluating a comma expression before deletion.

The indexed edit group in `python3 -B tests/cli/differential.py` runs the same 32 seeds against four layouts. Compare the result, property presence, indexed value, parameter and length after each of 32 actions per seed. Run with forced collection.

For a local budget replay run the following source with `--gc-stress --stats -p` at both optimization levels.

```js
function f(x){let a=arguments,o=Object();o.n=42;o[7]=x;delete a[0];delete o[7n];return 0 in a||7 in o?0:o.n}f(1)
```

Both builds returned 42 with 254 work units and 6,840 peak bytes. Run with each `--work-limit` from 0 through 254. For `--heap-bytes` start at 0, advance by 37 below the peak and include 6,839 and 6,840. Check that smaller allowances exit 6 with no stdout and both exact limits succeed. Require zero live cells after the final collection.

In disposable copies run `check_presence` at both optimization levels. Replace `find_property` in `ordinary_has` with `lookup_own` and require exit 22. Separately, in `edit_elements` advance the source past a removed entry only when a replacement is present. Retaining the old mapping must give exit 13.

### Name deletion

Run `scripts/test.sh`. The [shell cases](../tests/cli/delete_names.py) cover grouped and escaped names, uninitialized bindings, catch and parameter records, repeated deletion, saved assignments and the ordering of `with` and direct eval. The [native tests](../tests/unit/deletions.npk) reject an out-of-range operand and a forged strict deletion before dispatch. Keep an earlier closure alive across collection. Check that deleting the binding releases its object and that the same closure sees an outer binding or a later declaration.

For `with(arguments)`, delete `length` and read the outer `length` plus the mapped parameter. After lowering, expect 42 work units, 20 instructions, 10 resolutions and 16 reservations. Refuse each reservation and each smaller work budget in both collection modes. Check that each failure releases all roots, records, cells and auxiliary storage. Retry on the same heap and require 42. In a disposable copy, make `active_extension` return the hit for an empty cell. Expect `check_deletions` to exit 12 at both optimization levels.

Run `python3 -B tests/cli/session_matrix.py`. Of the 576 new sequences, 480 vary the original binding, its spelling, the deletion site and the next declaration or assignment. Another 48 delete writable intrinsics and 48 exercise eval locals with a captured reader. Each sequence checks seven observations with collection between entries.

To exercise the same lookup under memory pressure, run this source with `--gc-stress --stats -p` at both optimization levels.

```js
let x=42;function f(){let g=()=>x;eval('var x=Object()');return delete x?g():0}f()
```

Check each `--work-limit` from 0 through 348. Separately, run `--heap-bytes` from 0 in steps of 37 below 12,142, then 12,141 and 12,142. Both exact limits give 42 with 28 instructions and 69 collections. All smaller allowances tested give exit 6, a limit diagnostic and empty stdout. Require zero live cells after the final collection in every case.

Check the following two cases independently of the matrix. These test [assignment evaluation](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html#sec-assignment-operators-runtime-semantics-evaluation) when the right side changes which binding a fresh lookup would select.

```js
let x = 40
function f() {
    eval("var x=1")
    x = (delete x, 2)
    return x
}
f() + x
```

The [saved local reference](engine.md#deleting-names) recreates the eval binding. The sum is 42. Node.js v22.22.1 changes the outer binding too and returns 4.

```js
delete Object
function f() {
    "use strict"
    Object = ((0, eval)("Object=2"), 9)
}
try { f() } catch { Object }
```

The target was already missing when the assignment began. [PutValue](https://tc39.es/ecma262/multipage/ecmascript-data-types-and-values.html#sec-putvalue) throws for the saved strict reference and the catch reads 2. Node.js v22.22.1 stores 9 and completes the script with `undefined`. This is the same distinction as the earlier [eval lookup case](#eval-name-lookup).

### Optional chains

Run `scripts/test.sh`. The [CLI cases](../tests/cli/optional.py) check skipped keys, nested arguments, grouped calls, optional deletion, indirect eval, `with`, parameter defaults, pending assignments, 2,000 strict tail calls and 4,096 consecutive guards. A missing name used as a base throws only when reached. Keep a separate unsupported syntax case in every skipped arm. The [diagnostic checks](../tests/cli/diagnostics.py) preserve the two-byte `?.` span when a call fails or a strict deletion is refused.

In [the native tests](../tests/unit/chains.npk), compile `this.length=(this?.length)?.(null?.x)` and compare the outgoing trace of each jump with its destination map. Keep the assignment target live through both guards. Reject backward guards, out-of-range destinations, branches into the middle of a pair, a join with the wrong target, and a base guard consuming a saved method. A malformed pair must fail before any instruction executes.

The accessor test obtains the method from a getter, releases the name for the receiver, then compiles a script while evaluating arguments. Require 42 under both collection modes. In a disposable copy of [dispatch](../src/vm/run.npk), make the guards check only for `undefined`. The skipped-key check on a null base must return fixture code 14. Passing the prototype as the receiver of an inherited getter must still give code 2 in `check_accessors`.

Run the following program with `--gc-stress --stats -p` at both optimization levels.

```js
function pack(...a){return a}function f(){return this[1]}let a=pack(f,42);(a?.[0])?.(a=null,pack(),a?.[missing])
```

Run `--work-limit` from 0 through 60. Separately, run `--heap-bytes` from 0 in steps of 17 below 2,816, then 2,815 and 2,816. Both exact limits give 42 in 34 instructions with 20 collections. Smaller allowances tested give exit 6, a limit diagnostic and empty stdout. Require zero live cells in every run. The native retry fixture isolates dispatch on the existing chunk. Refuse each of its 12 reservations and all work allowances below 50, then retry on the same heap.

With Node.js, run `python3 -B tests/cli/session_matrix.py`. The 720 optional cases vary five getter outcomes, three bases, twelve expressions, strictness and direct or generated code. Compare key, getter, argument and method order, receiver identity, rebinding and later property state. In `python3 -B tests/cli/differential.py`, the 640 optional chains vary indexed bases, grouped method calls, a second computed key after the call, nullish results and deletion. Compare output order, result and exception class under forced collection.

### Console calls

Run `scripts/test.sh`. The [console checks](../tests/cli/console.py) exercise ordinary, optional and detached calls, including a property change during argument evaluation. Verify zero arguments, 4,096 arguments, nested logging, UTF-16 replacement, embedded NULs, BigInts, construction errors and failures before the call. The [trace](../tests/cli/tracing.py) for `console.log(42)` must include `GetMethod` and `CallMethod`. Redirect single, multiple and zero arguments to `/dev/full` and require exit 3 even inside a guest handler. Run [the lap reporter](../examples/reporter.js) with Node.js and both npkjs builds under forced collection. The three splits are 58, 61 and 55 seconds. The restored method prints the total of 174.

The [realm fixture](../tests/unit/realms.npk) refuses every reservation and each short work budget during console setup. Collect, check the original live count and retry on the same heap. Delete the method, collect and check that its handle has expired. Looking up the cached console must preserve the deletion. The [session tests](../tests/unit/sessions.npk) call a replacement and attempt to log through a detached original method during eval. Require an unsupported-operation diagnostic and preserve the argument's increment.

For a CLI budget replay use `--gc-stress --stats -e` with the following source.

```js
let log=console.log;delete console.log;log('a',2n,3n)
```

Sweep `--work-limit` from 0 through 304. Separately, sweep `--heap-bytes` from 0 in steps of 17 below 7,185 and include 7,185 and 7,186. At the exact limits expect `a 2n 3n`, 14 instructions and 55 collections. Every smaller tested budget must exit 6 with no live cells. Work allowance 303 prints the complete line before failing at `End`. All other smaller allowances give empty stdout.

Run `python3 -B tests/cli/session_matrix.py` for 256 console sequences. Earlier closures observe later global declarations, writes and deletions. Vary four edits, eight binding changes, four call forms and strictness. In `python3 -B tests/cli/differential.py`, compare 512 console programs with Node.js. Use its bound `Console.log` on a plain object so deletion removes the method as it does on the Node global console. Check primitive output, calls through aliases, errors and argument effects with and without eval.

In disposable copies, repeat the [inherited getter check](#accessor-calls) at both levels. Passing the prototype in place of the receiver in `ordinary_get` must make `check_accessors` return 2. Separately, make `log` non-configurable in [realm setup](../src/vm/realm.npk). The descriptor check in `check_realms` must return 55.

### Ordinary object conversion

Run `scripts/test.sh`. The [CLI cases](../tests/cli/conversion.py) check both method orders, skipped calls, errors, nested conversions, a tail call, generated code and property references. [Tracing](../tests/cli/tracing.py) must count a single `Add` and four guest returns in the first program below. In the second, both fallback calls compile source and the first result stays live during the second call.

```js
let a=Object();a.valueOf=()=>a;a.toString=()=>21;a+a
```

```js
let a=Object();a.valueOf=()=>a;a.toString=()=>eval("'a'+'b'");a+a
```

Run each with `--gc-stress --stats -p`. Expect `42` at 350 work units and 7,178 bytes, and `abab` at 401 work units and 11,428 bytes. Test those limits together. Then reduce one budget at a time. Try every smaller work allowance and heap allowances from zero in steps of 17 plus one byte below the peak. Require exit 6, empty stdout and zero live cells after collection at every smaller limit.

The [accessor fixture](../tests/unit/accessors.npk) deletes an inherited getter during lookup, allocates an object and compiles a closure. Both calls must see the original receiver. For `Object().x++`, return an object from the getter for `x` and a function from the getter for `valueOf`. The setter must receive `42n` and the expression must yield `41n`. Refuse each allocation and every shorter work allowance, collect and retry in the same program. Repeat with collection on every allocation.

In [the optional Node comparison](../tests/cli/differential.py), vary six `valueOf` bodies, four `toString` bodies and 28 expressions. Compare the printed sequence of calls, result and exception class for all 672 cases. Check compound key reuse separately against the pinned [GetValue](https://262.ecma-international.org/17.0/#sec-getvalue) rules. In the following program the initial read stores the converted key in the reference. The write reuses it, giving `1`. Node.js v22.22.1 converts twice and gives `2`.

```js
let k=Object(),a=Object(),n=0;a.x=40;k.toString=()=>{n++;return 'x'};a[k]+=2;n
```

Apply these faults separately in disposable copies at O0 and O2. The unmodified build must produce `42` in both cases under forced collection.

1. Reverse the first candidate in [method lookup](../src/vm/primitive.npk). For `let a=Object();a.n=41;a.valueOf=function(){return this.n};a+1` expect `[object Object]1`.
2. In [lowering](../src/code/lower.npk), mark the left subtree of binary `+` in `e.after`. In `between` emit `Op.Pos` for that parent to force numeric conversion before the right operand. For `let a=Object();a.valueOf=()=>1;a+(a.valueOf=()=>41,1)` expect `2`.

### Array length conversion

Run `scripts/test.sh`. The [rest cases](../tests/cli/rest.py) cover both method orders across the key and value, a replaced method, skipped assignments, nested writes, abrupt completion and retained side effects. The [diagnostic checks](../tests/cli/diagnostics.py) distinguish the bracket from the assignment even when a strict method tail-calls `Function`. The [trace check](../tests/cli/tracing.py) observes one length store and two method returns. The [native accessor](../tests/unit/accessors.npk) deletes its own getter and compiles a new method. The second lookup must see the fallback.

Run each program below separately with `--gc-stress --stats -p` at O0 and O2. Expect `42` in all four. Use `--work-limit` and `--heap-bytes` together at the listed limits, then raise both by one. With the other limit held constant, try all smaller work limits, then heap limits from zero in increments of 17 and one byte below the peak. Each refusal must give exit 6, empty stdout and zero live cells after collection. The [retry fixture](../tests/unit/eval_source.npk) also refuses each guest reservation and work allowance during the second program and reruns it on the same heap. It checks the code budget boundary separately.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Two calls | 314 | 7,370 | 57 |
| Compile on the second call | 370 | 12,100 | 72 |
| Preserve an edit across RangeError | 358 | 7,794 | 65 |
| Tail-call a constructor and fall back twice | 582 | 12,426 | 89 |

```js
function f(...a){let k=Object();k.valueOf=()=>1;a.length=k;return a[0]}f(42,7)

function f(...a){let k=Object(),n=0;k.valueOf=()=>++n===1?1:eval('1');return (a.length=k)===k&&a.length===1?a[0]+n:0}f(40,7)

function f(...a){let k=Object(),n=0;k.valueOf=()=>{if(++n===2){a[6]=42;return 2}return 1};try{a.length=k}catch{return a[6]}}f(1,2,3)

'use strict';function f(...a){let k=Object(),p=Object(),n=0;p.toString=()=> 'return 42';k.valueOf=()=>Function(p);k.toString=()=>++n===1?1:eval('1');a.length=k;return a[0]+n}f(40,7)
```

Run `python3 -B tests/cli/differential.py` for 768 programs with eight first results, twelve replacement methods and eight stores. Compare calls, assignment identity, exception class and the modified array. Run `python3 -B tests/cli/session_matrix.py` for 128 additional sequences that install the method, assign and read back state across scripts.

Check two negative integer cases separately. When `valueOf` returns −1 first, [ToUint32](https://262.ecma-international.org/17.0/#sec-touint32) gives 4,294,967,295. For a second result of 0, [ArraySetLength](https://262.ecma-international.org/17.0/#sec-arraysetlength) must throw RangeError. For a second result of 4,294,967,295 it must succeed. Node.js v22.22.1 accepts the first reduced case and throws on the second. Both builds follow the specification. The shared comparison uses −1.25 to exercise truncation followed by wrapping.

In a disposable copy of [`resume_operand`](../src/vm/primitive.npk), replace the body of the `OperandAction.Uint32` arm with `<-length = r; pass Access.None;`. At both optimization levels the first two [object length cases](../tests/cli/rest.py) must change from `21` and `23` to `11` and `undefined` under forced collection.

### Primitive boxing

Run `scripts/test.sh`. The [shell cases](../tests/cli/boxing.py) cover new identities, inherited and borrowed methods, prototype data, signed zero, NaN, explicit conversions and failures. The [realm tests](../tests/unit/realms.npk) retain a computed integer through a wrapper alone, add a self-reference, refuse replacement, remove the final property and prevent extension. Releasing the integer early must fail both verification and collection. Mutating a prototype in one session leaves another session unchanged. The [native setter cases](../tests/unit/accessors.npk) keep the assignment result intact while the argument is converted, including when a guest method compiles code or throws.

Run each of these four programs separately with `--gc-stress --stats -p` in both builds. Expect `42`, one collection per request and no live cells at exit. Set `--work-limit` and `--heap-bytes` to the listed limits and then raise both by one. Hold the other limit fixed while trying each lower work limit and heap limits from zero in increments of 17 plus one byte below the peak. Each refusal must exit 6 with LimitError, empty stdout and zero live cells. The [native retry test](../tests/unit/eval_source.npk) also interrupts each allocation and work allowance for the first program, retries on the same heap and checks the code budget boundary.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Compile inside radix conversion | 501 | 12,706 | 78 |
| Delete a self-reference | 409 | 8,184 | 64 |
| Override a Boolean method | 409 | 8,200 | 66 |
| Construct a Number from a BigInt wrapper | 582 | 13,678 | 82 |

```js
let x=Object(40n+2n),k=Object();k.valueOf=()=>eval('10');x.toString(k)==='42'?42:0

let n=Object(42);n.x=n;delete n.x;+n

let b=Object(false);b.valueOf=()=>41;b+1

let n=Object(0).constructor;new n(Object(42n)).valueOf()
```

In `python3 -B tests/cli/differential.py`, the 636 boxing programs compare the three kinds, method borrowing, conversion order, side effects and guest error classes. The 352 numeric cases cover both directions of explicit conversion, including values one unit either side of a midpoint and both signs at overflow. Run `python3 -B tests/cli/session_matrix.py` for 96 sequences retaining a wrapper and a saved method across property changes, collection, eval and generated functions.

In a disposable copy of [ordinary storage](../src/object/ordinary.npk), set `header.data = ObjectData.None;` immediately before installing `Fields.Ordinary`. Under forced collection, `let x=Object(40n+2n);x.k=1;try{x.valueOf()}catch{0}` must change from `42n` to `0` at both optimization levels.

### String exotic objects

Run `scripts/test.sh`. The [shell fixtures](../tests/cli/boxing.py) cover empty strings, NUL, lone surrogates, both halves of a pair, conversion hints, strict errors and ordinary keys outside the string. The last index of a 32,768-unit string must be readable within 81,920 heap bytes. The [native fixtures](../tests/unit/ordinary_tests.npk) check key order, exact attributes, compatible definitions on a non-extensible wrapper, inherited reads, allocation refusal and stale payloads. [Realm tests](../tests/unit/realms.npk) check prototype isolation and distinguish an explicit Symbol input from construction and conversion through an object.

Run each program separately with `--gc-stress --stats -p` at both levels. Expect `42` with one collection per request and zero live cells on exit. Set `--work-limit` and `--heap-bytes` to the listed boundaries and then raise both by one. Hold the other budget fixed and try each lower work limit, then heap limits from zero in increments of 17 and one byte below the peak. Every refusal must give exit 6, LimitError, empty stdout and zero live cells. For the first case, the [native sweep](../tests/unit/eval_source.npk) additionally refuses individual requests, reruns on the same heap and checks the code budget.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Compile while computing a key | 619 | 14,040 | 95 |
| Read a low surrogate | 583 | 13,610 | 87 |
| Remove an ordinary index and refuse an in-range overwrite | 605 | 13,834 | 90 |
| Compile in the fallback method of a constructor argument | 691 | 14,228 | 98 |

```js
let s=Object('1'+'2'),k=Object();k.toString=()=>eval('1');40+(+s[k])

let s=Object('A🌍');s[2]==='\udf0d'&&s.length===3?42:0

let s=Object('ab');s[2]=s;delete s[2];s[0]='x';s[0]==='a'?42:0

let S=Object('').constructor,k=Object();k.toString=()=>k;k.valueOf=()=>eval('42');+new S(k)
```

Run `python3 -B tests/cli/differential.py` for 1,612 [String wrapper programs](../tests/cli/differential.py). Compare lone surrogates inside the guest before the UTF-8 output boundary. Run `python3 -B tests/cli/session_matrix.py` for 240 additional sequences with prototype writes across scripts. After changing descriptor or property lookup, also run `python3 -B tests/unit/descriptor_model.py` and `python3 -B tests/unit/property_model.py`.

In a disposable copy of [String creation](../src/object/ordinary.npk), calculate the stored length by advancing by `point_at(...).width` and counting each point once. Run `--gc-stress -p 'let s=Object("A🌍");s.length'`. At both levels the result changes from 3 to 2 and the independent heap verifier reports `invalid heap at teardown` with exit 70. The original exits 0.

### Primitive receivers

Run `scripts/test.sh`. The [shell cases](../tests/cli/receivers.py) cover direct reads, writes, optional calls, updates, deletion, detached functions, borrowed methods, key effects and throws. The [accessor fixture](../tests/unit/accessors.npk) checks a non-strict getter followed by a strict setter, a getter returning a strict method, thrown receivers and a closure escaping a setter. It verifies the heap and collects between scripts.

Run these programs separately with `--gc-stress --stats -p` on each build. Require `42`, one collection per reservation and zero live cells at exit. Repeat at the listed `--work-limit` and `--heap-bytes` values and with both raised by one. Hold the other limit fixed while trying every lower work allowance, heap limits from zero in steps of 17 and one byte below the peak. Every refusal must exit 6 with LimitError, empty stdout and zero live cells. The [native sweep](../tests/unit/eval_source.npk) also refuses each reservation for the first program, checks the code budget and retries on the same heap with and without forced collection.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| First String lookup with a numeric key from eval | 572 | 13,608 | 86 |
| Capture the receiver during parameter initialization | 472 | 8,424 | 73 |
| Update an inherited BigInt on a primitive | 507 | 8,532 | 70 |
| Borrow Object.prototype.valueOf on a computed string | 688 | 14,358 | 89 |

```js
let s='1'+'2';40+(+s[eval('1')])

let p=(1).constructor.prototype;p.m=function(a=this){return ()=>this===a?+a:0};(42).m()()

let p=(1n).constructor.prototype;p.x=42n;let a=(2n).x++;a===p.x?42:0

let p=''.constructor.prototype;p.m=Object.prototype.valueOf;+('4'+'2').m()
```

Run `python3 -B tests/cli/differential.py` for 1,700 [primitive programs](../tests/cli/differential.py) that vary method selection, receiver identity, argument effects, keys and strictness. Run `python3 -B tests/cli/session_matrix.py` for 512 sequences that install inherited accessors. Compare the result, setter argument, receiver identities and recovered payloads after collection.

In a disposable copy of [call entry](../src/vm/run.npk), remove the strictness check from the condition that boxes a method receiver. Run `--gc-stress -p` with the following script. At both optimization levels the correct result is `number` and the fault returns `object`.

```js
let p=Object(0).constructor.prototype;p.who=function(){"use strict";return typeof this};(1).who()
```

In a second disposable copy, pass `k.holder` as the final argument of `ordinary_set` in [member resolution](../src/vm/elements.npk). At both levels `--gc-stress -p '"use strict";false.x=2'` then prints `2` and exits 0. The original throws TypeError at column 19, prints nothing to stdout and exits 1.

### Symbol wrappers and conversion hooks

Run `scripts/test.sh`. The [shell cases](../tests/cli/symbols.py) cover names, registry growth, descriptions, property keys, receiver checks and abrupt completions. The [realm fixture](../tests/unit/realms.npk) checks the getter and hook descriptors and keeps a wrapper as the only owner of a local Symbol. It checks both header layouts, a failed edit and a stale generation. The [accessor fixture](../tests/unit/accessors.npk) installs a getter that deletes itself and compiles its result.

Run each program separately with `--gc-stress --stats -p` at O0 and O2. Use the work and heap limits below, then raise both by one. Require `42`, identical counters, one collection per reservation and zero live cells at exit. With the other limit fixed, try every lower work allowance, heap limits from zero in steps of 17 and one byte below the peak. Require exit 6, LimitError, empty stdout and zero live cells. The [native sweep](../tests/unit/eval_source.npk) also refuses every dispatch reservation for the first program, tests the code limit, verifies the heap and retries recoverable failures with and without forced collection.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Return a registered key through eval | 1,451 | 25,526 | 156 |
| Recover a boxed description after edits | 1,388 | 25,358 | 141 |
| Look up equal keys from different strings | 1,393 | 25,466 | 139 |
| Reject an object returned by the hook | 1,424 | 25,330 | 147 |

```js
let a=Object(),s=Symbol.for('k'),k=Object();a[s]=42;k[Symbol.toPrimitive]=h=>eval('s');a[k]

let b=Object(Symbol('4'+'2'));b.x=b;delete b.x;+b.description

let s=Symbol.for('a'+'b');Symbol.keyFor(s)==='ab'&&Symbol.for('ab')===s?42:0

let o=Object();o[Symbol.toPrimitive]=()=>o;o.valueOf=()=>0;try{+o}catch{42}
```

Run `python3 -B tests/cli/differential.py` for 1,200 [Symbol programs and 974 hook programs](../tests/cli/differential.py). The last 54 vary the left operand across a Symbol, a wrapper and a hooked object. A right expression always runs, even when converting the left will throw. Compare the logged hints and effects before the error. Run `python3 -B tests/cli/session_matrix.py` for [64 binding and registry sequences and 224 getter sequences](../tests/cli/session_matrix.py).

Both reference drivers set `displayErrors` to false when running a script. In Node.js v22.22.1, formatting an uncaught exception could itself invoke an inherited `Symbol.toPrimitive`. With a logging hook on `Object.prototype`, `Symbol.keyFor(Object())` threw TypeError in both modes but formatting added ten calls after the throw. Exclude those host effects from the guest comparison.

In a disposable copy of [conversion](../src/vm/primitive.npk), let an object returned by attempt zero continue to ordinary conversion in `resume_operand`. The fourth program then prints `0`. In a separate copy of [table publication](../src/object/ordinary.npk), drop the Symbol payload on an edit and run the program below with `--gc-stress -p`. It also prints `0`. Each original prints `42` at both optimization levels.

```js
let s=Symbol("k"),b=Object(s);b.x=1;try{b.valueOf()===s?42:1}catch{0}
```

### Object tags

Run `scripts/test.sh`. The [realm checks](../tests/unit/realms.npk) cover all 13 static descriptors, the two inherited prototype tags and issuing the tag identity before creating Symbol. The [accessor checks](../tests/unit/accessors.npk) cover a self-deleting getter, captured boxes, nested tail calls, dynamic code, thrown values, setter results and recursive native getters. Refuse each reservation and each lower work limit during an update followed by a tag read. Check heap validity and retry on the same program in both collection modes.

Run the following programs separately with `--gc-stress --stats -p` on both builds. At the exact limits and with both raised by one expect `42`, one collection per request, identical counters and zero live cells. Hold the other limit fixed while reducing the work allowance to every smaller value. Repeat for heap limits from zero in steps of 17 and one byte below the peak. Every refusal must exit 6 with LimitError, empty stdout and zero live cells. Issuing the tag identity also changes the first-use costs in [primitive boxing](#primitive-boxing), [primitive receivers](#primitive-receivers) and [Symbol conversion](#symbol-wrappers-and-conversion-hooks).

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Computed own tag | 1,470 | 25,372 | 141 |
| Inherited tag | 1,469 | 25,264 | 137 |
| First BigInt tag without the Symbol function | 565 | 13,006 | 71 |

```js
let b=Object();b[Symbol.toStringTag]='Wid'+'get';b.toString()==='[object Widget]'?42:0

Object.prototype[Symbol.toStringTag]='Box';Object().toString()==='[object Box]'?42:0

let p=(1n).constructor.prototype;p.tag=Object.prototype.toString;(1n).tag()==='[object BigInt]'?42:0
```

Run `python3 -B tests/cli/differential.py` for 1,264 [object tag cases](../tests/cli/differential.py), including indexed objects, wrapper prototypes, edits in strict code and non-string tags whose conversion would have observable effects. Run `python3 -B tests/cli/session_matrix.py` for [52 identity sequences and 512 getter sequences](../tests/cli/session_matrix.py). Each script runs after collection.

For a primitive using a borrowed method, [ECMA-262 section 20.1.3.6](https://262.ecma-international.org/17.0/#sec-object.prototype.tostring) boxes the receiver in step 3 and uses that object for Get in step 15. The reference below prints `number true` on Node.js v22.22.1. The required result is `object false`. The matrix checks this receiver observation separately in 32 sequences. It compares the payload, getter effects and other results directly. The [native check](../tests/unit/accessors.npk) defines the accessor through a descriptor until JavaScript gains `Object.defineProperty`.

```js
let seen
Object.defineProperty(Object.prototype, Symbol.toStringTag, {
    get() { "use strict"; seen = this; return "Widget" },
    configurable: true
})
Number.prototype.tag = Object.prototype.toString
;(42).tag()
console.log(typeof seen, seen === 42)
```

For a negative control, make [tag lookup](../src/vm/tags.npk) use the fallback when the receiver lacks an own tag. The second budget program then returns `0`. In a separate copy, apply the [early left conversion fault](#ordinary-object-conversion) in lowering. For the script below, the original returns `42` and the fault returns `1` at both optimization levels.

```js
let n=0,o=Object(),t=Symbol.toPrimitive;o[t]=()=>++n;o+(o[t]=()=>42,0)
```

### Object literals

Run `scripts/test.sh`. The [literal fixture](../tests/unit/literals.npk) checks verifier targets and heights, attempts to replace allocation or key preparation with unrelated instructions, and rejects a nonzero operand before dispatch. It also installs a throwing setter on `Object.prototype` before evaluating a strict literal. After collection, check the order of two indices, two names and a Symbol. Check every descriptor and the overwritten value. The [trace check](../tests/cli/tracing.py) confirms allocation before the key's branch and conversion before the value. The [CLI cases](../tests/cli/literals.py) include the [expression tree demo](../examples/expression-tree.js) with and without forced collection.

The [source sweeps](../tests/unit/eval_source.npk) refuse each allocation, work cutoff and the last byte of compiled code during key conversion and value evaluation in separate programs. Each program compiles a single new script so a code-size refusal can be checked against the original registry size. The second CLI program below combines both compilations. Run each with `--gc-stress --stats -p` in both builds. With `--work-limit` and `--heap-bytes` at the measured limits, then with both raised by one, require `42`, one collection per reservation, identical counters and zero final live cells.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Shorthand | 268 | 6,884 | 46 |
| Computed key and nested value | 383 | 11,816 | 67 |
| Duplicate Symbol key and null prototype | 1,345 | 25,330 | 141 |

```js
let x=2;({base:40,x}).base+x

let k={toString:()=>eval("'ba'+'se'")};let a={__proto__:{n:2},[k]:eval('({x:40})')};a.base.x+a.n

let k=Symbol();let a={[k]:1,__proto__:null,[k]:42};a[k]
```

Hold one limit fixed at the table value. Try every lower work limit, then every lower heap limit starting at zero in steps of 17 plus one byte below the peak. All 4,589 refusals per build must exit 6 with LimitError, empty stdout and zero final live cells.

Run `python3 -B tests/cli/differential.py` for 1,472 [object literal programs](../tests/cli/differential.py). They compare output, error classes and effects during key conversion and initialization. Run `python3 -B tests/cli/session_matrix.py` for 512 [literal sequences](../tests/cli/session_matrix.py) with inherited accessors. After deleting an own property, a read or assignment can invoke a prototype accessor with the original receiver.

Verify two faults separately in disposable source copies using the fourth and fifth cases in [literals.py](../tests/cli/literals.py). Disable prototype recognition in [lowering](../src/code/lower.npk) only. The inherited read changes from `42` to `undefined`. In a fresh copy, defer object keys at `LiteralKey` and instead request string-hint [conversion](../src/vm/primitive.npk) on the key below the initializer at `DefineData`. The value expression reads `o.t` before the hook runs. The result changes from `42` to `NaN`. Check both optimization levels under forced collection.

### Object methods and accessors

Run `scripts/test.sh`. The [literal checks](../tests/unit/literals.npk) corrupt method and accessor instructions, including a rest parameter presented as a setter. Inspect the resulting property order, flags, callable endpoints and absence of a getter after forced collection in a valid session. Call the inherited or saved functions from later scripts. The [trace test](../tests/cli/tracing.py) checks that definition creates closures without running their bodies. The [source sweeps](../tests/unit/eval_source.npk) exercise a direct eval inside a setter during an inherited compound assignment. Recheck the [stack names](../tests/cli/diagnostics.py) for identifier keys, including a Unicode escape.

Run each program below with `--gc-stress --stats -p` on both builds. At the exact work and heap limits, and with both raised by one, expect `42`, identical counters, one collection per reservation and zero live cells after teardown.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Receiver and argument | 277 | 6,994 | 49 |
| Eval in an inherited setter | 364 | 12,000 | 72 |
| Setter before getter at a Symbol key | 1,383 | 25,332 | 148 |

```js
({n:40,add(x){return this.n+x}}).add(2)

let p={get x(){return this.n},set x(v){this.n=eval('v')}},o={__proto__:p,n:40};o.x+=2;o.x

let k=Symbol();let a={set [k] (v){this.n=v},get [k] (){return this.n}};a[k]=42;a[k]
```

Hold one limit at its boundary and try every smaller work limit or each smaller heap limit starting at zero in steps of 17 plus the peak minus one. Require exit 6, a LimitError, no stdout and zero live cells on all 4,636 refusals per build.

Run `python3 -B tests/cli/differential.py` for 768 [method signatures and 2,688 evaluation cases](../tests/cli/differential.py). The null prototype isolates deletion of an own `__proto__` from Node.js's inherited legacy accessor. Node.js v22.22.1 accepts `set x(v,){}`. [PropertySetParameterList](https://262.ecma-international.org/17.0/#sec-method-definitions) permits a single formal parameter. Keep the trailing comma rejection in the independent [CLI checks](../tests/cli/literals.py). Run `python3 -B tests/cli/session_matrix.py` for 384 [seven-script sequences](../tests/cli/session_matrix.py) with both endpoint orders, direct or evaluated definitions, own and inherited properties, string, numeric and Symbol keys.

Check the following controls under forced collection at O0 and O2. Each returns `42`. In separate disposable copies, change the [setter definition](../src/vm/elements.npk) to pass an explicit undefined getter as well, then remove `&& !l.method` from [constructor_layout](../src/resolve/layout.npk). The first fault changes the first result to `undefined`. The second allows construction with the method and changes the second result to `[Object]` on both builds.

```js
let o={get x(){return this.n},set x(v){this.n=v}};o.x=42;o.x

let o={m(){return this.n},n:42};try{new o.m()}catch{o.m()}
```

### Object spread

Run `scripts/test.sh`. The [literal checks](../tests/unit/literals.npk) verify that the instruction consumes one source above the unfinished object, reject an ordinary value or a pending key as the destination and check the copied keys and descriptors after collection. A non-enumerable throwing getter and an inherited throwing setter must stay silent. The [trace](../tests/cli/tracing.py) shows one spread across the getter call. An [uncaught getter](../tests/cli/diagnostics.py) points back to the three dots. [Source sweeps](../tests/unit/eval_source.npk) refuse each work allowance and allocation, including a getter that deletes a computed property, clears the key binding and enters eval. The suspended snapshot must keep that key live.

Run each script with `--gc-stress --stats -p` at O0 and O2. Expect `42`, one collection per reservation and zero live cells after teardown. Repeat with `--work-limit` and `--heap-bytes` set to the measured limits, then both raised by one. The counters must match.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Deleted key and direct eval | 360 | 12,112 | 68 |
| Virtual String indices | 602 | 13,988 | 95 |
| Getter at a Symbol key | 1,351 | 25,330 | 145 |
| Sparse rest array | 308 | 7,058 | 52 |

```js
let k='y'+'z',a={get x(){delete this[k];k=null;return eval('40')},[k]:1,z:2};let b={...a};b.x+b.z

let a={...eval("'42'")};+(a[0]+a[1])

let s=Symbol(),a={get [s](){return 40}};({...a})[s]+2

function f(...r){delete r[0];r[4294967294]=42;return {...r}[4294967294]}f(0)
```

Hold one limit at its boundary. Try every smaller work allowance, then each smaller heap allowance from zero in steps of 17 plus one byte below peak. All 6,067 refusals per build must exit 6 with LimitError, no stdout and zero final live cells.

Run `python3 -B tests/cli/differential.py` for 1,792 [spread programs](../tests/cli/differential.py) including mutations, integer boundaries, Symbols, repeated spreads and abrupt exits. Run `python3 -B tests/cli/session_matrix.py` for 384 [cross-script copies](../tests/cli/session_matrix.py) with direct and evaluated definitions. After changing the source again, check both the saved target and the getter count.

Try these faults in separate disposable copies. Each [control](../tests/cli/literals.py) returns `42` under forced collection. In [spread_object](../src/vm/spread.npk), use the live `own_key` path for every key. The first program then returns `40` because the getter added `z`. In [read_enumerable](../src/object/property_read.npk), skip only missing descriptors. The second program then returns `0` because the copy includes the hidden length. Reproduce both changes at O0 and O2.

```js
let a={get x(){delete this.y;this.z=7;return 40},y:1};let b={...a};b.x+("y" in b||"z" in b?0:2)

let s=Object('4');s.x=2;let a={...s};'length' in a?0:+(a[0]+a.x)
```

### Array literals

Run `scripts/test.sh`. The [parser fixture](../tests/unit/expressions.npk) nests an array inside arguments. The [literal fixture](../tests/unit/literals.npk) checks the count, indices, length and marker chain for `[,40,,2,,]`. Reject bad counts, repeated or decreasing indices, indices beyond the length, missing markers and operations on protected values. After collection, check exact sparse storage and the difference between missing and present undefined. Read the nested values again in a later script.

The [trace](../tests/cli/tracing.py) preserves the first element across a conditional in the second. The [uncaught throw](../tests/cli/diagnostics.py) points to the initializer call. The following log must never run. The [source sweeps](../tests/unit/eval_source.npk) interrupt a nested literal at each guest reservation and work cutoff and check the limit on code growth. A retry on the same heap must still produce `42` after restoring the resource.

The [CLI checks](../tests/cli/arrays.py) compare statistics before and after inserting 16,384 leading holes into three arrays. All counters must stay identical. A dense literal with 4,096 entries also requires just one guest reservation. Run [the route finder](../examples/routes.js) on Node.js and both builds. The free transfer via Pier and Orchard brings the fare to Museum down from 12 to 5. Island remains unreachable.

Run these scripts individually with `--gc-stress --stats -p`. Expect `42`, one collection per request and zero live cells at teardown on both builds.

| Program | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| Hole and explicit undefined | 35 | 324 | 3 |
| Nested literal in eval | 288 | 7,140 | 51 |
| Abrupt initializer | 40 | 700 | 7 |
| Highest array index | 58 | 364 | 4 |

```js
let a=[,undefined,];a.length===2&&!(0 in a)&&1 in a?42:0

let a=[{x:40},,eval('[,2]')];a[0].x+a[2][1]

let a=[41],n=0;try{a=[++n,missing,++n]}catch{}a[0]+n

let a=[];a[4294967294]=42;a.length===4294967295?a[4294967294]:0
```

Set `--work-limit` and `--heap-bytes` to the measured boundaries, then raise both by one. All counters must match the original run. Hold the heap at peak and reduce work to each value down to zero. Hold work at its boundary and test heap budgets from zero in steps of 17 below peak, plus one byte below peak. All 928 refusals per build must exit 6 with LimitError, no stdout and zero final live cells.

For negative controls use two separate copies of [lowering](../src/code/lower.npk). First emit `Undefined` for a hole and let it fall through to `ArrayItem`. The first script must change from `42` to `0`. Then set the `EndArray` operand to the opening count. The control `let a=[42,,];a.length===2?a[0]:0` must also change from `42` to `0`. Confirm both at O0 and O2.

Run `python3 -B tests/cli/differential.py` for 2,560 [array comparisons](../tests/cli/differential.py) with Node.js. Check presence, reads, object spread, side effects and errors, including across eval. Run `python3 -B tests/cli/session_matrix.py` for 512 [sequences](../tests/cli/session_matrix.py) retaining or replacing arrays across scripts and collections. Check length and surviving properties even after an abrupt initializer or failed length assignment.

### Array properties

Run `scripts/test.sh`. The [literal tests](../tests/unit/literals.npk) collect an array with a Symbol and two named properties and check the order in an object copy after deletion and recreation. They inject `length` and an index into the named table separately. Each must fail verification until removed. The [accessor tests](../tests/unit/accessors.npk) install a getter and setter on an inherited index. Reading a hole invokes the getter. Writing through the setter can create the array's first name without filling the hole. A separate test replaces an enumerable name with a getter. It changes a previously copied index, removes a later name, adds another and calls eval. Verify the snapshot, receiver and values after collection.

Run each source independently with `--gc-stress --stats -p`. Require `42`, one collection per reservation and no live cells at teardown. Repeat the work and heap sweeps from [array literals](#array-literals). Both builds gave 5,044 clean refusals each. The [source sweeps](../tests/unit/eval_source.npk) also inject a failure at each reservation of the first program, check code limits and retry on the same heap.

| Source | Work | Peak bytes | Reservations |
| --- | ---: | ---: | ---: |
| `let a=[40];a['x'+'y']=eval('2');a[7]=0;a.length=1;a[0]+a.xy` | 300 | 7,104 | 56 |
| `let a=[40],k=Symbol();a[k]=2;let b={...a};b[0]+b[k]` | 1,372 | 25,394 | 147 |
| `let a=[];a.x=40;with(a){x+=(delete x,eval('2'))}a.x` | 325 | 7,270 | 57 |
| `let a=[];a[4294967295]=42;a.length===0?a[4294967295]:0` | 302 | 6,802 | 46 |

For sustained pressure, pass this script to `-p` with `--stats --heap-bytes 12288` and then repeat with `--gc-stress`. Expect `42` and zero live cells after teardown. The array retains a self-reference while its index vector and named table change independently. O0 and O2 peaked at 11,732 bytes with 71 retries under pressure. Forced collection peaked at 7,176 bytes with all 10,048 requests collected.

```js
let a=[40];for(let i=0;i<1000;i++){a.self=a;a['key'+i]=2;delete a['key'+i];a[3]=a;a.length=1}a.self[0]+a.length+1
```

For a negative control in a disposable copy, change the Number bound in [element_key](../src/vm/elements.npk) from `< 4294967295.0f64` to `<= 4294967295.0f64`. The last probe must fail. O0 and O2 both exited 70 with `invalid indexed write` in the faulty copy. The [CLI checks](../tests/cli/arrays.py) also cover the adjacent index, decimal strings, negative zero and BigInts.

The optional [comparison](../tests/cli/differential.py) runs 2,048 array property cases and 576 `with` cases. The latter include escaped names, the initial exclusions, closures and direct eval. Run the [session matrix](../tests/cli/session_matrix.py) for 512 more sequences of seven scripts. A failed edit must preserve the original data across collection.

#### A saved with binding

Check these three results independently. [Compound assignment](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html#sec-assignment-operators-runtime-semantics-evaluation) selects the reference before evaluating its right side. [PutValue](https://tc39.es/ecma262/multipage/ecmascript-data-types-and-values.html#sec-putvalue) uses that reference. The object environment's [SetMutableBinding](https://tc39.es/ecma262/multipage/executable-code-and-execution-contexts.html#sec-object-environment-records-setmutablebinding-n-v-s) checks the property again. The sloppy write recreates it on the array. The strict closure and strict eval must throw ReferenceError if the property has vanished. All three leave the outer `x` alone. Both builds return `42` for each program. Node.js v22.22.1 returns `0`.

```js
let a=[],x=8;a.x=40;with(a){x+=(delete a.x,2)}x===8?a.x:0

let a=[],x=7;a.x=40;with(a){try{(function(){'use strict';x+=(delete a.x,2)})();0}catch(e){'x' in a?0:x+35}}

let a=[],x=7;a.x=40;with(a){try{eval("'use strict';x+=(delete a.x,2)");0}catch(e){'x' in a?0:x+35}}
```

### Array descriptors

Run `scripts/test.sh`. The [native fixture](../tests/unit/array_descriptors.npk) runs with normal collection and with collection before every reservation. It checks holes, default attributes, frozen values, key order, a non-extensible array with and without a named table, and the different results of assignment and definition. An array held only in a native local must survive replacing a Symbol property in an existing table. Removing the receiver from the roots for that edit made the stress test exit 28.

Protect index 1 in `[40,1,2,3]`. Request length zero and `writable: false`. Three work units visit 3, 2 and 1. Two more copy the surviving entries. Refuse budgets zero through four and inject failure at the next reservation with budget five. After each refusal, verify and collect the original four entries, byte charge and writable length. With enough resources require a false result, entries 0 and 1 and a read-only length of two. Separate scripts check sloppy and strict assignments and a double conversion which reinserts an element while shrinking.

As a negative control, in a disposable copy of [define_length](../src/heap/indexed.npk) replace `count = j + 1i64` with `count = j` in the protected-index branch. The standalone fixture returned 0 on both clean builds and 34 on both faulty builds. The faulty copy incorrectly finished with only four work units because it dropped the protected index. Skipping the cutoff loop in that disposable copy also gave exit 3 on both builds, at the separate check of the surviving prefix.

Refuse the two reservations for an accessor separately. The old data value must survive. Check the getter receiver through direct eval, a method returned by a getter, a setter update, conversion back to data and an exception at index 4,294,967,294. During spread the first getter deletes itself, a later index, a string and a Symbol. It changes another value and adds two keys. Copy only the surviving original keys at their current values.

Run `python3 -B tests/cli/session_matrix.py`. The [probe](../tests/unit/sessionprobe.npk) installs one of eight initial states. The [reference](../tests/cli/session_matrix.py) uses Object methods. Apply 16 edits with and without strict mode, directly and in eval. Across 512 sessions compare the result or exception, length, first value, presence of index 1 before and after copying, the value at index 1 and the number of calls to guest code.

The [definition tests](#defining-a-property) replay the first four controls. With [integrity methods](#object-integrity), all five return `42` in Node.js v22.22.1 and at both optimization levels with and without forced collection.

```sh
build/O2/npkjs -p 'let a=[40,1,2,3];Object.defineProperty(a,"1",{configurable:false});a.length=0;2 in a||3 in a?0:a.length+a[0]'
build/O2/npkjs -p 'let a=[40,,];Object.defineProperty(a,"length",{writable:false});a[1]=2;a[2]=99;a.length=0;a.length===2&&!(2 in a)?a[0]+a[1]:0'
build/O2/npkjs -p 'let a=[0,1,2];Object.defineProperty(a,"1",{configurable:false});try{Object.defineProperty(a,"length",{value:0,writable:false})}catch(e){a[2]=0;a.length===2&&!(2 in a)?42:0}'
build/O2/npkjs -p 'let a=[40];Object.defineProperty(a,"1",{get(){return this[0]},enumerable:true});let b={...a};b[1]+a.length'
build/O2/npkjs -p 'let a=[40];Object.preventExtensions(a);a[0]=42;a[1]=2;a.x=1;1 in a||"x" in a?0:a[0]'
```

### Array constructor and prototype

Run `scripts/test.sh`. The [realm fixture](../tests/unit/realms.npk) creates receivers with their own named tables before either session references `Array`. Change the shared names and indices in one session, replace the global and verify that the other session sees none of the edits. At each allocation and work cutoff in [array_constructor](../src/vm/realm.npk), require unpublished array and iterator intrinsics and the original root count. Collect back to the starting live count plus any newly issued well-known symbols and their descriptions. Verify the heap and retry in the same realm. Deleting the reverse link must survive collection and a second request for the constructor.

The [descriptor fixture](../tests/unit/array_descriptors.npk) locks the receiver's length and prevents extensions. Read a getter through a hole, reject strict assignment without a setter and then install one. The setter deletes itself and uses direct eval to update an existing property on the receiver. Check that the length and the hole survive, a separate inherited read-only index blocks shadowing and an inherited tag getter sees the same receiver. The [eval sweep](../tests/unit/eval_source.npk) also installs a prototype name from guest code after the receiver has its own table.

The [differential matrix](../tests/cli/differential.py) adds 1,280 prototype edits across five ways to create an array and 256 constructor cases covering calls, construction and the inherited constructor. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences. Save an array and a named property, install an inherited key in the next script and edit one or both arrays directly or through eval. Compare the resulting length, both values and presence in an object copy.

Run each source with `--gc-stress --stats -p`. Both builds returned `42` with a collection per request. Repeat at the exact work and byte limits and with both increased by one. Hold bytes at the peak and try each smaller work limit. Then hold work at its measured value and try byte limits from zero in steps of 17 through peak minus two, plus peak minus one. Both builds gave 5,947 refusals each after installing the iterator methods with exit 6, `LimitError`, empty stdout and zero live bytes after collection.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let a=[40];a.x=1;eval('Array.prototype.n=1');a[0]+a.x+a.n` | 707 | 15,190 | 106 |
| `Array.prototype.f=function(){return this[0]+2};let a=[40];a.label=1;a.f()` | 660 | 14,784 | 104 |
| `let a=new Array(4294967295);a.length===4294967295&&!(0 in a)?42:0` | 596 | 13,828 | 91 |
| `let a=Array(40,2);a[0]+a[1]` | 577 | 14,020 | 95 |

For an unscored [Test262](../tests/test262/README.md) check select manifest entries directly under `test/built-ins/Array/`, excluding subdirectories. Use [read_sources](../tests/test262/corpus.py) on those 50 paths and their [harness dependencies](../tests/test262/runner.py). For each script send the output of `variant_source` to `--check -`. Both builds accepted all 100 variants. Run [run_variant](../tests/test262/runner.py) with the [Script adapter](../tests/test262/execute_adapter.py) and run each helper alone with `--gc-stress -`. See [guest function properties](#guest-function-properties) for the current harness results. Leave the [execution baseline](../tests/test262/execute-baseline.json) unchanged.

In [the original implementation](https://github.com/shaglama/npkjs/pull/89), the negative control skipped the shared array whenever the receiver had its own named table. To replay it in `realm_lookup`, require `(raw array_names(h, tail)).kind == ValueKind.Missing` before searching the shared array. The second source changed from `42` to exit 1 with `TypeError: value is not callable` on both builds. An unrelated own property hid the inherited method.

### Arrays as prototypes

Run `scripts/test.sh`. The [realm fixture](../tests/unit/realms.npk) checks the attributes, name and arity of `Array.isArray` within the bootstrap failure sweeps. The [descriptor fixture](../tests/unit/array_descriptors.npk) tests an ordinary child inheriting a getter and setter through a second ordinary object. The setter removes the parent's accessor and updates the child through eval. Check strict and sloppy writes through a locked length and a read-only index. A throwing tag getter must run for `Object.prototype.toString` and stay untouched by `Array.isArray`.

In the [depth fixture](../tests/unit/ordinary_tests.npk), attach an array to the bottom of a chain of 4,097 ordinary objects. Attempt to make the top object the bottom object's prototype. Require false, then collect with only the top and a search key rooted. Require the array at the far end to survive, a missing name to remain absent and index zero to yield `42`. The separate deliberately corrupted cycle must still fail verification.

The [differential comparison](../tests/cli/differential.py) includes 1,024 writes and deletions with one or two ordinary objects above the array, plus 64 calls to `Array.isArray`. In [the session comparison](../tests/cli/session_matrix.py), run 512 sequences that publish an inherited property in a later script, then remove an override after observing the object copy. In 512 more, use the eight native array descriptor configurations as prototypes. Start the child at 5 and the parent at 40 for index zero. Compare both after reading or updating the inherited getter and setter. Include strict and non-strict execution both directly and in eval.

Repeat the unscored [Test262 checks](#array-constructor-and-prototype) under `test/built-ins/Array/isArray/`. All 58 variants across 29 files parsed on both builds. See the [harness replay](#guest-function-properties) for execution. Keep these execution cases pending.

Repeat the [work and heap checks](#array-constructor-and-prototype) with these sources. The [native eval sweep](../tests/unit/eval_source.npk) also retries the first source after injected failures. Each build produced `42` at the measured limits and 5,853 clean refusals below them.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let o={__proto__:[40]};o[0]+=eval('o.constructor.isArray(o)?0:2');o[0]` | 697 | 14,342 | 103 |
| `let p=[40],o={__proto__:p};o[0]+=2;p[0]===40&&delete o[0]?o[0]+2:0` | 290 | 6,834 | 45 |
| `let p=[40],o={__proto__:p};o.length=2;let b={...o};delete o.length&&o.length===1?b.length+p[0]:0` | 314 | 6,898 | 47 |
| `let p=[40],o={__proto__:p,x:2};p[Symbol.toPrimitive]=function(){return this[0]+this.x};+o` | 1,419 | 25,108 | 143 |

In a disposable copy of [set_element](../src/vm/elements.npk), pass the immediate array prototype as the receiver of `set_result` when lookup finds a descriptor on it. The second source changed from `42` to `0` on both builds under forced collection. The bad write changed the parent's stored 40.

### Array iterators

Run `scripts/test.sh`. The [realm fixture](../tests/unit/realms.npk) checks the prototype chain, descriptors, method names and arities, the alias at `Symbol.iterator` and retry after every setup refusal. The [ordinary fixture](../tests/unit/ordinary_tests.npk) checks rejection of missing and misdirected cursor handles and an index above the safe integer range. The [descriptor fixture](../tests/unit/array_descriptors.npk) drops the only other reference to an array. An inherited getter shrinks the receiver and reenters through eval. Collect after each script. Require the source to survive the first two steps and its handle to become invalid after exhaustion, while the iterator still returns completed results. The [eval sweep](../tests/unit/eval_source.npk) refuses allocation, work and code growth during the third source below.

The [CLI checks](../tests/cli/iterators.py) exercise holes, live edits, detached methods, spoofed receivers, recursive reads, length coercion, throws, strict tail calls, replacement and deletion. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences over eight native descriptor setups, four methods, eight mutations and both direct and evaluated edits. Read the first element, edit the array, drop the binding and read through exhaustion. Compare getter counts for keys, values and entries.

The [differential matrix](../tests/cli/differential.py) adds 768 live mutation cases and 192 borrowed calls comparing length and index getter effects. For ordinary objects stop the comparison at exhaustion. In `let n=0,i={get length(){n++;return 0},v:[].values}.v();i.next();i.next();n`, Node.js v22.22.1 reports `2`. [Steps 5 and 10 of next](https://262.ecma-international.org/17.0/#sec-%arrayiteratorprototype%.next) require `1`. Both builds check this independently. A second CLI control throws on any extra length read.

Repeat the [work and heap checks](#array-constructor-and-prototype) for these four programs. Both builds returned `42` at the measured limits and gave 8,178 clean refusals below them.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let a=[40],it=a.values();let x=it.next().value;a[1]=2;x+it.next().value` | 673 | 14,566 | 106 |
| `let a=[40],it=a[Symbol.iterator]();let x=it.next().value;a.length=0;let done=it.next().done;a[0]=1;done&&it.next().done?x+2:0` | 1,785 | 27,760 | 197 |
| `let i={length:{valueOf(){return 1}},get 0(){return eval('42')},v:[].entries}.v();i.next().value[1]` | 726 | 15,054 | 122 |
| `let i={length:2,get 0(){throw 40},1:2,v:[].values}.v();try{i.next()}catch(e){e+i.next().value}` | 727 | 15,068 | 112 |

To exercise a sustained run, pass `--gc-stress --stats --work-limit 100000 -p 'let i={length:Infinity,v:[].values}.v();while(!i.next().done){}'`. Both builds stopped at the work limit with exit 6, empty stdout, 11,477 collections, a peak of 14,744 bytes and zero live bytes at teardown.

In a disposable copy, add a snapshot field to [IteratorCursor](../src/heap/slots.npk). Record `array_length(h, source)` before storing the new cursor in [iterator_object](../src/object/ordinary.npk). In [advance_iteration](../src/vm/iteration.npk), compare the index to that snapshot. The first source changed from `42` to `NaN` under forced collection in both builds.

Repeat the unscored [Test262 checks](#array-constructor-and-prototype) for `test/built-ins/ArrayIteratorPrototype/` and the `entries`, `keys`, `values` and `Symbol.iterator` directories under `test/built-ins/Array/prototype/`. Both builds accepted 120 of 122 variants from 65 files. The two variants of `entries/resizable-buffer.js` stopped at a binding pattern. Leave destructuring to 05.08. Track execution with the [other harness cases](#guest-function-properties).

### Array spread

Run `scripts/test.sh`. The [literal fixtures](../tests/unit/literals.npk) reject mixed fixed and dynamic markers, a missing input and a jump over an entire item. They collect with only the builder retaining the first element, refuse growth and final compaction, verify the original charge, retry and check the maximum array length. An inherited throwing setter at index zero must stay silent. The [eval sweeps](../tests/unit/eval_source.npk) use the third source below. Refuse every guest allocation, work cutoff and final byte of code in both collection modes. Check that no builder survives dispatch and that retry produces `42`.

The [CLI checks](../tests/cli/arrays.py) cover overridden methods, changing length, getters at every step, reentry, nested literals, thrown values and exhaustion. Check that a returning or throwing iterator step never reads `return`. The [trace check](../tests/cli/tracing.py) counts one `SpreadArray` for multiple yields, then checks the next branch height. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences across eight sets of array descriptors, four sources, eight mutations and direct or evaluated spreads. Drop the original binding before observing the copy. The [differential matrix](../tests/cli/differential.py) adds 512 array cases and 512 custom iterator cases. Compare the complete effect log, both receivers and any thrown error.

Repeat the [resource checks](#array-constructor-and-prototype) with these sources. Each must give `42` at its measured limits. Both builds gave 9,179 clean refusals each below the limits.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let a=[,42];let b=[...a];0 in b?b[1]:0` | 697 | 14,222 | 110 |
| `let a=[...[],...[1,2],,...[40],,];a.length===5&&!(2 in a)&&!(4 in a)?a[1]+a[3]:0` | 852 | 14,270 | 133 |
| `let a=[{x:40},...{[Symbol.iterator](){return {n:0,next(){return {done:this.n++>0,get value(){return eval('2')}}}}}},0];a[0].x+a[1]` | 1,551 | 25,554 | 176 |
| `let i={next(){throw 42},[Symbol.iterator](){return this}},a=[0];try{a=[{x:1},...i,a[0]++]}catch(e){e+a[0]}` | 1,416 | 25,116 | 148 |

Run `[...[1,2,3]]` with `--stats --gc-stress -p`. Add 16,384 commas before the spread or after the last item separator. All three cases consumed 733 work units, 12 instructions, 14,254 peak bytes and 115 reservations. The [fixed literal checks](#array-literals) still require just one reservation.

For an unbounded source use `--work-limit 4096 --stats -p 'let i={next(){return this},[Symbol.iterator](){return this}};[...i]'`. Require exit 6 with a work diagnostic and empty stdout, including with `--gc-stress`. Check a large finite source with `let i={n:0,[Symbol.iterator](){return this},next(){return {done:this.n===8193,value:this.n++}}};let a=[...i];a.length===8193?a[42]:0`. With ordinary collection the 1 MiB heap refused growth and the 2 MiB heap returned `42`. Check zero live bytes after collection in each run.

For a negative control in a disposable copy, change [append_array](../src/heap/array_build.npk) to call `array_gap(h, 1i64)` instead of storing a yielded `undefined`. The first source changed from `42` to `0` under forced collection at both optimization levels.

### String iterators

Run `scripts/test.sh`. The [realm fixture](../tests/unit/realms.npk) checks both initialization orders, method descriptors and retry after each allocation failure and work cutoff. The [heap checks](../tests/unit/ordinary_tests.npk) reject a cursor between two paired surrogates, past the end or pointing to an object. The [session fixture](../tests/unit/array_descriptors.npk) retains a concatenated string through its iterator alone, changes public properties and checks that the first completed step releases the string.

The [CLI cases](../tests/cli/iterators.py) exercise borrowing, wrong receivers even after exhaustion, conversion effects, thrown values and spread. Run `python3 -B tests/cli/differential.py` for 64 pairs of UTF-16 units across four source forms and two evaluation modes (512 cases), plus 256 conversion cases. Compare the yielded values inside the guest to preserve isolated surrogates. Run `python3 -B tests/cli/session_matrix.py` for 512 additional sequences. Change the binding, prototype or iterator between steps and compare the saved cursor with a new spread.

Repeat the [work and heap checks](#array-constructor-and-prototype) for these sources. The [native sweep](../tests/unit/eval_source.npk) also refuses each reservation for the third source and retries on the same heap. Keep both result keys in the constant pool so stress collection cannot change their allocation counts.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let i='🌍x'[Symbol.iterator]();i.next().value==='🌍'&&i.next().value==='x'&&i.next().done?42:0` | 1,756 | 27,124 | 185 |
| `let a=[...'A🌍\ud800x\udc00'];a.length===5&&a[2]==='\ud800'&&a[4]==='\udc00'?42:0` | 819 | 13,998 | 125 |
| `let x={[Symbol.iterator]:''[Symbol.iterator],toString(){return eval("'🌍42'")}};let i=x[Symbol.iterator](),r=i.next(),a=[...i];r.done||r.value.length!==2?0:+(a[0]+a[1])` | 1,961 | 27,984 | 207 |
| `let k=Symbol.iterator,o={[k]:''[k],get [Symbol.toPrimitive](){throw 42}};try{[...o]}catch(e){e}` | 1,706 | 26,954 | 174 |

Each program returns `42` at the listed limits. Below them, expect 11,899 clean refusals per build. The first use of the String prototype now installs iterator methods. Repeat the [wrapper](#string-exotic-objects), [receiver](#primitive-receivers) and [object spread](#object-spread) checks for another 5,780, 4,887 and 6,067 refusals respectively.

For a negative control, run `let a=[...'🌍'];a.length===1&&a[0]==='🌍'?42:0` under forced collection. In a disposable copy of [string_next](../src/vm/iteration.npk) force a width of two to one before slicing. Both builds changed from `42` to `0`. Also repeat the [partial shrink fault](#array-descriptors) to close 05.04.

### Guest function properties

Run `scripts/test.sh`. The [member checks](../tests/cli/members.py) cover named and computed edits, aliasing, self-references, access through literal children, shadowing, tags, conversion and iteration. Test a non-callable member and a strict write through the inherited `Symbol.hasInstance`. The [accessor fixture](../tests/unit/accessors.npk) installs a getter and setter on Function.prototype after the receiver exists. Collect before the compound update. Its getter must call both the original closure and the second closure held only by a property.

The [storage checks](../tests/unit/ordinary_tests.npk) delete the initial name and inject failure at the first property reservation under forced collection. Check the original byte charge, the single inline length and intact call target. Retry on the same object, delete the last entry, then make the verifier reject an invalid code owner and a context pointing to the function. The [ownership checks](../tests/unit/ownership.npk) also substitute a missing owner ID inside the issued range. Dispatch must reject it before entering the body.

Run `python3 -B tests/cli/differential.py` for 1,024 property edits and 256 conversion programs. Compare the original caller, an inheriting object and a spread copy. Run `python3 -B tests/cli/session_matrix.py` for 512 seven-script sequences with captured state. Replace or delete a property after saving the copy. Check both calls and the original counter across collections. Repeat the [descriptor](../tests/unit/descriptor_model.py) and [property](../tests/unit/property_model.py) models after changes to storage.

Repeat the [resource checks](#array-constructor-and-prototype) at O0 and O2. Require `42` at the listed limits, and 7,404 clean refusals per build below the limits. The third program materializes the [constructor prototype](#constructor-prototypes) when it first writes `f.x`. The [native sweeps](../tests/unit/eval_source.npk) also refuse each allocation of the first program and retry on the same heap.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let f=(x=>()=>x)(40);f.g=eval('(x=>()=>x)(2)');let n=f.g();delete f.g;f()+n` | 347 | 7,574 | 68 |
| `let k=Symbol(),f=()=>0;f[k]=42;let a={...f};delete f[k];k in f?0:a[k]` | 1,390 | 25,394 | 145 |
| `function f(){}Function.prototype.x=40;f.x+=2;let x=f.x;delete f.x;f.x===40?x:0` | 369 | 7,870 | 53 |
| `let f=()=>42;f[Symbol.toPrimitive]=function(){return this()};+f` | 1,404 | 25,266 | 144 |

For a negative control, run `function f(){return 42}f.x=1;typeof f==='function'?f():0` with `--gc-stress -p`. In a disposable copy of [first_table](../src/object/ordinary.npk), clear `header.data` to `ObjectData.None` immediately before publishing the nonempty table. This loses the call target and changes the result from `42` to `0`.

Repeat the unscored Array, Array.isArray and Array iterator selections above, plus all variants under `test/built-ins/StringIteratorPrototype/` and `test/built-ins/String/prototype/Symbol.iterator/`. Run the original helpers in their [specified order](../tests/test262/runner.py). The first helper, `assert.js`, now loads. Append these checks to that helper alone and run the combined source with `--gc-stress -p`. Expect `42`.

```js
assert.sameValue(6*7,42)
assert.notSameValue(0,-0)
assert.sameValue(NaN,NaN)
assert.sameValue([..."🌍"].length,1)
42
```

The unmodified adapter reported Unsupported at harness index 1 for all 306 variants across 157 files on both builds. That helper, `sta.js`, uses `instanceof` at line 14. Run each include separately as well. The same operator occurs in `propertyHelper.js` at line 174 and `resizableArrayBufferUtils.js` at line 95. The first missing global in `testTypedArray.js` is `Float64Array` at line 23. Keep the scored baseline unchanged until the full harness and test bodies run.

### Function length

Run `scripts/test.sh`. The [member cases](../tests/cli/members.py) cover duplicates, defaults, rest, arrows, methods, evaluated and generated functions, strict and sloppy writes, inherited properties and deletion during key conversion or a compound assignment. The [literal fixture](../tests/unit/literals.npk) checks getter and setter lengths directly. The [call](../tests/unit/calls.npk) and [parameter](../tests/unit/parameters.npk) fixtures corrupt ordinary and split layouts. Demand rejection even when the proposed count points to another default.

The [native order test](../tests/unit/ordinary_tests.npk) checks that allocation creates no atom or property vector. Put an index, a name and a Symbol on the closure. Check the five descriptors by position and the spread snapshot after collection. Refuse the reservation that would replace the inline length. Require the old value and order, retry successfully, then delete and recreate it. Recreation puts the length after the other name and before the Symbol.

Run `python3 -B tests/cli/differential.py` for 1,920 programs combining eight parameter lists, five creation paths, four deletion states, six edits and both strictness modes. Run `python3 -B tests/cli/session_matrix.py` for 512 sequences that retain a function and its child across changes to the shared parent. Compare another closure from the same body after those edits.

Repeat the [resource checks](#array-constructor-and-prototype) at both optimization levels. Each program returns `42` at its limits. The four programs gave 3,028 clean refusals per build below the limits. The [native sweeps](../tests/unit/eval_source.npk) also retry the second program after each failed reservation.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function f(a,b=1,...r){}f.length===1?42:0` | 251 | 6,762 | 42 |
| `let f=eval('((x,y,...r)=>x)');f[0]=40;f.x=f;let b={...f};let n=b.x.length;delete f.length;b[0]+n+f.length` | 413 | 7,948 | 60 |
| `let f=(x,y)=>x;delete Function.prototype.length;f.length+=(delete f.length,40);f.length` | 324 | 7,050 | 50 |
| `let f=Function("x","y=2","return x+y");f.length+f(39)` | 333 | 7,174 | 54 |

For a wide count, pipe `function f(`, a comma-separated list repeating `a` and `){}console.log(f.length)` to `--gc-stress --stats -`. Both builds printed 65,535, 65,536, 65,537 and 524,260 for those respective counts. The largest source used 1,048,554 bytes. Each run made 52 requests and peaked at 7,136 guest bytes.

For a negative control, run `function f(a){}delete f.length;f.length===0?42:0` with `--gc-stress -p`. In a disposable copy of [delete_own](../src/object/ordinary.npk) leave the inline length at one during deletion. Both builds changed from `42` to `0`.

### Function names

Run `scripts/test.sh`. Check the [member cases](../tests/cli/members.py) for explicit and inferred names, including parenthesized definitions, logical assignment, defaults, escaped identifiers and an evaluated Unicode name. Verify that assigning an existing closure preserves its name. A computed key with a user-defined conversion must run that conversion exactly once. Include an absent Symbol description, an empty one and a key with a null unit and an isolated surrogate.

The [native tests](../tests/unit/ordinary_tests.npk) check key order and flags, deletion without a read, direct redefinition on a non-extensible function and a failed reservation followed by a retry. Preserve the call target. The [literal fixture](../tests/unit/literals.npk) checks `get x`, `set x` and `set y` after collection and requires rejection of corrupted naming metadata. Run `python3 -B tests/cli/session_matrix.py` for 512 sequences across separately compiled scripts. Drop the key and original object before reading the name. Run [differential comparisons](../tests/cli/differential.py) for 1,536 programs combining eight creation paths, four keys, four deletion states, six edits and both strictness modes.

Repeat the [resource checks](#array-constructor-and-prototype) at both optimization levels. Require `42` at each threshold and 5,214 clean refusals per build below them. The [native sweeps](../tests/unit/eval_source.npk) retry the second program on the same heap after each rejected reservation or work charge.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function f(a,b=1,...r){}f.name==='f'&&f.length===1?42:0` | 265 | 6,764 | 43 |
| `let k=Symbol('run'),m=({[k](){return 42}})[k];k=null;m.x=eval('()=>m()');m.name==='[run]'?m.x():0` | 1,442 | 25,426 | 154 |
| `let f=eval('let exceedinglyLongName=()=>42;exceedinglyLongName');f.name==='exceedinglyLongName'?f():0` | 425 | 7,252 | 52 |
| `let f=Function('return 42');f.name==='anonymous'?f():0` | 336 | 7,150 | 52 |

For a negative control, run `let s=Symbol('work'),o={[s](){}};o[s].name==='[work]'?42:0` with `--gc-stress -p`. In a disposable copy of [key_text](../src/object/function_name.npk) change the opening bracket from unit 91 to 40. Both builds changed from `42` to `0`.

For an unscored syntax check under `test/language/`, select `fn-name-{arrow,cover,fn}.js` in `expressions/assignment` and `statements/{variable,let,const}`. Add `fn-name-lhs-{cover,member}.js` from the assignment directory, `name.js` from `expressions/{arrow-function,function}` and `statements/function`, plus `statements/function/name-unicode.js`. In `expressions/object` add `__proto__-fn-name.js` and the three `method-definition` files `fn-name-fn.js` and `name-name-prop-{string,symbol}.js`. Check both variants of all 22 files. Run the [unmodified harness](#guest-function-properties) separately before considering any execution credit. All 44 parsed on both builds. All 360 variants in the expanded selection reached the unsupported `instanceof` in `sta.js` at harness index 1.

### Constructor prototypes

Run `scripts/test.sh`. The [member cases](../tests/cli/members.py) check the original object, the reverse link, inherited access, reassignment and deletion in both strictness modes. Create two functions from one body and compare their prototypes. Assign a prototype to an arrow and to a concise method and require both construction attempts to throw TypeError.

The [ordinary object tests](../tests/unit/ordinary_tests.npk) require one cell, no atoms and no property vector at creation. Count requests across a presence test, a failed deletion and a rejected descriptor. Check order after adding an index, replacing `length` or `name` and deleting and recreating `name`. Refuse the first read on a non-extensible constructor, then make the descriptor read-only without supplying a value. Require a default object, rejection of a later write and reclamation of the cycle. The [realm test](../tests/unit/realms.npk) saves the prototype in a later script, clears the forward link and original binding, collects, sets a null parent and calls the closure through `constructor`.

Run `python3 -B tests/cli/session_matrix.py` for 512 sequences across separately compiled scripts. Keep the original prototype alive across a direct or evaluated edit. Compare the function, an inheriting object and the saved reverse link. Run the [effect comparisons](../tests/cli/differential.py) for 1,536 programs varying the creation path, earlier property edits, first access, subsequent write or deletion and strictness. Rerun the [descriptor](../tests/unit/descriptor_model.py) and [receiver](../tests/unit/property_model.py) models.

Repeat the [resource checks](#array-constructor-and-prototype) at O0 and O2. Each source returned `42` at its limits. Both builds gave 3,024 clean refusals below the limits. The [native sweeps](../tests/unit/eval_source.npk) retry the first two programs after refusing each reservation, work allowance and code boundary. They exercise the first read and a first write that preserves the prototype.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let F=eval('(function F(){return 42})');let p=F.prototype;F.prototype=0;p.constructor()` | 378 | 7,694 | 57 |
| `let F=function(){return 40};F.x=eval('()=>2');F.prototype.constructor()+F.x()` | 353 | 7,608 | 58 |
| `function F(){}F.prototype=42;F.prototype` | 273 | 6,764 | 44 |
| `let a=()=>0;a.prototype=42;try{new a()}catch(e){a.prototype}` | 296 | 7,150 | 50 |

Check cycle reclamation with `--stats --heap-bytes 16384 -p` on this source. Repeat with `--gc-stress` and with both occurrences of 10000 changed to 100. Each build returned `42` and finished with zero live bytes. Peak usage stayed at 13,852 bytes in normal operation and 7,068 bytes under forced collection for both loop counts.

```js
let i=0;while(i<10000){let f=function(){};if(f.prototype.constructor!==f)throw i;i++}i===10000?42:0
```

For a negative control, run `function F(){}F.prototype.constructor===F?42:0` with `--gc-stress -p`. In a disposable copy of [default_prototype](../src/object/constructor.npk), replace the owner in the `constructor` data property with `UNDEFINED`. Both builds changed from `42` to `0`.

Extend the [unscored Test262 selection](#function-names) with `arrow-function/prototype-rules.js` and `object/method-definition/name-prototype{,-prop}.js` under `test/language/expressions/`. Add `S15.3.5.2_A1_T1.js` and `S15.3.5.2_A1_T2.js` under `test/built-ins/Function/prototype/`. Both builds accepted all ten variants in syntax mode. The unmodified harness stopped at `instanceof` in `sta.js` at index 1 for all 370 variants across 189 files. Leave the scored selections unchanged.

### Guest construction

Run `scripts/test.sh`. The [constructor cases](../tests/cli/constructors.py) exercise both forms of `new`, member targets, argument effects, inherited accessors, mapped arguments, parameter defaults, arrows capturing `this` and generated functions. Check explicit returns of objects, arrays and closures, every primitive kind, throws and `finally` overrides. A non-constructor still evaluates the arguments. Recursion through `return new F()` must hit the depth limit. A strict tail call in the constructor body can go beyond that depth.

The [realm fixture](../tests/unit/realms.npk) keeps a constructor with a captured default across scripts and collects between calls. Replace the parent with null. Check the first receiver’s old parent by identity and the second receiver’s intrinsic Object prototype. Run the [session comparison](../tests/cli/session_matrix.py) for 512 sequences that construct before and after a direct or evaluated property edit. Drop the constructor and compare both results. The [differential checks](../tests/cli/differential.py) add 1,024 programs combining eight bodies, four parent choices, four arguments, four helper outcomes and both strictness modes. Record the getter, constructor and helper effects, the original receiver and the result. Include the [stack trace comparison](../tests/cli/trace_matrix.py) after any frame layout change.

Repeat the [work and heap checks](#array-constructor-and-prototype). Both builds returned `42` at the listed limits with a collection per request. Each build produced 3,564 clean refusals at lower limits. The [native tests](../tests/unit/eval_source.npk) also sweep the first two programs across allocation, work and code limits. Retry after each work or allocation refusal on the same heap.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function F(x=eval('40'),...a){this.x=x+a[0]}new F(undefined,2).x` | 338 | 12,210 | 64 |
| `'use strict';function F(){this.x=42;return g()}function g(){return eval('0')}new F().x` | 328 | 11,788 | 63 |
| `function F(){return {x:42}}new F().x` | 285 | 7,310 | 54 |
| `function F(x){this.x=x;return 0}F.prototype={n:2};let a=new F(40);a.x+a.n` | 328 | 7,440 | 55 |

Run each line below with `--gc-stress --stats --heap-bytes 16384 -p`. Repeat with every 10000 replaced by 100. Both builds returned `42` with zero live bytes after collection. Peak guest bytes stayed at 7,828 for alternating tail calls and 7,630 for repeated construction at both sizes.

```js
'use strict';function F(n){this.x=42;return g(n)}function g(n){return n?(n%2?h.m(n-1):g(n-1)):0}let h={m:g};new F(10000).x
function F(x){this.x=x}let n=0;while(n<10000){let a=new F(n);if(a.x!==n||a.constructor!==F)throw n;n++}n===10000?42:0
```

For wide calls, pipe `function F(x){this.x=x}console.log(new F(42`, enough copies of `,0` to reach the desired argument count, and `).x)` to `--gc-stress --stats -`. Both builds printed `42` for 65,535, 65,536 and 65,537 arguments. Each run used 59 reservations and peaked at 7,748 guest bytes. Each extra argument added three units of work.

For a negative control, run `'use strict';function g(){return 1}function F(){this.x=42;return g()}let a=new F;typeof a==='object'?a.x:0` with `--gc-stress -p`. In a disposable copy of [publish_result](../src/vm/run.npk), overwrite the constructed receiver with every return value, including primitives. Both builds changed from `42` to `0`.

Extend the [unscored Test262 selection](#constructor-prototypes) with the 18 direct children of `test/language/expressions/new/` whose filenames do not start with `spread-`. All 36 syntax variants parsed on both builds. The unmodified harness stopped at `instanceof` in `sta.js` at index 1 for all 406 variants across 207 files on both builds. Keep the scored selections unchanged.

### New target

Run `scripts/test.sh`. The [CLI cases](../tests/cli/constructors.py) check both parse-only and executable source, including escaped words, dead branches, invalid assignments, default expressions, member and call suffixes, tail replacement, nested eval and `Function`. Keep a returned arrow after clearing the original binding and collecting. The [verifier tests](../tests/unit/arrows.npk) inspect the full source span, substitute a more distant binding, remove the owning slot, attach it to an arrow, change a load to a deletion and mark an ordinary script as function eval.

Run the [syntax and effects comparisons](../tests/cli/differential.py) and [session matrix](../tests/cli/session_matrix.py). Of 1,536 syntax cases, 336 parsed and 1,200 were early errors in both builds and Node.js v22.22.1. The 1,024 execution cases combine eight reader expressions, four defaults, four call forms, four edits and both strictness modes. The 512 sessions retain readers from two distinct calls. Collect between scripts and call each reader again after replacing the public bindings.

Repeat the [work and heap checks](#array-constructor-and-prototype). Both builds returned `42` at the listed limits. Each produced 3,582 clean refusals at lower limits.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function F(){return eval('()=>new.target')}let read=new F;read()===F?42:0` | 337 | 12,032 | 67 |
| `function F(x=()=>eval('new.target')){return x}let read=new F;read()===F?42:0` | 335 | 12,024 | 71 |
| `function F(x=new.target){this.n=x===F?42:0}new F().n` | 307 | 7,534 | 54 |
| `function F(){return ()=>new.target}let read=new F;F=null;read().name==='F'?42:0` | 304 | 7,388 | 58 |

The [native sweeps](../tests/unit/eval_source.npk) start after registration of the entry script. For the first two sources, require 318 and 320 work units, 66 and 70 requests and 9,063 and 9,971 retained code bytes respectively. Refuse each reservation, every smaller work allowance and the last byte of retained code. Check retries after work and allocation failures. A function containing a potential direct eval now reserves a target slot. The [eval declaration pressure test](#eval-declarations) needs 32 extra bytes while its second invocation is active.

Run each line with `--gc-stress --stats --heap-bytes 16384 -p`, then replace 10000 with 100. Both builds returned `42` with zero survivors. Peak guest bytes stayed at 7,714 through tail replacement and 11,836 through repeated calls and construction, even with the first arrow still reachable.

```js
'use strict';function F(n){this.n=42;return walk(n,()=>new.target)}function walk(n,get){return n?walk(n-1,get):get()===F?0:{n:0}}new F(10000).n
function F(){return ()=>new.target}let a=new F,n=0;while(n<10000){if(F()()!==undefined||new F()()!==F)throw n;n++}F=null;a().name==='F'?42:0
```

In a disposable copy of [dispatch](../src/vm/run.npk), initialize the target to `undefined` even for `Construct`. The first and third programs both changed from `42` to `0` under forced collection at both optimization levels.

For unscored Test262 syntax checks, select the files under `test/language/` with feature `new.target`, excluding classes, modules, dynamic import, `super` expressions and `value-via-super-*.js`. Add `expressions/new.target/escaped-new.js` and `escaped-target.js`, which lack the feature tag. Apply [variant_source](../tests/test262/runner.py) and run `--check -`. Both builds accepted 30 variants and rejected all 28 parse negatives as SyntaxError. The two `unary-expr.js` variants reached an unsupported async function.

For execution, add the 16 positive files to the [guest construction selection](#guest-construction). The unmodified [adapter](../tests/test262/execute_adapter.py) declined the two async variants before loading the harness. All 436 other variants across the combined 223 files stopped at `instanceof` in `sta.js` at harness index 1 on both builds. Keep this separate from the scored baselines.

### Instance checks

Run `scripts/test.sh`. The [constructor cases](../tests/cli/constructors.py) exercise ordinary checks, custom methods, nullish fallback, primitive candidates, replaced prototypes and throws. The [diagnostics](../tests/cli/diagnostics.py) require a throwing getter and a throwing hook to point back to the whole `instanceof` token. The [trace matrix](../tests/cli/trace_matrix.py) adds 120 call chains that fail when the prototype is missing.

The [native tests](../tests/unit/eval_source.npk) reject an incomplete bytecode sequence, a short stack, an incorrect argument count and jumps into the sequence. The [realm fixture](../tests/unit/realms.npk) checks the locked Symbol property and the method’s name, length, identity and parent. The [accessor fixture](../tests/unit/accessors.npk) installs an inherited `prototype` getter on a callable without an own prototype. Exercise direct eval, a strict return, a primitive result and a throw. Redefine the callable’s own hook through the descriptor API and check when the getter runs.

Run the [effect comparison](../tests/cli/differential.py) and [session matrix](../tests/cli/session_matrix.py). The first 1,024 new programs vary the left value, prototype, right value and strictness. The next 1,024 vary getter and method effects, inheritance and boolean conversion. The 512 sessions retain a candidate while editing the public prototype and a custom hook across separate scripts. Repeat the [descriptor and property comparisons](#array-descriptors).

Repeat the [work and heap checks](#array-constructor-and-prototype). The listed limits returned `42` on both builds. Each build produced 7,990 clean refusals below them.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function F(){}let o=eval('new F');o instanceof F&&o instanceof Object?42:0` | 427 | 12,338 | 67 |
| `let p={get [Symbol.hasInstance](){return eval('x=>x.n===this.n')}};({n:42}) instanceof {__proto__:p,n:42}?42:0` | 1,503 | 25,738 | 163 |
| `function F(){}let p=F.prototype;F.prototype={__proto__:p};new F instanceof Object?42:0` | 417 | 8,040 | 63 |
| `let n=0;try{0 instanceof {get [Symbol.hasInstance](){throw 42}}}catch(e){n=e}n` | 1,417 | 25,642 | 147 |

For the first two sources the native sweeps start after entry registration. They measured 417 and 1,466 work units, 66 and 159 requests and 8,710 and 11,581 retained code bytes. Refuse every smaller work allowance, each reservation and the last code byte. Check heap integrity and retry recoverable refusals on the same heap in both collection modes. In a disposable copy of [the prototype walk](../src/vm/instance.npk), return `JS_NULL` when `state.object_parent` is true. The third source changed from `42` to `0` in both builds under forced collection.

Run the first source below with `--gc-stress --stats --heap-bytes 32768 -p` and the second with `--stats -p`. Repeat with 100 in place of 10000. Both returned `42` with zero survivors. Peak guest bytes stayed at 25,708 for repeated getter calls. Both builds walked the 10,000-link chain without growing the host call stack.

```js
let o={get [Symbol.hasInstance](){return x=>x.n===42}},i=0;while(i<10000){if(!({n:42} instanceof o))throw 0;++i}42
function F(){}let p=F.prototype,a=p;for(let i=0;i<10000;i++)a={__proto__:a};a instanceof F&&a instanceof Object?42:0
```

#### Unscored object execution

Run the [optional probe](../tests/test262/README.md#optional-object-and-function-probe). Extend the [previous selection](#new-target) with all 56 files in `test/language/expressions/instanceof/`, `test/built-ins/Function/prototype/Symbol.hasInstance/` and `test/built-ins/Symbol/hasInstance/`. Both builds accepted the 111 new syntax variants. The execution observations below agreed across builds. The scored baselines are unchanged.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous 223 files | 438 | 120 | 146 | 48 | 120 | 2 | 2 |
| Instance checks | 111 | 45 | 54 | 4 | 8 | 0 | 0 |
| Total | 549 | 165 | 200 | 52 | 128 | 2 | 2 |

All 547 synchronous variants now pass `sta.js`. In helper code, 110 variants stop at `for-in` in `propertyHelper.js` and 18 at `for-of` in `resizableArrayBufferUtils.js`. Two variants of `detach-typedarray-in-progress.js` need `Float64Array` in `testTypedArray.js`. The adapter records these helper throws as infrastructure failures.

For the new selection, 40 mismatches are ReferenceErrors for missing globals or host hooks, including the error constructors and `$262`. The 14 TypeErrors come from missing `Object.defineProperty`, `Object.create` and `Object.getOwnPropertyDescriptor`. The four unsupported test bodies require `bind` or `call`. Rerun after each relevant change and inspect any changed verdict by path and variant.

### Arguments properties

Run `scripts/test.sh`. The [CLI cases](../tests/cli/arguments.py) exercise simple, repeated, default and strict parameters, Symbol identity, conversion, methods, object spread, prototype lookup and deletion. The [native accessor cases](../tests/unit/accessors.npk) check the receiver through inherited getters and setters. During spread an earlier getter changes a recreated `length`, deletes a later Symbol and writes through a mapped index. The copy must keep the previous index value and read the new length.

The [escaped object fixture](../tests/unit/arguments.npk) refuses each reservation for a first named write, collects the heap, checks the sparse storage and retries the same operation on the same object. Its old `length` points to the owner itself. Check both mapping modes, the surviving cell and reclamation of the cycle. The [source sweeps](../tests/unit/eval_source.npk) also exercise a first Symbol write after deletion of `length`. A group of the previous 32-way split timed out under load and took 9.44 seconds in isolation. At that checkpoint, splitting the sweeps into 64 groups retained all cutoffs and the ten-second limit.

Run the [effect comparison](../tests/cli/differential.py) and [session matrix](../tests/cli/session_matrix.py). The 1,024 programs compare the parameter, object, child and spread copy across eight keys and eight edits. The 512 sessions put the arguments object on a constructor’s prototype chain after the function returns. Collect between scripts, then repeat direct and evaluated edits, including a throwing right side. The reference runs in batches of at most 4,096 sessions to bound the number of contexts per Node.js process.

Repeat the [work and heap checks](#array-constructor-and-prototype). Both builds returned `42` at the listed costs with a collection on every request. With the [iterator descriptor](#arguments-iterator), each produced 6,539 clean refusals below those limits.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function f(x){arguments.n=eval('2');arguments[0]=40;return x+arguments.n}f(1)` | 373 | 12,452 | 68 |
| `let k=Symbol();function f(x=0){delete arguments.length;arguments[k]=x;return arguments}let a=f(40);a.length=eval('2');let b={...a};b[k]+b.length` | 1,572 | 26,602 | 173 |
| `function f(){with(arguments){length=(arguments.a=40,2);return length+a}}f(1)` | 402 | 12,618 | 69 |
| `function F(){}function f(x){F.prototype=arguments;arguments.n=2;x=40;let o=new F;return o[0]+o.n}f(1)` | 408 | 12,548 | 71 |

Run each line with `--stats --heap-bytes 32768 -p`. Repeat with `--gc-stress`, then replace both occurrences of 10000 with 100 and repeat both modes. Each run returned `42` with no live cells after teardown. Peak guest bytes stayed constant as the call count grew. The mapped cycle used 27,154 bytes normally and 13,162 under forced collection. The strict cycle used 29,778 and 26,362 respectively.

```js
function f(x){let a=arguments;a.self=a;a.read=()=>x;a[0]=40;a.n=2;return a.read()+a.self.n}let n=0;for(let i=0;i<10000;i++)n+=f(1);n===42*10000?42:0

let k=Symbol();function f(x){'use strict';let a=arguments;delete a.length;a[k]=a;a.length=2;a[0]=0;return x+a[k].length}let n=0;for(let i=0;i<10000;i++)n+=f(40);n===42*10000?42:0
```

In a disposable copy of [indexed storage](../src/heap/indexed.npk), preserve `a.names` only for arrays when `edit_elements` receives a missing table. Run this with forced collection. The index insertion loses the name and returns `0` on both altered builds. Clean builds return `42`.

```js
function f(x){let a=arguments;a.n=2;a[1]=9;x=40;return a.n===2?a[0]+a.n:0}f(1)
```

Run the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe). Extend the [previous selection](#instance-checks) with all 263 files under `test/language/arguments-object/`. Both builds agreed on all observations. The new passes include one negative parse test. The table records the initial arguments selection at [#101](https://github.com/shaglama/npkjs/pull/101). See [arguments callee](#arguments-callee) for the updated results. Keep these results separate from the required execution baseline.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous 279 files | 549 | 165 | 200 | 52 | 128 | 2 | 2 |
| Arguments objects | 460 | 60 | 43 | 208 | 29 | 0 | 120 |
| Total | 1,009 | 225 | 243 | 260 | 157 | 2 | 122 |

Compared with the previous binaries on the same 460 variants, both forms of `S10.6_A2.js` now pass the constructor prototype check. Both forms of `S10.6_A3_T1.js` and `S10.6_A5_T1.js` now reach the missing `Object.prototype.hasOwnProperty` call and throw a test error. The other 454 verdicts stayed the same. Of the 208 unsupported test bodies, 192 stop during parsing and 16 during execution. All 29 unsupported helpers in this group stop in `propertyHelper.js`.

### Arguments descriptors

Run `scripts/test.sh`. Its `objects` group runs [the native fixture](../tests/unit/argument_descriptors.npk) with ordinary and forced collection. Start with a function that returns its arguments and leaves closures to read and write its parameter. Change the entry after return and check the closures independently. The first definition failed on the array-only implementation. In a disposable copy, remove `if (next.writable) { next.value = binding; }` from [`edit_elements`](../src/heap/indexed.npk). Both altered builds reported `arguments descriptor fixture failed` and exited 2. The first definition updates the parameter, but a later write of `42` through the closure leaves the entry at `40`. Clean builds exit zero.

| Change | Required observation |
| --- | --- |
| Change a value or hide a writable entry | Only the last declaration of a repeated name can map, and only when its argument is present. A strict call has independent values. |
| Request a non-writable entry | Snapshot the live value if omitted. An explicit final value reaches both locations before separation. Restoring writability leaves them separate. |
| Refuse a descriptor or fail an allocation | Keep the previous descriptor and the two-way link. Collect and retry on the same escaped object. |
| Replace data with an accessor | Refuse the pair and vector reservations separately before succeeding. A child receives its own getter and setter effects. |
| Spread across a getter | Recheck a deleted later entry, a hidden `length` recreated in the name table and a deleted Symbol. Skip added keys. Propagate a throw at index `4294967294`. |
| Prevent extensions | Permit compatible updates in both storage locations. Reject new keys and recreation after deletion. Exercise a strict write through `with`. |

For the failed data edit, use work allowances of zero and one before refusing the vector reservation. Check the heap and mutate the parameter and entry after each failure. On success store an object whose only incoming reference during the reservation is the proposed descriptor. A separate case creates a name table before the first guest property access and updates the moved `length` through `indexed_define_own`.

Run `python3 -B tests/cli/session_matrix.py`. The [reference](../tests/cli/session_matrix.py) uses `Object.defineProperty` and `Object.preventExtensions` in Node.js. The [Nitpick probe](../tests/unit/sessionprobe.npk) applies the same configurations internally until [05.06](steps/05-objects.md) exposes these methods. Cross simple, duplicate, default and strict signatures with twelve configurations, eight edits, strict and sloppy callers and direct or evaluated edits. Collect between scripts. Compare completion or error, captured parameter, two entries, length, spread result and accessor count. All 1,536 new sessions matched Node.js v22.22.1 on each build. The [array controls](#array-descriptors) still pass.

Repeat the [arguments resource probes and unscored object probe](#arguments-properties). At [the descriptor checkpoint](https://github.com/shaglama/npkjs/pull/102) the four programs kept their work, peak bytes and request counts, with 5,357 clean refusals on each build. Both cycle tests retained the same peak bytes at 100 and 10,000 calls. The 1,009 unscored observations per build were byte-for-byte identical to those from [the previous change](https://github.com/shaglama/npkjs/pull/101).

The [definition tests](#defining-a-property) replay all five controls. Each returns `42` at both levels and in Node.js v22.22.1. They exercise a writable update, an implicit snapshot, an explicit final value, an incompatible definition and a getter that changes the keys during spread.

```sh
build/O2/npkjs -p 'function f(x){Object.defineProperty(arguments,0,{value:40});x+=2;return arguments[0]}f(1)'
build/O2/npkjs -p 'function f(x){x=40;Object.defineProperty(arguments,0,{writable:false});x=2;return arguments[0]+x}f(1)'
build/O2/npkjs -p 'function f(x){Object.defineProperty(arguments,0,{value:40,writable:false});let v=x;x=2;return arguments[0]===v?v+x:0}f(1)'
build/O2/npkjs -p 'function f(x){Object.defineProperty(arguments,0,{configurable:false});try{Object.defineProperty(arguments,0,{value:0,configurable:true})}catch{x+=2;return arguments[0]}}f(40)'
build/O2/npkjs -p 'function f(x){Object.defineProperty(arguments,0,{get(){delete this.length;this.n=1;this.length=2;return 40}});let b={...arguments};return "n" in b?0:b[0]+b.length}f(1)'
```

### Arguments callee

Run `scripts/test.sh`. Before this change, `function f(){return arguments.callee===f?42:0}f()` and a caught read inside `function f(x=1){try{return arguments.callee}catch{return 42}}f()` exited 4 at property access. Both now return `42`. The [CLI tests](../tests/cli/arguments.py) exercise recursion, rebinding, constructors, defaults, inherited access and deletion. [Object environments](../tests/cli/with_scope.py) distinguish reading, assigning and deleting the restricted binding.

The [native checks](../tests/unit/argument_descriptors.npk) test the initial descriptors and their order after recreating `length` and attaching a table to a non-extensible object. An indexed getter deletes and recreates `callee` during object spread. The copy must see its new value and skip the unrelated new key. Verify that strict and non-simple calls share the same locked accessor endpoints across collection and migration. Check the thrower's own attributes and refusal of an incompatible setter. At [the callee checkpoint](https://github.com/shaglama/npkjs/pull/103), the [mapped callback](../tests/unit/arguments.npk) used 56 work units and 12 requests. On a fresh heap, the default-parameter fixture used 41 units and 15 requests, up from 23 and seven. See [the current costs](#arguments-iterator). The first unmapped arguments object creates the thrower. Later calls reuse it.

Run the [session comparison](../tests/cli/session_matrix.py) and [effect comparison](../tests/cli/differential.py). The 512 sessions compare a retained function, an escaped arguments object, a child and a spread copy across seven scripts. The 640 effect programs compare reads, strict writes, deletes, inherited values, exceptions and updates during right-hand evaluation. A further 512 programs resolve `callee` inside `with` and direct eval, including receiver selection for a method call.

The [unmapped arguments algorithm](https://262.ecma-international.org/17.0/#sec-createunmappedargumentsobject) supplies [`%ThrowTypeError%`](https://262.ecma-international.org/17.0/#sec-%throwtypeerror%) as setter. Calling it throws even in sloppy code. Node.js v22.22.1 suppresses this exception in the following cases. Compare them independently. Both npkjs builds must return `42`. The reference returned `0`, `41` and `undefined` respectively.

```js
function f(x=0){return arguments}let a=f();try{a.callee=0}catch{42}

function f(){'use strict';return arguments}let a=f(),o={__proto__:a},n=0;try{o.callee}catch{n+=40}try{o.callee=(n++,7)}catch{n++}n

function f(x=1){let i=0;with(arguments){try{callee=(i=40)}catch{return i+2}}}f()
```

In a disposable copy replace `setter: fn` with `setter: UNDEFINED` in [`initial_member`](../src/heap/indexed.npk). The first control returned `0` on both altered builds with forced collection. The clean binaries returned `42`.

Repeat the [work and heap checks](#array-constructor-and-prototype). Each build returned `42` at these limits under forced collection and produced 3,174 clean refusals below them after the [iterator change](#arguments-iterator).

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function f(x){return arguments.callee===f?x:0}f(42)` | 288 | 7,538 | 55 |
| First restricted setter control above | 318 | 7,786 | 63 |
| `function f(){let a=arguments;delete a.length;a.length=2;a.callee=40;return a.callee+a.length}f()` | 372 | 7,912 | 63 |
| Third restricted setter control above | 359 | 7,902 | 66 |

Run each program separately with `--stats --heap-bytes 32768 -p` and repeat with `--gc-stress`. Replace `10000` throughout with `100` and repeat. All runs returned `42` and reclaimed every cell. At 100 and 10,000 iterations the cycle through the closure peaked at 23,394 bytes normally and 11,882 with forced collection. The repeated setter exceptions peaked at 25,492 and 25,556 bytes respectively in normal mode and 7,914 bytes at both sizes under forced collection.

```js
function make(x){let a;function f(){if(arguments.length)return a.callee===f?x:0;return arguments}a=f();return a}let n=0;for(let i=0;i<10000;i++)n+=make(42).callee(1);n===42*10000?42:0

function f(x=1){return arguments}let n=0;for(let i=0;i<10000;i++){let a=f();try{a.callee=i}catch{n++}}n===10000?42:0
```

Repeat the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) and compare by path and variant with [#102](https://github.com/shaglama/npkjs/pull/102). In both builds the sloppy variants of `10.6-12-1.js`, `S10.6_A3_T3.js`, `S10.6_A3_T4.js` and `S10.6_A4.js` moved from unsupported at runtime to passing. The other 1,005 verdicts stayed the same. The scored baselines are unchanged.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Arguments objects | 460 | 64 | 43 | 204 | 29 | 0 | 120 |
| Full object probe | 1,009 | 229 | 243 | 256 | 157 | 2 | 122 |

### Arguments iterator

Run `scripts/test.sh`. The [CLI cases](../tests/cli/arguments.py) cover both initialization orders, edits to the original function before Array initialization, deletion of both public references, replacement and fallback. Verify that the marker on the original method survives collection with only the realm keeping it alive. The [realm tests](../tests/unit/realms.npk) also refuse each allocation and work charge during setup with a previously allocated values function. Check the bare identity after rollback and the completed method after retry.

In [the native fixture](../tests/unit/argument_descriptors.npk), check descriptor flags, position before new Symbols and position after deletion and recreation. During spread, let an indexed getter recreate the iterator as enumerable while adding another Symbol. Copy only the recreated key and the original index. Replace the method with a getter on a non-extensible object and check reentry, the child receiver, a throw and rejection of recreation. [Deletion tests](../tests/unit/presence.npk) check the iterator edge in isolation. The [eval sweep](../tests/unit/eval_source.npk) replaces the method with its original value and invokes it before the Array prototype has been exposed. Refuse work, allocation and code space, then verify cleanup.

Run `python3 -B tests/cli/session_matrix.py`. The 512 new sequences change both public Array references, collect between scripts and compare fresh arguments, previously created objects, children and copies. The [effect comparison](../tests/cli/differential.py) adds 640 direct and evaluated programs. Compare receiver identity, output, exceptions and both kinds of spread.

The original values function adds one identity per realm. The [mapped callback and default parameter](../tests/unit/arguments.npk) still use 56 and 41 work units. On fresh heaps they need 14 and 17 requests. The [nested arrow](../tests/unit/arrows.npk) now makes 22 requests and the [with deletion](../tests/unit/deletions.npk) makes 16. The [1,000-iteration arrow case](../tests/cli/arrows.py) crosses the 16-cell capacity and grows the table to 32 cells. Its exact minimum rises from 3,272 to 5,344 bytes. Check refusal at 5,343. The [direct eval pressure case](../tests/cli/eval_calls.py) grows by 48 bytes to 10,614. Check both boundaries with normal and forced collection.

Repeat the [work and heap checks](#array-constructor-and-prototype). Before this change each program exited 4 on access to the Symbol. Each now returns `42` under forced collection at the measured limits. Both builds produced 13,634 clean refusals apiece below those limits. The table covers the original identity, a missing method, recreation and inheritance.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let k=Symbol.iterator,v=Array.prototype.values;Array.prototype[k]=0;delete Array.prototype.values;function f(){return arguments}let a=f(42);a[k]===v?a[k]().next().value:0` | 1,846 | 28,376 | 200 |
| `let k=Symbol.iterator;function f(){return arguments}let a=f(1);delete a[k];try{[...a];0}catch{42}` | 1,449 | 25,770 | 155 |
| `let k=Symbol.iterator;function f(){'use strict';return arguments}let a=f(1);delete a[k];a[k]=function(){return [42].values()};let b={...a};b[k]===a[k]?[...a][0]:0` | 1,924 | 29,098 | 225 |
| `let k=Symbol.iterator;function f(){return arguments}let a=f(1);delete a[k];Object.prototype[k]=function(){return [42].values()};[...a][0]` | 1,840 | 28,432 | 210 |

In a disposable copy, make the data property in [`initial_member`](../src/heap/indexed.npk) enumerable when `key == ITERATOR_KEY`. Run the following under forced collection. The altered builds returned `0`. The clean builds returned `42`.

```js
function f(x=0){let a=arguments,k=Symbol.iterator;a.n=2;a[k]=function(){return [this[0]+this.n].values()};return k in {...a}?0:[...a][0]}f(40)
```

Run the next two programs separately with `--stats --heap-bytes 32768 -p`, then add `--gc-stress`. Repeat with 100 in place of 10000 throughout. Both builds returned `42` and reclaimed every cell. At both sizes, spreading the initial method used 27,766 peak bytes normally and 14,702 under forced collection. The recreated method closed over a parameter. That case peaked at 30,324 and 29,106 bytes respectively.

```js
function f(x){return arguments}let n=0;for(let i=0;i<10000;i++){let a=f(42);n+=[...a][0]}n===42*10000?42:0

let k=Symbol.iterator;function f(x=0){let a=arguments;delete a[k];a[k]=()=>[x+2].values();return a}let n=0;for(let i=0;i<10000;i++)n+=[...f(40)][0];n===42*10000?42:0
```

Repeat the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) and compare each path and variant with [#103](https://github.com/shaglama/npkjs/pull/103). Eight sloppy variants under `built-ins/ArrayIteratorPrototype/next/` went from unsupported at runtime to passing. Both mapped and unmapped objects now pass iteration, expansion before exhaustion, expansion after exhaustion and truncation before exhaustion. The remaining 1,001 verdicts matched in both builds. The scored baselines stayed unchanged.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Arguments objects | 460 | 64 | 43 | 204 | 29 | 0 | 120 |
| Full object probe | 1,009 | 237 | 243 | 248 | 157 | 2 | 122 |

### Function.prototype.call

Run `scripts/test.sh`. The [realm checks](../tests/unit/realms.npk) compare descriptor flags, arity, name, parent and shared identity. Expose `eval`, `Function`, the arguments iterator and the global receiver before preparing the realm. Interrupt each reservation and work prefix of the next script, collect and retry in the same program. The [source sweeps](../tests/unit/eval_source.npk) also interrupt the two nested calls below at every work allowance, allocation request and retained code boundary in both collection modes.

On a busy host, group 45 of the 64-way split timed out again on its own after 10.09 seconds of wall time and 1.01 seconds of user CPU time. At that checkpoint, 256 groups per build kept each run below the ten-second limit. The [gate](../scripts/test.sh) reads the current [group count](#todays-gates) from the fixture.

The [CLI cases](../tests/cli/function_call.py) use strict, sloppy, lexical and native targets. Check that a bad target sees all argument effects, a wrapper with a bad receiver skips radix conversion and deleting the public method during the call leaves the saved reference intact. Nest 512 extra calls of `call` in one argument list. The [trace checks](../tests/cli/tracing.py) require the original operand count during conversion and depth one across tail replacements. The [stack trace comparison](#diagnostic-stacks) adds 420 chains, including preserved and omitted frames.

Run `python3 -B tests/cli/session_matrix.py`. Of 544 additional sequences, 512 retain the method across prototype edits and 32 install it directly as an accessor. Exercise both a setter and a getter on the ordinary prototype, then a tag getter inside `Object.prototype.toString`. Compare the results after deleting the public method. The [effect comparison](../tests/cli/differential.py) adds 1,024 programs covering direct, optional, nested and detached calls both inside and outside `eval`. A further 640 programs compare 20 native target and receiver pairs. A conversion hook logs the hint, deletes `Function.prototype.call` and returns a value or throws.

Repeat the [work and heap checks](#array-constructor-and-prototype). The four scripts returned `42` at the stated limits and one unit above with collection before every allocation. Each build rejected 4,709 smaller budgets with exit 6, no output and zero live cells at teardown.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let c=Function.prototype.call;function f(x=eval('this.n')){return x+arguments[1]}c.call(f,{n:40},undefined,2)` | 457 | 12,836 | 78 |
| `let c=Function.prototype.call;c.call((1).constructor,null,{valueOf(){return eval('42')}})` | 566 | 13,278 | 81 |
| `function f(x=this){return ()=>x===this&&eval('this.valueOf()')}f.call(42)()` | 549 | 13,534 | 94 |
| `let n=0,o={m:Function.prototype.call};try{o.m(n=40,n+=2)}catch{n}` | 354 | 7,572 | 57 |

To check counts on both sides of 65,536, pipe the following generated scripts separately to `--stats -` and repeat with `--gc-stress`. At 65,537 the long chain used 131,480 work units and 7,978 peak guest bytes. The wide argument list used 262,548 units and 2,633,702 bytes. Both builds printed `42` and reclaimed all cells for every count and mode.

```python
for n in (65535, 65536, 65537):
    chain = ("let c=Function.prototype.call;function f(x){return this.n+x}console.log(c.call("
             + "c," * n + "f,{n:40},2))")
    wide = ("function f(x){return arguments.length===" + str(n)
            + "?this.n+x+arguments[arguments.length-1]:0}console.log(f.call({n:39},1,"
            + "0," * (n - 2) + "2))")
```

In a disposable copy change [`place_call`](../src/vm/run.npk) to store `UNDEFINED` in the receiver slot. Run `function f(x){'use strict';return this===null?x:0}f.call(null,42)` with forced collection. Both changed builds returned `0`. Both clean builds returned `42`.

Run these separately with `--stats --heap-bytes 32768 -p` and then add `--gc-stress`. Repeat with 100 in place of 10000 throughout. Both builds returned `42` with zero live cells at teardown. The strict tail chain peaked at 7,432 bytes for both sizes and modes. The closure that captures a boxed receiver peaked at 22,862 bytes normally and 12,910 with forced collection at both sizes.

```js
'use strict';function f(n){return n?f.call(this,n-1):this.x}f.call({x:42},10000)

function f(x=this){return ()=>x===this&&this.valueOf()}let n=0;for(let i=0;i<10000;i++)n+=f.call(42)();n===42*10000?42:0
```

Repeat the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe). Add all 49 files in `built-ins/Function/prototype/call/`. Compare the original 1,009 variants by path and mode against [#104](https://github.com/shaglama/npkjs/pull/104). Ten previously unsupported variants now pass. They cover array tags, a nested iterator length read, a non-callable receiver for `Symbol.hasInstance` and `new.target`. Six previously unsupported iterator cases now reach `Object.getPrototypeOf`, which is still missing. The other 993 verdicts matched.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Function.prototype.call | 90 | 55 | 27 | 4 | 4 | 0 | 0 |
| Full object probe | 1,099 | 302 | 276 | 236 | 161 | 2 | 122 |

The new group had zero passes at #104. Check the remaining failures again as the library grows. The strict `15.3.4.4-1-s.js` through `15.3.4.4-3-s.js` cases use the global `String`, `Number` and `Boolean` bindings. The cases for non-callable targets and construction use the global `TypeError`. Both forms of `S15.3.4.4_A9.js` require `hasOwnProperty`, and `S15.3.4.4_A16.js` starts with a regular expression literal. Keep these observations separate from the scored baselines.

### Function.prototype.apply

Run `scripts/test.sh`. The [realm retry](../tests/unit/realms.npk) checks `call` and `apply` in the same program across interrupted installation, collection and retry. [Source sweeps](../tests/unit/eval_source.npk) interrupt each of the first two scripts below at every work allowance, allocation request and retained code boundary in both collection modes. The first keeps an object alive through an inherited getter that runs `eval`. The second converts the returned object after list collection.

The [CLI tests](../tests/cli/function_apply.py) check missing lists, length conversion, inherited entries, holes, getters that mutate or throw, implicit calls, forwarding chains, native targets, strict tail calls, constructors and setters. Exercise 65,537 arguments and a self-referential list that starts another `apply` at the same depth. Require the latter to stop at 5,000 work units. For a list of length `Infinity` or 1,048,576 require a stack refusal before the index-zero getter can throw.

Check the precise boundary with `function f(){return 0}try{f.apply(null,{length:1048570,get 0(){throw 42}})}catch(e){e}`. The script result, receiver, target, source, method marker and one temporary slot account for the other six slots. This script returned `42`, while raising the length to 1,048,571 gave exit 6 before the getter ran. Replacing `f.apply(null,` with `f.apply.call(f,null,` gave the same results in both builds and both collection modes.

In the [trace checks](../tests/cli/tracing.py) suspend a nested `apply.apply` in two getters before replacing a strict caller. Require the tail marker on the original `CallMethod`. End the trace immediately before and immediately after that step and compare each prefix to the full trace. Recording the last step at replacement time marked the second getter’s `Return` instead. The [diagnostic comparison](#diagnostic-stacks) adds 420 chains.

Run [the session matrix](../tests/cli/session_matrix.py). Of 544 additional sequences, 512 change public methods or saved list entries across seven scripts, including recovery after a failed getter. Another 32 use the intrinsic as an accessor or tag getter. The [effect comparison](../tests/cli/differential.py) adds 1,024 scripts with eight invocation forms, eight length results, eight first-index behaviors and direct or evaluated execution. Another 160 compare 20 native targets with four conversion results and two forwarding paths.

Repeat the [work and heap checks](#array-constructor-and-prototype). Each script returned `42` at its exact limits and one unit above under forced collection. Each build rejected 4,283 smaller budgets with exit 6, no output and zero live cells after collection.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let a={__proto__:{get 1(){return eval('2')}},length:{valueOf(){return 2.9}},get 0(){return {n:40}}};function f(x,y){return x.n+y}f.apply(null,a)` | 459 | 12,600 | 84 |
| `let a={length:1,get 0(){return {valueOf(){return eval('42')}}}};(1).constructor.apply(null,a)` | 561 | 13,442 | 87 |
| `let n=0;function f(){n=9}try{f.apply(null,{length:2,get 0(){throw 42},get 1(){n=9}})}catch(e){e-n}` | 364 | 7,832 | 64 |
| `let n=0,o={get length(){n++;return 1}};try{Function.prototype.apply.call({},null,o)}catch{42-n}` | 416 | 8,236 | 63 |

In a disposable copy of [the list reader](../src/vm/apply.npk), replace `job.index` in the numeric key with `job.length - 1i64 - job.index`. The third script returned `33` at both optimization levels because index one ran before the throwing getter. Each clean build returned `42`.

Repeat both scripts below with `--heap-bytes 32768 --stats`, with and without `--gc-stress`. Replace both occurrences of `10000` in the second script when reducing the count. The forced collection peaks stayed at 7,434 and 12,912 bytes for 100 and 10,000 calls. Both builds returned `42` and reclaimed all cells.

```js
'use strict';function f(n){return n?f.apply(this,[n-1]):this.x}f.apply({x:42},[10000])

function f(x=this){return ()=>x===this&&this.valueOf()}let n=0;for(let i=0;i<10000;i++)n+=f.apply(42,[])();n===42*10000?42:0
```

Run the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) with all 48 files in `built-ins/Function/prototype/apply/`. Compare each path and variant with [#105](https://github.com/shaglama/npkjs/pull/105). In the existing 1,099 variants, `value-via-fpapply.js` now passes in both modes. The other 1,097 verdicts matched. Both builds agreed on every observation.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Function.prototype.apply | 88 | 55 | 23 | 4 | 6 | 0 | 0 |
| Full object probe | 1,187 | 359 | 299 | 238 | 167 | 2 | 122 |

The new group had zero passes at #105. Of 70 previously unsupported at runtime, 55 now pass and 15 reach a `ReferenceError`. All 23 runtime mismatches are `ReferenceError` results. Recheck the wrapper cases when the global `String`, `Number` and `Boolean` bindings land, and the error assertions after `TypeError` and the realm helper. The two `this-not-callable` files stop during parsing. The `length`, `name` and resizable buffer cases stop in helpers. Leave the scored selections unchanged.

### Function.prototype.bind

Run `scripts/test.sh`. The [CLI checks](../tests/cli/function_bind.py) include all 16 binding examples and the bound constructor from [the previous handoff](https://github.com/shaglama/npkjs/blob/d7ab467/roadmap/STATUS.md#next-for-0505). Each of these 17 returned `42` in both modes and both collection settings. Before this change, all stopped at the method lookup. Repeat the [parameter](../tests/cli/parameters.py), [rest](../tests/cli/rest.py), [call](#functionprototypecall) and [apply](#functionprototypeapply) checks in the same gate.

The [realm tests](../tests/unit/realms.npk) retry lazy method installation. The [native accessor tests](../tests/unit/accessors.npk) install getters on a function’s `length`, `name` and `Symbol.hasInstance`. Check read order, abrupt completion, truncation, both infinities and non-string names without coercion. Exercise a custom hook on primitive candidates, a bound hook, a missing method and a non-callable method. Using `bind` itself as the length getter must stop with the call depth limit. Delete the getter and call a saved function in the same session.

After building [the session probe](../tests/unit/sessionprobe.npk), install the intrinsic itself as an accessor. These commands print `0` for the setup script and `42` for each remaining script at O0 and O2. Deleting the public method leaves both endpoints and the saved function intact. The setter discards its bound result.

```sh
build/O2/sessionprobe --accessor Function.prototype.bind Function.prototype.bind \
    'function f(x){return x}0' 'let g=f.x;g.name==="bound f"?g(42):0' '(f.x=42)' \
    'delete Function.prototype.bind;f.x(42)' 'try{({}).x}catch{42}' 'g(42)' 'f.x.length+41'
build/O2/sessionprobe --conversion Function.prototype.bind \
    'function f(s){return s==="number"?42:0}0' '+f' 'delete Function.prototype.bind;+f'
```

The [source sweeps](../tests/unit/eval_source.npk) cover a cycle with a nested bound call and a constructor followed by `instanceof`. Refuse each allocation and work charge, collect, verify the heap and retry in both collection modes. For the following CLI checks, use `--gc-stress --stats -p`. At the exact limits and one unit above require `42`. Test every smaller work limit, heap limits from zero in steps of 17 bytes and one byte below each peak. Each build had 4,906 clean refusals with exit 6, no output and no live cells after collection.

| Source | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `function f(x,y){return this.n+x.n+y}let g=f.bind({n:38},{n:2}).bind(0);g.self=g;f=0;g.apply(null,[eval('2')])` | 585 | 13,312 | 78 |
| `function F(x){this.n=new.target===F?x:0}let G=F.bind({},42);let x=new G;F.name==='F'&&x instanceof G?eval('x.n'):0` | 555 | 13,302 | 79 |
| `let g=(1).constructor.bind(null,{valueOf(){return eval('42')}});new g().valueOf()` | 597 | 13,558 | 86 |
| `let n=0,f=(()=>0).bind(null);try{new f(n=42)}catch{n}` | 354 | 7,600 | 59 |

As a negative control in a disposable copy, change the mode selected for bound construction in [dispatch](../src/vm/run.npk) from `CallMode.Construct` to `CallMode.Explicit`. This makes the target use the bound receiver. The following program returned `0` at both optimization levels and `42` in the clean builds.

```js
function F(x){this.x=x}let o={x:0},B=F.bind(o,42);let a=new B();o.x===0&&a instanceof F&&a instanceof B?a.x:0
```

The [trace test](../tests/cli/tracing.py) checks two strict tail replacements with a bound prefix and depth one. The [diagnostic comparison](#diagnostic-stacks) includes 420 bound chains. With `--heap-bytes 32768 --stats`, run these scripts separately at 100 and 10,000 iterations. Both return `42`. Peak sizes remain at 7,832 and 26,714 bytes respectively, or 7,830 and 12,490 under forced collection.

```js
'use strict';function f(x,n){return n?g(n-1):this.x+x}let g=f.bind({x:40},2);g(10000)

function f(x){return this.n+x.n}let n=0;for(let i=0;i<10000;i++){let g=f.bind({n:40},{n:2});g.self=g;n+=g()}n===42*10000?42:0
```

To test the [stack limit](runtime.md#resource-limits), start with `function f(){return 42}let g=f`. In a loop of 255 iterations assign `g=g.bind(null,1,…)` with 4,096 individual ones per iteration. A call with 4,080 more arguments returns `42`. With 4,096 more arguments both builds exit 6 at the call with `stack limit exceeded`. For depth alone, bind `F` once with a prefix, rebind 512 times without arguments and exercise calls, construction and `instanceof` under forced collection.

The [effect comparison](../tests/cli/differential.py) adds 768 cases across four bodies, four initial prefixes, optional rebinding, four property edits and six invocation forms. Another 320 cover 20 native targets with four conversions and four invocation forms. The [session matrix](../tests/cli/session_matrix.py) adds 512 seven-script sequences across collections and 32 more with bound accessors and tag getters.

Run the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe). Compare the earlier 1,187 variants to [#106](https://github.com/shaglama/npkjs/pull/106). Both `Symbol.hasInstance/this-val-bound-target.js` variants now pass. The other 1,185 verdicts match. All observations agree across builds.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Function.prototype.bind | 200 | 60 | 126 | 2 | 12 | 0 | 0 |
| Full object probe | 1,387 | 421 | 425 | 238 | 179 | 2 | 122 |

All 100 files under `built-ins/Function/prototype/bind/` are included. At #106 two variants passed and 138 stopped at runtime as unsupported. Of those 138, 58 now pass, 48 reach a `ReferenceError` and 32 reach a `TypeError`. The 40 total `TypeError` results stop at Object methods such as `defineProperty` and `getPrototypeOf`. Recheck them during 05.06. The 86 `ReferenceError` results include missing global constructors, `Reflect.construct` and realm helpers. Keep the scored selections unchanged.

### Object queries

Run `scripts/test.sh`. The [CLI cases](../tests/cli/object_queries.py) include all 15 examples from the [05.05 handoff](https://github.com/shaglama/npkjs/blob/bd67b0944819bcccc8ce4535314402ee7f68c57f/roadmap/STATUS.md#next-for-0506). Before this change twelve threw `TypeError` and the three conversion order checks returned `0`, `41` and `41`. All 41 positive cases return `42` in fresh Node.js v22.22.1 Script contexts and in both builds with and without forced collection. Keep the construction and null-base rejection cases as separate checks. The [trace](../tests/cli/tracing.py) has one two-argument call at depth 0 and one one-argument call at depth 1. The key conversions return at depths 2 and 1.

Check method attributes, shadowing and heap reachability in [realms](../tests/unit/realms.npk). The [source sweeps](../tests/unit/eval_source.npk) exercise refusal and retry during installation, conversion, binding and dynamic compilation. Each script compiles one additional unit so refusing its last byte must leave only the entry program.

Run each line with `--stats --gc-stress -p` on both builds. Check `42`, one collection per request and no live cells after teardown. Replay the exact work and heap limits, then both limits plus one, and require the same counters. Hold the other limit exact and try every smaller work budget and heap sizes from zero in steps of 17 through the byte below the peak, including that last byte. The 8,167 reduced budgets per build each produced `LimitError`, exit 6, no stdout and zero live cells.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let f=Object.is;f.call(0,NaN,0/0)&&!f.apply(null,[0,-0])?42:0` | 451 | 8,368 | 62 |
| `let s=Symbol(),o={get [s](){throw 1}},k={[Symbol.toPrimitive](){return eval('s')}};Object.hasOwn.bind(null,o)(k)?42:0` | 1,709 | 26,644 | 182 |
| `let p=Object.prototype,k={get toString(){return ()=>eval('1')}};p.hasOwnProperty.call('ab',k)&&p.propertyIsEnumerable.apply('ab',[k])?42:0` | 1,037 | 16,104 | 139 |
| `function F(){}let o={__proto__:new F};F.prototype.isPrototypeOf(o)&&Object.prototype.isPrototypeOf(F)?42:0` | 422 | 7,990 | 59 |
| `let p=Object.prototype,f=Object.hasOwn;f(p,'isPrototypeOf')&&f(Function.prototype,'call')&&delete Object.is&&!f(Object,'is')?42:0` | 546 | 8,796 | 67 |

In a disposable copy replace `Comparison.SameValue` in [object_query.npk](../src/vm/object_query.npk) with `Comparison.Strict`. Rebuild and run the first [CLI control](../tests/cli/object_queries.py) under forced collection. `Object.is(NaN,0/0)&&!Object.is(0,-0)&&Object.is(-0,-0)?42:0` changed from `42` to `0` in both builds.

Run each of the following with `--heap-bytes 32768 --stats -p` and again with `--gc-stress`. Repeat replacing every `10000` with `100`. Check the result, counters across builds, one collection per request under stress and zero live cells at exit. All runs returned `42`. At 10,000 iterations under stress the peaks were 8,024, 26,428 and 14,484 bytes in order.

```js
let o={get x(){throw 1}},n=0,k={toString(){n++;return 'x'}};for(let i=0;i<10000;i++){if(!Object.hasOwn(o,k)) throw 1}n===10000?42:0
let n=0,o={x:0},k={[Symbol.toPrimitive](){if(o.hasOwnProperty('x'))throw 1}};for(let i=0;i<10000;i++){try{o.propertyIsEnumerable(k)}catch{n++}}n===10000?42:0
let f=Object.prototype.propertyIsEnumerable;for(let i=0;i<10000;i++){if(!f.call('a',-0))throw 1}42
```

For deeper traversal and reentry, run these two programs separately with `--stats --gc-stress -p`. Both returned `42` under Node.js v22.22.1 and both builds. The 4,097-object chain used 8,493,535 work units including construction. The 65 nested conversions used 3,153. Both heaps ended empty.

```js
let p={get x(){throw 1}},o=p;for(let i=0;i<4096;i++){o={__proto__:o}}p.isPrototypeOf(o)&&!o.hasOwnProperty('x')&&!o.isPrototypeOf(p)?42:0
let p={x:1},n=0,k={toString(){if(n++<64){return p.hasOwnProperty(k)?'x':'y'}return 'x'}};Object.hasOwn(p,k)&&n===65?42:0
```

The [effect comparison](../tests/cli/differential.py) adds 1,024 checks across eight bases, eight key conversions, eight call forms and direct or evaluated source. Another 256 compare identity and prototype checks across eight possible operands on each side and four call forms. The [session matrix](../tests/cli/session_matrix.py) adds 640 sequences with saved methods, 40 with native methods installed as accessors and 64 with array or arguments descriptors. Check that assignment returns the original value even when a native setter invokes guest code to convert a key. An own query on an indexed getter leaves its hit count unchanged.

Run the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) and compare verdicts by path and variant against [#107](https://github.com/shaglama/npkjs/pull/107). All 1,731 observations agreed across builds. Of the earlier 1,387 variants, 28 more passed, including `Function/prototype/call/S15.3.4.4_A9.js` and eight bind variants. Both `BoundFunction_restricted-properties.js` variants now reach a missing `TypeError` binding. The other 1,357 verdicts matched.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.is | 42 | 32 | 4 | 0 | 6 | 0 | 0 |
| Object.hasOwn | 124 | 22 | 96 | 0 | 6 | 0 | 0 |
| hasOwnProperty | 126 | 28 | 94 | 0 | 4 | 0 | 0 |
| propertyIsEnumerable | 32 | 18 | 6 | 4 | 4 | 0 | 0 |
| isPrototypeOf | 20 | 4 | 12 | 0 | 4 | 0 | 0 |
| Full object probe | 1,731 | 553 | 615 | 236 | 203 | 2 | 122 |

Of the 344 new variants, 104 passed. The 178 runtime `TypeError` outcomes involve missing `Object.defineProperty` (160), `Object.create` (16) and `Object.getPrototypeOf` (2). Recheck these during 05.06. The 34 `ReferenceError` outcomes use missing globals such as `TypeError`, `String`, `Number` and `Proxy`. Keep helper failures and these optional results separate from the scored baselines.

### Prototype reads and creation

Run `scripts/test.sh`. The [CLI checks](../tests/cli/prototype_reads.py) start with lines 1–6 and 14 from [the Object query handoff](https://github.com/shaglama/npkjs/blob/088fe8abf0c974f9ef38f75a45fef17b0f7cc3ca/roadmap/STATUS.md#next-for-0506). Before this change line 3 returned `0`, line 14 threw `ReferenceError` and the other five threw `TypeError`. All 42 positive cases now return `42` in fresh Node.js v22.22.1 Script contexts and in both builds with and without forced collection. The four negative cases check nullish boxing, a primitive Reflect target, an invalid parent and unsupported descriptors. The [realm checks](../tests/unit/realms.npk) cover first access through the global property, attributes and reachability. The [source sweeps](../tests/unit/eval_source.npk) include array initialization, a getter on a created object and a global eval declaration.

Use `--stats --gc-stress -p` for each row. Compare both builds at default limits, at the work and heap limits shown, then with both limits raised by one. Each run returned `42` with identical counters, one collection per request and zero live cells after teardown. Hold one limit exact and try every smaller work budget or heap sizes from zero in steps of 17 below the peak, also testing the last byte below the peak. Each build reported 10,693 clean refusals with `LimitError`, exit 6, no stdout and an empty heap.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let p=Object.getPrototypeOf([]);p.constructor.isArray(p)&&p===Reflect.getPrototypeOf([42])?42:0` | 784 | 15,254 | 110 |
| `let p={get x(){return this.y}},o=Object.create(p);o.y=42;this.Reflect.getPrototypeOf(o)===p?eval('o.x'):0` | 507 | 12,942 | 77 |
| `let f=Object.getPrototypeOf.bind(null);f('x')===f(Object('y'))&&f(true)!==f(1)?42:0` | 1,062 | 17,210 | 134 |
| `let r=Reflect;delete globalThis.Reflect;Reflect=42;r.getPrototypeOf(r)===Object.prototype?this.Reflect:0` | 416 | 7,592 | 59 |
| `let r=Reflect;eval('function Reflect(){return 42}');this.Reflect!==r?this.Reflect():0` | 453 | 12,018 | 66 |
| `'use strict';Reflect=42;globalThis.Reflect` | 358 | 7,340 | 54 |
| `let r=Reflect;delete Reflect;Reflect=40n;Reflect++;this.Reflect===41n?42:0` | 392 | 7,416 | 59 |
| `let o={__proto__:this};o.Reflect.getPrototypeOf(o)===this?42:0` | 369 | 7,368 | 56 |
| `let r=Reflect;try{(function(){'use strict';delete this.Reflect;Reflect=0}).call(this)}catch{r.getPrototypeOf(r)===Object.prototype?42:0}` | 482 | 12,420 | 68 |

In the first row a limit of 764 work units interrupted the global property lookup. This originally produced an internal binding error. The [reduced check](../tests/cli/limits.py) uses `--stats --work-limit 316 -p Reflect` to require `LimitError` at column 1. Retain the original [compilation budget](../tests/unit/active_compile.npk) when adding global names.

In a disposable copy disable the call to `array_constructor` in [observable_parent](../src/vm/instance.npk). With `--gc-stress -p`, `let p=Object.getPrototypeOf([]);p===eval('Array.prototype')?42:0` changed from `42` to `0` in both builds. This exercises the path where the first script contains no Array binding.

Run each line separately with `--heap-bytes 32768 --stats -p`, then with `--gc-stress` as well. Repeat at 100 iterations. Both builds returned `42`, matched counters and released all cells. Forced collection ran once per request and peaked at 12,678, 14,128 and 14,966 bytes respectively at 10,000 iterations.

```js
let p={x:42},g=Reflect.getPrototypeOf;for(let i=0;i<10000;i++){let x=Object.create(p);if(g(x)!==p||x.x!==42)throw 1}42
let p=Object.getPrototypeOf('x');for(let i=0;i<10000;i++){if(Object.getPrototypeOf('a')!==p)throw 1}42
let r=Reflect,p=r.getPrototypeOf([]);for(let i=0;i<10000;i++){delete this.Reflect;Reflect=r;if(Reflect.getPrototypeOf([])!==p)throw 1}42
```

Use the default heap with `--stats --gc-stress -p` for these longer traversals. Both builds and Node.js returned `42`. The chain used 254,419 units of work including construction. Repeated eval and getter reentry used 34,443. Both heaps ended empty.

```js
let p={x:42},o=p;for(let i=0;i<4096;i++){o=Object.create(o)}let q=o;for(let j=0;j<4096;j++){q=Reflect.getPrototypeOf(q)}q===p?o.x:0
let o=Object.create(null),p={get x(){return Object.getPrototypeOf(this)===p?42:0}};for(let i=0;i<400;i++){o=Object.create(p);if(eval('o.x')!==42)throw 1}42
```

The [effect comparison](../tests/cli/differential.py) adds 1,024 prototype reads across 16 bases, eight call forms, four argument expressions and direct or evaluated source. Another 512 compare creation, inheritance and edits. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences that save a method and parent before editing the constructor, namespace or public method, plus 128 that exercise the Reflect identifier, property and eval across entries.

Run the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe). Compare by path and variant against [#108](https://github.com/shaglama/npkjs/pull/108). Of the earlier 1,731 observations, 50 more pass. At that checkpoint ten variants reached missing `Reflect.apply` or `Reflect.construct` methods and four iterator cases reached assertions that require the missing `TypeError` global. The ten [Reflect variants](#reflect-calls-and-construction) now pass. The other 1,667 verdicts match. The 744 newly selected variants add 44 passes. In 150 variants a call now reaches the unsupported descriptor form of `Object.create`. Keep these results separate from the scored baselines.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.getPrototypeOf | 78 | 24 | 52 | 0 | 2 | 0 | 0 |
| Reflect.getPrototypeOf | 20 | 4 | 8 | 2 | 6 | 0 | 0 |
| Reflect direct files | 6 | 2 | 0 | 0 | 4 | 0 | 0 |
| Object.create | 640 | 14 | 296 | 256 | 74 | 0 | 0 |
| Full object probe | 2,475 | 647 | 921 | 494 | 289 | 2 | 122 |

### Prototype changes

Run `scripts/test.sh`. The [CLI checks](../tests/cli/prototype_changes.py) include the 21 programs from [the previous handoff](https://github.com/shaglama/npkjs/blob/4bd1491917931529ff41fb59dcc65a701724d247/roadmap/STATUS.md#next-for-0506). Before the change, the guarded cycle check on line 7 returned `0` and the others threw `TypeError`. All 56 positive cases now return `42` in fresh Node.js v22.22.1 Script contexts and both builds with and without forced collection. Seven negative cases check invalid targets, invalid parents, cycles, the immutable Object prototype and construction. Two more check the current `Unsupported` diagnostic for engine errors as targets and parents. Revisit both when implementing Error objects in 05.12. [Realm checks](../tests/unit/realms.npk) exercise method attributes, parent lifetime, failure during replacement and same-parent success after preventing extensions. [Source sweeps](../tests/unit/eval_source.npk) cover getter reentry, mapped arguments and a cycle through a function.

Run each row with `--stats --gc-stress -p` at default limits, at the exact work and heap limits below and with both raised by one. Both builds returned `42` with identical counters, a collection per request and zero live cells after teardown. Hold one limit exact and try every smaller work budget or heap sizes starting at zero in steps of 17 below peak, plus the last byte below peak. Each build reported 8,918 clean refusals with `LimitError`, exit 6, no stdout and an empty heap.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let a=[,2];Object.setPrototypeOf(a,{get 0(){Object.setPrototypeOf(this,null);return eval('40')}});a[0]+a[1]` | 732 | 14,926 | 114 |
| `function f(x){let p={n:2};Reflect.setPrototypeOf(arguments,p);arguments[0]=40;return eval('x+arguments.n')}f(0)` | 596 | 13,340 | 86 |
| `let a={n:40},f=function(){};f.x=2;Object.setPrototypeOf(f,a);Reflect.setPrototypeOf(a,f)?0:eval('f.x+f.n')` | 653 | 13,512 | 82 |
| `let a=[];!Reflect.setPrototypeOf(Array.prototype,a)&&Array.prototype.isPrototypeOf(a)?42:0` | 881 | 15,868 | 115 |
| `let f=()=>42;Object.setPrototypeOf(f,null);let g=Function.prototype.bind.call(f,0);Object.getPrototypeOf(g)===null?g():0` | 681 | 13,216 | 75 |
| `let n=40;delete this.Reflect;Object.setPrototypeOf(this,{get Reflect(){return n},set Reflect(v){n=v}});Reflect+=2;n` | 484 | 12,148 | 71 |

For a fault check in a disposable build, break out of the cycle walk in [change_prototype](../src/object/ordinary.npk) immediately before following an array's implicit parent. Run the fourth row in isolation. It returned `0` with the fault and `42` in the clean build at each optimization level. Discard both faulty binaries.

Compare these three loops at 100 and 10,000 iterations using `--stats --heap-bytes 32768 -p` with and without `--gc-stress`. Each ended at `42`. The longer forced runs peaked at 14,826, 15,314 and 7,688 bytes. Both builds agreed on all counters and retained no cells at teardown.

```js
let a=[,2],p={0:40},set=Object.setPrototypeOf;for(let i=0;i<10000;i++){set(a,p);if(a[0]+a[1]!==42)throw 1;set(a,null)}42
let a={},b=[],set=Reflect.setPrototypeOf;set(a,b);for(let i=0;i<10000;i++){if(set(b,a))throw 1}42
let f=()=>42;for(let i=0;i<10000;i++){Object.setPrototypeOf(f,{n:i});if(f.n!==i)throw 1}f()
```

Use default limits and `--stats --gc-stress -p` for the two deep chains. The first rejects a cycle through alternating array and ordinary links. The second invokes a getter through a chain of holes and detaches the receiver during the read. Both builds matched Node.js at `42`. They spent 185,292 and 40,830 work units respectively and finished with no live cells.

```js
let a=[],p=a;for(let i=0;i<4096;i++){let q=i%2?[]:{};Object.setPrototypeOf(p,q);p=q}p.n=42;!Reflect.setPrototypeOf(p,a)&&p.isPrototypeOf(a)?a.n:0
let a=[,2],p=a;for(let i=0;i<1024;i++){let q=[];Object.setPrototypeOf(p,q);p=q}Object.setPrototypeOf(p,{get 0(){Object.setPrototypeOf(a,null);return this[1]+40}});let v=a[0];Object.getPrototypeOf(a)===null&&!(0 in a)?v:0
```

Save this script under `build/`. Run it as a file in Node.js and both builds, first with default limits and then in npkjs with `--gc-stress --heap-bytes 32768 --stats`. This checks repeated edits across nine receivers. After each attempt, confirm the immediate parent and membership, change one own property and read through a separately chosen receiver. All runs printed `579 689538`. Each forced run used 486,086 work units and 20,438 collections, peaked at 31,668 bytes and released every cell.

```js
let a=[{},Object.create(null),[],[,2],function F(){},(()=>1).bind(null),(function(x){return arguments})(1),Object('x'),[].keys()]
let seed=811,checksum=0,refused=0
function pick(){seed=seed*48271%2147483647;return seed}
for(let i=0;i<2000;i++){
  let o=a[pick()%9],p=a[pick()%10]??null,old=Object.getPrototypeOf(o)
  let ok=Reflect.setPrototypeOf(o,p)
  if(!ok)refused++
  if(Object.getPrototypeOf(o)!==(ok?p:old))throw i
  if(p&&(Object.prototype.isPrototypeOf.call(p,o)!==ok))throw i
  if(pick()%2)o.x=i;else delete o.x
  checksum=(checksum*31+(a[pick()%9].x??0))%1000003
}
console.log(refused,checksum)
```

The [effect comparison](../tests/cli/differential.py) exercises eight targets, eight parents, four call forms, four reads or writes and both direct and evaluated calls for 2,048 changes. Another 384 programs try five cyclic paths or the existing parent and check the final link even on throw. A further 384 checks delete `keys`, `values`, `entries` or `Symbol.iterator` before or after editing the parent of `Array.prototype`. Verify own presence, inherited presence and the final read separately. This catches a deleted method incorrectly reported as an unimplemented built-in by `Object.hasOwn`. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences. Save both methods, change the parent, delete the public methods and clear the parent binding. Read again in later scripts, try to form a cycle and restore the original parent.

Compare the [optional object probe](../tests/test262/README.md#optional-object-and-function-probe) by path and variant against [#109](https://github.com/shaglama/npkjs/pull/109). All 2,475 earlier verdicts match. The two added directories contribute 52 variants. Ten now pass. Four construction tests reach a missing `TypeError` global. Across all 28 runtime mismatches the tests need `TypeError`, `Proxy` or `Object.preventExtensions`. Leave the scored baselines unchanged.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.setPrototypeOf | 24 | 4 | 12 | 2 | 6 | 0 | 0 |
| Reflect.setPrototypeOf | 28 | 6 | 16 | 0 | 6 | 0 | 0 |
| Full object probe | 2,527 | 657 | 949 | 496 | 301 | 2 | 122 |

### Own property descriptors

Run `scripts/test.sh`. The [CLI suite](../tests/cli/own_descriptors.py) starts with the 22 [previous handoff programs](https://github.com/shaglama/npkjs/blob/d6ca9270bbd86275348ba0a6023b9f325c4abb90/roadmap/STATUS.md#next-for-0506). Line 17 returned `0` and the others threw `TypeError` before this change. All 61 positive programs return `42` in fresh Node.js v22.22.1 Script contexts and both builds with and without forced collection. Three errors check invalid targets and construction. Three more check unsupported intrinsic descriptors and caught engine errors. The [realm checks](../tests/unit/realms.npk) inspect method metadata, the order and flags of all four result properties, and survival of both an object value and a getter after collection. [Source sweeps](../tests/unit/eval_source.npk) include a String unit, a constructor prototype and a key conversion that runs eval.

Run each row with `--stats --gc-stress -p` at default limits, then with the exact work and heap limits shown and with both raised by one. Both builds returned `42` with matching counters, a collection per request and zero live cells after teardown. Hold one limit exact while testing every smaller work limit or heap sizes starting at zero in steps of 17 below peak, plus the last byte below peak. Each build had 8,737 clean refusals with `LimitError`, exit 6, no stdout and zero live cells at teardown.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let d=Object.getOwnPropertyDescriptor('ab',1);d.value==='b'&&!d.writable?42:0` | 757 | 15,038 | 100 |
| `function F(){}let d=Reflect.getOwnPropertyDescriptor(F,'prototype');d.value===F.prototype&&d.value.constructor===F?42:0` | 579 | 13,456 | 75 |
| `let o={get x(){return this.n},set x(v){this.n=v}},k={toString(){return eval("'x'")}};let d=Object.getOwnPropertyDescriptor(o,k);d.set.call(o,42);d.get.call(o)` | 652 | 13,472 | 93 |
| `function f(x){let a=arguments,k={toString(){x=42;return '0'}};return Reflect.getOwnPropertyDescriptor(a,k).value}f(1)` | 579 | 13,708 | 85 |
| `let f=Object.getOwnPropertyDescriptor.bind(null,{'0':42});delete Object.getOwnPropertyDescriptor;f(-0).value` | 608 | 12,950 | 72 |
| `let f=Reflect.getOwnPropertyDescriptor,d=f(Object,'getOwnPropertyDescriptor');d.value({x:42},'x').value` | 688 | 14,080 | 84 |

In a disposable copy of [finish_query](../src/vm/object_query.npk), follow a successful `get_own` miss with `read_lookup` on `find_property` for the same base and key. Run the third handoff program with `--gc-stress -p`. Returning the inherited descriptor changed `42` to `0` at both optimization levels. Discard the faulty builds.

Run each loop with `--stats --heap-bytes 32768 -p` at 100 and 10,000 iterations, both with and without `--gc-stress`. Both builds returned `42` with matching counters and zero live cells at teardown. The 10,000-iteration forced runs peaked at 8,482, 13,282 and 15,006 bytes respectively.

```js
let o={x:42};for(let i=0;i<10000;i++){let d=Object.getOwnPropertyDescriptor(o,'x');if(d.value!==42)throw 1;d.value=i}o.x
let o={get x(){return 42}};for(let i=0;i<10000;i++){let d=Reflect.getOwnPropertyDescriptor(o,'x');if(d.get()!==42)throw 1}42
let f=Object.getOwnPropertyDescriptor;for(let i=0;i<10000;i++){if(f('ab',1).value!=='b')throw 1}42
```

For an inherited setter check, copy [sessionprobe](../tests/unit/sessionprobe.npk) under `build/`, adjust its relative imports and repeat the `--accessor` installation for `value`, `writable`, `get`, `set`, `enumerable` and `configurable` on `Object.prototype`. Use `(function(){throw 7})` for both endpoints. In a fresh Node.js context install the same accessors with null-prototype descriptor bags. Run these lines as separate scripts in order. Both builds and Node.js returned `42` three times. Defining the snapshot fields bypasses all six inherited setters.

```js
let d=Object.getOwnPropertyDescriptor({x:42},'x');d.writable&&d.enumerable&&d.configurable?d.value:0
let g=Reflect.getOwnPropertyDescriptor({get x(){return 42}},'x');g.set===undefined&&g.enumerable&&g.configurable?g.get():0
let a=[],s=Object.getOwnPropertyDescriptor({set x(v){this.n=v}},'x');s.set.call(a,42);s.get===undefined?a.n:0
```

The [effect comparison](../tests/cli/differential.py) combines 24 targets, six keys, four call forms and direct or evaluated calls for 1,152 descriptor reads. Another 512 programs combine eight inputs and eight conversion hooks with those call forms. Observe endpoint types and field presence separately from the values. The [session matrix](../tests/cli/session_matrix.py) adds 512 cases that discard the source binding and public methods before using the old snapshot and 512 that compare array and arguments descriptors before and after edits. The latter set checks getter and setter counters independently.

Compare the [optional object probe](../tests/test262/README.md#optional-object-and-function-probe) by path and variant against [#110](https://github.com/shaglama/npkjs/pull/110). Eight arguments variants now pass. The other 2,519 earlier verdicts match. Running the two new directories on both revisions shows 186 new passes. Of 46 newly unsupported variants, 42 inspect pending Array methods, two inspect `Function.prototype.toString` and two convert an array key. Four construction tests now reach the missing `TypeError` global. Keep the scored baselines unchanged.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.getOwnPropertyDescriptor | 620 | 180 | 378 | 58 | 4 | 0 | 0 |
| Reflect.getOwnPropertyDescriptor | 26 | 6 | 14 | 0 | 6 | 0 | 0 |
| Full object probe | 3,173 | 851 | 1,333 | 554 | 311 | 2 | 122 |

### Bulk property descriptors

Run `scripts/test.sh`. The [CLI tests](../tests/cli/bulk_descriptors.py) begin with all 22 [handoff examples from #111](https://github.com/shaglama/npkjs/blob/17b84e34ce132e758dcfedb882967e6b948d279c/roadmap/STATUS.md#next-for-0506). Before this change the last example returned `0` and the rest threw `TypeError`. All 48 positive cases now return `42` in fresh Node.js v22.22.1 Script contexts and in both npkjs builds with or without `--gc-stress`. Two more forced-collection runs snapshot one indexed entry at lengths 1 and 4,294,967,295. Both returned `42` with identical counters, including 876 work units and 16,070 peak bytes. The six diagnostic cases cover two nullish calls, construction, two guarded prototypes and an engine error. The [realm test](../tests/unit/realms.npk) checks outer field flags, key order on sparse arrays, guest functions, Object and Reflect, plus references retained across collection. The [source sweeps](../tests/unit/eval_source.npk) interrupt indexed, function and deferred method snapshots.

Run each program with `--stats --gc-stress -p`. Repeat with the exact `--work-limit` and `--heap-bytes` below, then with both raised by one. The two builds returned `42` with matching counters, a collection per request and no live cells after teardown. Holding one limit exact, try every lower work limit, then heap sizes from zero in steps of 17 below peak and one byte below peak. Both builds produced 11,462 clean refusals each with exit 6, `LimitError`, empty stdout and zero live cells after teardown.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let d=Object.getOwnPropertyDescriptors('ab');d[1].value==='b'&&!d.length.writable?42:0` | 906 | 16,164 | 116 |
| `function F(){}let d=Object.getOwnPropertyDescriptors(F);d.prototype.value===F.prototype?42:0` | 623 | 13,876 | 79 |
| `let a=[,40],k=Symbol();a[k]=2;let d=Object.getOwnPropertyDescriptors(a);d[1].value+d[k].value` | 1,729 | 27,400 | 177 |
| `let o={get x(){return this.n},set x(v){this.n=v}},d=Object.getOwnPropertyDescriptors(o);d.x.set.call(o,42);d.x.get.call(o)` | 584 | 13,088 | 78 |
| `function f(x){let d=Object.getOwnPropertyDescriptors(arguments);x=0;return d[0].value}f(42)` | 692 | 14,826 | 94 |
| `let d=Object.getOwnPropertyDescriptors(Reflect);d.getPrototypeOf.value===Reflect.getPrototypeOf?42:0` | 977 | 15,660 | 102 |

Run these loops with `--stats --heap-bytes 32768 -p` at 100 and 10,000 iterations, with and without `--gc-stress`. Both builds returned `42` with identical counters and zero live cells after teardown. Forced collection held the peaks at 12,948 bytes for a data property, 12,646 for a getter and 16,356 for a String at both iteration counts.

```js
let f=Object.getOwnPropertyDescriptors,o={x:42};for(let i=0;i<10000;i++){let d=f(o);if(d.x.value!==42)throw 1;d.x.value=i}o.x
let f=Object.getOwnPropertyDescriptors,o={get x(){return 42}};for(let i=0;i<10000;i++){let d=f(o);if(d.x.get()!==42)throw 1}42
let f=Object.getOwnPropertyDescriptors;for(let i=0;i<10000;i++){let d=f('ab');if(d[1].value!=='b'||d.length.value!==2)throw 1}42
```

For inherited accessors, copy [sessionprobe](../tests/unit/sessionprobe.npk) under `build/`, adjust imports and repeat its `--accessor` installation for `value`, `writable`, `get`, `set`, `enumerable`, `configurable`, `x`, `0` and `__proto__` on Object.prototype. Pass `(function(){throw 7})` as both endpoints and these three scripts as separate arguments. Both builds returned `42` three times. In Node.js install the same properties with `Object.defineProperty` using null-prototype descriptors. All three results matched.

```js
let d=Object.getOwnPropertyDescriptors({x:42});d.x.writable&&d.x.enumerable?d.x.value:0
let g=Object.getOwnPropertyDescriptors({get x(){return 42}});g.x.set===undefined?g.x.get():0
let o=Object.create(null);o.__proto__=40;o[0]=2;let b=Object.getOwnPropertyDescriptors(o);b.__proto__.value+b[0].value
```

In a disposable copy of [all_descriptors](../src/vm/object_query.npk), skip every non-enumerable property after the absence check. Run `let d=Object.getOwnPropertyDescriptors([,42]);d.length&&d.length.value===2?d[1].value:0` with `--gc-stress -p`. Omitting the hidden length changed `42` to `0` in both faulty builds.

The [differential group](../tests/cli/differential.py) observes eight keys on 32 targets in four call forms, both directly and through eval. The 2,048 cases compare completions, effects and errors with forced collection. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences that retain the result after dropping the target and 512 that compare two snapshots across edits to arrays and arguments objects. Each sequence runs seven scripts with collections between them.

For a separate check on deferred installation, run each of the 20 [initial names](../src/vm/realm.npk) with its owner in a fresh [session](../tests/unit/sessionprobe.npk). Save both Object inspection methods. Before editing, use no lookup, a member read, a single descriptor or a full snapshot. Add `extra=17`, then assign `42` to the selected key, delete it, delete and assign, or assign and delete. Take a fresh snapshot directly or through eval. Compare presence, value identity against the single descriptor, the three flags and whether the value is `42`. Delete `extra` and discard the owner variable before checking the retained value `17`. Both builds matched Node.js across 640 sequences of seven scripts.

In 16 mapped arguments sessions check 44 observations independently. [Arguments exotic objects](https://262.ecma-international.org/17.0/#sec-arguments-exotic-objects) use [OrdinaryOwnPropertyKeys](https://262.ecma-international.org/17.0/#sec-ordinaryownpropertykeys). It includes every own index, including a non-enumerable one. Node.js v22.22.1 omits index 1 from the bulk result in the `hidden` and `empty` fixtures. For a reduced example run this in Node.js.

```js
function args(x, y) { return arguments }
const a = args(40, 1)
Object.defineProperty(a, 1, { enumerable: false })
console.log(Object.getOwnPropertyDescriptor(a, 1).value) // 1
console.log(Object.hasOwn(Object.getOwnPropertyDescriptors(a), 1)) // false on Node.js v22.22.1
```

In `hidden` the index is writable and configurable, remains present after an arguments length edit and disappears on deletion. Assignment changes its value to 9. In `empty` the index was deleted and recreated with an empty descriptor. Its value is undefined, all flags are false, and assignment and deletion leave it intact. To check the expected fields independently, run these 16 sequences with `all=o=>({1:Object.getOwnPropertyDescriptor(o,1)})` in place of `all=Object.getOwnPropertyDescriptors`. The single reads in Node.js and both npkjs builds agree with the specified fields and the npkjs bulk reads.

Compare the [optional object probe](../tests/test262/README.md#optional-object-and-function-probe) by path and variant against [#111](https://github.com/shaglama/npkjs/pull/111). All 3,173 earlier verdicts stayed the same. Both builds agree on all 3,209 records. Both `normal-object.js` variants now pass. Of the 24 new runtime mismatches, 14 use missing Object methods such as `keys` or `defineProperty` and ten refer to `TypeError` or `Proxy`. Revisit the order test after syntax support expands and the global replacement case with global binding coherence. Six cases stop in a harness helper. This probe leaves both scored baselines unchanged.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.getOwnPropertyDescriptors | 36 | 2 | 24 | 4 | 6 | 0 | 0 |
| Full object probe | 3,209 | 853 | 1,357 | 558 | 317 | 2 | 122 |

### Defining a property

Run `scripts/test.sh`. The [CLI tests](../tests/cli/define_property.py) start with the 24 [handoff programs from #112](https://github.com/shaglama/npkjs/blob/a0d095385d4ffbec3cf6081af9f4019220037465/roadmap/STATUS.md#next-for-0506). None returned `42` before this change. All 77 comparisons now return `42` in fresh Node.js v22.22.1 Script contexts and both builds with and without forced collection. They include four [array](#array-descriptors) and five [arguments](#arguments-descriptors) controls. The remaining array control needs `Object.preventExtensions`. Two independent checks use [hidden arguments indices](#bulk-property-descriptors). Both return `42` here. Node.js v22.22.1 returns undefined and zero. Fourteen negative cases check error class, location and message.

The [realm fixture](../tests/unit/realms.npk) checks method metadata, initial order and retention after the input becomes unreachable. [Source sweeps](../tests/unit/eval_source.npk) interrupt a key conversion followed by nested getters, an indexed object's first named accessor and the second conversion of an array length. In the length test only the second conversion compiles a script. The one-byte code refusal must leave the original code pool unchanged.

Run each row with `--stats --gc-stress -p`. Repeat with the exact `--work-limit` and `--heap-bytes` shown and with both raised by one. Each run returned `42` with matching counters, one collection per request and zero live cells after teardown. Hold one limit exact and test all smaller work limits, then heap sizes from zero in steps of 17 below peak plus one byte below peak. Each build reported 12,677 clean refusals with exit 6, `LimitError`, no stdout and no live cells after teardown.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let o={},r=Reflect.defineProperty(o,'x',{value:42});r&&!Reflect.defineProperty(o,'x',{value:0})?o.x:0` | 711 | 12,504 | 80 |
| `let k=Symbol(),o={};Object.defineProperty(o,k,{get(){return this.n},set(v){this.n=v}});o[k]=42;o[k]` | 1,621 | 25,812 | 165 |
| `let n=0,k={toString(){n++;return 'x'}},d={get value(){n++;return 40}},o={};Object.defineProperty(o,k,d);o.x+n` | 493 | 12,050 | 71 |
| `let o={},d={get enumerable(){this.value=42;delete this.get;return 1},get:0};Object.defineProperty(o,'x',d);o.propertyIsEnumerable('x')?o.x:0` | 607 | 12,756 | 72 |
| `let a=[0,1,2];Object.defineProperty(a,1,{configurable:false});!Reflect.defineProperty(a,'length',{value:0,writable:false})&&a.length===2&&!(2 in a)&&!Object.getOwnPropertyDescriptor(a,'length').writable?42:0` | 991 | 13,898 | 94 |
| `let a=[],n=0;Object.defineProperty(a,'length',{value:{valueOf(){n++;return 40}}});a.length+n` | 492 | 7,656 | 68 |
| `function f(x){x=40;Object.defineProperty(arguments,0,{writable:false});x=2;return arguments[0]+x}f(1)` | 475 | 12,036 | 70 |
| `function F(a){}Object.defineProperty(F,'name',{value:'x'});Reflect.defineProperty(F,'length',{value:42})&&F.name==='x'?F.length:0` | 802 | 13,344 | 85 |

In a disposable copy of [advance_definition](../src/vm/define_property.npk), replace the Reflect boolean result with `raw boolean_value(true)`. Run the first table row with `--gc-stress -p`. Each faulty build returned `0` where the clean build returned `42`.

Run the loops below at 100 and 10,000 iterations with `--stats --heap-bytes 32768 -p`, with and without `--gc-stress`. Both builds returned `42` and agreed on all counters. Each run left zero live cells. At both iteration counts forced collection held the peaks at 8,114 bytes for a data update, 12,804 for an indexed getter and 13,264 for a rejected edit.

```js
let o={},d={value:42,writable:true};for(let i=0;i<10000;i++){o.x=1;Object.defineProperty(o,'x',d)}o.x
let a=[],d={get get(){return ()=>42},configurable:true};for(let i=0;i<10000;i++){Reflect.defineProperty(a,1,d);if(a[1]!==42)throw 1}42
let o={},d={value:0};Object.defineProperty(o,'x',{value:42});for(let i=0;i<10000;i++){if(Reflect.defineProperty(o,'x',d))throw 1}o.x
```

The [differential checks](../tests/cli/differential.py) add 2,048 ordinary definitions, 1,024 observable conversions and 1,536 indexed definitions. Compare the completion, flags, side effects and errors under forced collection. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences that drop the key, descriptor and public methods and 512 more starting with protected array and arguments properties. Follow each operation through later mutations and collections.

Compare the [optional object probe](../tests/test262/README.md#optional-object-and-function-probe) against [#112](https://github.com/shaglama/npkjs/pull/112) by path and variant. Both builds agreed on every record. All 853 previous passes remain. Of the original 3,209 variants, 243 more pass, 86 reach unsupported behavior and 15 now reach a ReferenceError instead of a TypeError. Of the 2,274 new variants, two previously passed. Their 692 current passes include both methods. The 14 new-directory TypeError results reach missing `Object.preventExtensions` or `Object.freeze`. Both variants of `15.2.3.6-4-625gs.js` need a global `var` declaration to create an own property. Keep the probe separate from the scored selections.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.defineProperty | 2,250 | 686 | 524 | 240 | 800 | 0 | 0 |
| Reflect.defineProperty | 24 | 6 | 10 | 0 | 8 | 0 | 0 |
| Full object probe | 5,483 | 1,788 | 1,562 | 884 | 1,125 | 2 | 122 |

### Defining multiple properties

Run `scripts/test.sh`. The [CLI tests](../tests/cli/define_properties.py) start with the 24 [handoff programs from #113](https://github.com/shaglama/npkjs/blob/83722500d3dd2c0ab2befbdb6de66f15b4b8c2ea/roadmap/STATUS.md#next-for-0506). All 71 positive cases returned `42` in fresh Node.js v22.22.1 Script contexts and both npkjs builds with and without forced collection. Two cases grow the queue through 128 getters before the final descriptor compiles a script or throws. Fifteen diagnostics check the failure site and class. The [prototype tests](../tests/cli/prototype_reads.py) check the null collection separately.

The [realm fixture](../tests/unit/realms.npk) checks method shape, initial order and a copy retained across deletion and collection. The optional probe exposed an internal error in `Object.defineProperties({},this)`. The two permanent Reflect roots were inserted into the temporary key snapshot. Initialize the namespace before starting the snapshot and check its identity after the call. Test with and without first reading `Reflect`.

The [source sweeps](../tests/unit/eval_source.npk) cover a Symbol accessor, the second conversion of an array length and a global descriptor collection. In the first two cases, weakly interned field names can disappear before the next descriptor lookup. Both builds made 191 and 102 requests respectively from the command line, rising to 195 and 112 under forced collection. Prepending `let pinned=['get','set','enumerable','configurable','writable','value'];` made the counts equal across collection modes at 192 and 103. The native sweeps require the measured differences and exercise every additional refusal. Work and code size must still agree.

Run each row with `--stats --gc-stress -p`. Repeat with the exact `--work-limit` and `--heap-bytes` shown and with both raised by one. Each returned `42` with one collection per request and zero live cells after teardown. Check every smaller work limit with the exact heap limit, then the exact work limit with every seventeenth heap budget starting at zero and the last byte below the peak. Both builds reported 14,785 clean refusals with exit 6, `LimitError`, no standard output and no live cells.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let o={},r=Object.defineProperties(o,{x:{value:40},y:{get(){return 2}}});r===o&&!o.propertyIsEnumerable('x')?o.x+o.y:0` | 709 | 12,566 | 81 |
| `let o=Object.create(null,{['__proto__']:{value:42}});Object.getPrototypeOf(o)===null?o.__proto__:0` | 546 | 8,126 | 68 |
| `let d={get x(){Object.defineProperty(this,'y',{enumerable:true});return {value:40}}};Object.defineProperty(d,'y',{value:{value:2},configurable:true});let o=Object.create({},d);o.x+o.y` | 926 | 12,876 | 93 |
| `let s='',k=Symbol(),d={[k]:{get value(){s+='s'}},z:{get value(){s+='z'}},2:{get value(){s+='2'}},1:{get value(){s+='1'}}};Object.defineProperties({},d);s==='12zs'?42:0` | 2,028 | 27,032 | 208 |
| `let o={x:1},d={x:{value:41},get y(){return {value:o.x}}};Object.defineProperties(o,d);o.x+o.y` | 608 | 12,312 | 78 |
| `let o={},d={get value(){return {n:42}}};let a=Object.defineProperties(o,{x:d,y:{get value(){return eval('2')}}});a.x.valueOf().n` | 665 | 13,080 | 95 |
| `let a=[40,1,2];Object.defineProperty(a,1,{configurable:false});try{Object.defineProperties(a,{length:{value:0,writable:false},x:{value:1}})}catch{!('x' in a)&&!(2 in a)?a[0]+a.length:0}` | 824 | 12,850 | 85 |
| `let a=[40,1],n=0,d={length:{value:{valueOf(){n++;return 1}}},get x(){return {value:n}}};Object.defineProperties(a,d);a.length===1&&a.x===0?a[0]+n:0` | 668 | 12,294 | 86 |
| `this.x={value:42};Object.create(null,this).x` | 541 | 12,224 | 72 |

In a disposable copy of [the definition job](../src/vm/define_property.npk), send each converted proposal directly to application. On success truncate the just-applied row and resume the next snapshot key. Run lines 10, 11 and 14 from the linked handoff under forced collection. Each clean build returned `42` on all three. Both faulty builds returned `82`, `0` and `40`, detecting an early write, a write surviving failed conversion and a skipped getter effect.

Run these loops at 100 and 10,000 iterations with `--heap-bytes 32768 --stats -p` in both collection modes. The builds agreed on all counters, returned `42` and left zero live cells. With forced collection the peaks stayed at 12,102, 12,078 and 12,152 bytes respectively.

```js
let o={},d={x:{value:42,writable:true}};for(let i=0;i<10000;i++){o.x=1;Object.defineProperties(o,d)}o.x
let a,d={x:{get(){return 42}}};for(let i=0;i<10000;i++){a=Object.create(null,d);if(a.x!==42)throw 1}42
let o={},d={x:{value:0},get y(){throw 1}};for(let i=0;i<10000;i++){try{Object.defineProperties(o,d)}catch{}}'x' in o?0:42
```

The [effect matrix](../tests/cli/differential.py) adds 1,024 ordinary definitions, 1,024 collections with observable changes and 512 array length conversions. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences with saved methods and Symbol keys, plus 512 with indexed targets. Drop the original input, collect, edit the result and observe both data and accessor behavior in later scripts.

Compare the [optional object probe](../tests/test262/README.md#optional-object-and-function-probe) by path and variant against [#113](https://github.com/shaglama/npkjs/pull/113). The original 5,483 variants retained every pass and gained 234, including two each for `Object.getOwnPropertyDescriptor` and `Reflect.getPrototypeOf`. The new directory adds 312 passes from a previous zero. Of the 150 newly unsupported [creation cases](#prototype-reads-and-creation) recorded at #109, 146 now pass. Four reach missing `Object.getOwnPropertyNames` and need `Object.getOwnPropertySymbols` as well. The four remaining TypeErrors under `defineProperties` reach missing `Object.preventExtensions`. Keep this probe out of the scored baselines.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Object.create | 640 | 244 | 214 | 108 | 74 | 0 | 0 |
| Object.defineProperties | 1,264 | 312 | 310 | 108 | 534 | 0 | 0 |
| Full object probe | 6,747 | 2,334 | 1,874 | 756 | 1,659 | 2 | 122 |

### Reflect property access

Run `scripts/test.sh`. The [CLI tests](../tests/cli/reflect_access.py) start with the 30 [examples from #114](https://github.com/shaglama/npkjs/blob/02679afb79880f149e78930d4cc12a3386f0213a/roadmap/STATUS.md#next-for-0506). Each of the 88 successful programs returns `42` in a fresh Node.js v22.22.1 Script context and at both optimization levels with and without forced collection. The 47 diagnostics cover invalid targets, construction, failed length conversion, unavailable intrinsics and recursive bound accessors that add no guest frames.

The [realm checks](../tests/unit/realms.npk) verify shape and creation order, detach all four methods, collect the heap and use saved references in another script. The [source sweeps](../tests/unit/eval_source.npk) compile code in a getter, a setter, the second array length conversion and the key conversion for deletion. Retry every work and allocation cutoff and both sides of the code size boundary.

Run each row with `--stats --gc-stress -p`. Set `--work-limit` and `--heap-bytes` to the recorded values and repeat with both raised by one. All counters matched, including one collection per request and zero live cells after teardown. At the exact heap limit, try every smaller work limit. At the exact work limit, start at zero bytes and increase by 17 below the peak, including a separate run one byte below it. Each build returned `LimitError` with exit 6, empty stdout and no live cells on all 9,745 work and 11,607 heap refusals.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let o={get x(){return this.n}},r={n:42};Reflect.get(o,'x',r)` | 408 | 12,418 | 70 |
| `let o={},k={[Symbol.toPrimitive]:function(h){o.x=h==='string'?42:0;return 'x'}};Reflect.get(o,k)` | 1,585 | 26,164 | 164 |
| `let o={x:42},n=0,k={toString(){n++;return 'x'}};Reflect.has(o,k)&&Reflect.get(o,k)===42&&Reflect.deleteProperty(o,k)&&n===3?42:0` | 682 | 13,730 | 85 |
| `'use strict';let o=Object.defineProperty({},'x',{value:42});!Reflect.deleteProperty(o,'x')&&Reflect.deleteProperty(o,'y')?o.x:0` | 707 | 12,978 | 79 |
| `function f(x){x=42;let n=Reflect.get(arguments,0);return Reflect.deleteProperty(arguments,0)&&!Reflect.has(arguments,0)?n:0}f(0)` | 622 | 13,652 | 84 |
| `let k=Symbol(),o=Object.defineProperty({},k,{get(){return eval('this.n')}});Reflect.get(o,k,{n:42})` | 1,754 | 27,412 | 192 |
| `let p={x:0},o={};Reflect.set(p,'x',42,o)&&p.x===0?o.x:0` | 413 | 12,304 | 66 |
| `let p={set x(v){this.n=v+2}},o={};Reflect.set(p,'x',40,o)&&!Object.hasOwn(o,'x')?o.n:0` | 511 | 13,262 | 77 |
| `let a=[40,0,1];Object.defineProperty(a,1,{configurable:false});!Reflect.set(a,'length',0)&&!(2 in a)?a[0]+a.length:0` | 613 | 12,762 | 78 |
| `let a=[40],n=0,v={valueOf(){n++;return 1}};Reflect.set({},'length',v,a)&&n===2?a[0]+n:0` | 467 | 12,406 | 72 |
| `let n=0,o=Object.defineProperty({},'x',{set:(0).constructor});Reflect.set(o,'x',{valueOf(){n++;return 1}})&&n===1?42:0` | 762 | 14,136 | 99 |
| `let a=[42],n=0,v={valueOf(){n++;Object.defineProperty(a,'length',{writable:false});return 1}};Reflect.set(a,'length',v)&&n===2?a[0]:0` | 747 | 13,282 | 91 |
| `let a=[42],n=0,v={valueOf(){if(++n===2)throw a[0];return 0}};try{Reflect.set(a,'length',v)}catch(e){a.length===1?e:0}` | 474 | 12,502 | 73 |

In a disposable copy of [the Reflect job](../src/vm/reflect_access.npk), always use the target as the receiver. Run lines 2 and 18 of the linked examples. The getter returns `undefined` and the data write test returns `0`. Force a successful boolean after every deletion attempt. Line 12 returns `0`. Both builds detected both changes with forced collection.

Run these loops at 100 and 10,000 iterations using `--heap-bytes 32768 --stats -p` with and without `--gc-stress`. Both builds returned `42`, agreed on the counters and retained no live cells. With forced collection, peak usage stayed at 13,416, 27,192, 12,624 and 12,502 bytes respectively.

```js
let o={get x(){return this.n},set x(v){this.n=v}},r={};for(let i=0;i<10000;i++){if(!Reflect.set(o,'x',42,r)||Reflect.get(o,'x',r)!==42)throw 0}r.n
let o={},k=Symbol();for(let i=0;i<10000;i++){if(!Reflect.set(o,k,42)||!Reflect.has(o,k)||!Reflect.deleteProperty(o,k))throw 0}Reflect.has(o,k)?0:42
let o={set x(v){throw v}},n=0;for(let i=0;i<10000;i++){try{Reflect.set(o,'x',42)}catch(e){n=e}}n
let a=[42],v={valueOf(){return 1}};for(let i=0;i<10000;i++){if(!Reflect.set({},'length',v,a))throw 1}a[0]
```

The [effect matrix](../tests/cli/differential.py) adds 512 key conversions and target checks, 1,024 receiver cases and 512 length writes. The [session matrix](../tests/cli/session_matrix.py) adds 1,024 sequences of seven scripts. Vary the key, descriptor, receiver, inherited lookup and direct or evaluated call. Observe the receiver and original property separately after setter throws, successful writes and deletions.

Compare the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) by path and variant with [#114](https://github.com/shaglama/npkjs/pull/114). All 6,747 previous records stayed identical. The four new directories yielded 44 passes from zero. Of the new mismatches, 24 variants refer to the missing `TypeError` constructor, four need `Proxy` and two call `Object.freeze` before checking a rejected deletion. Both variants of `Reflect/deleteProperty/return-boolean.js` pass with [integrity methods](#object-integrity). Keep helper failures separate from guest outcomes.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reflect.get | 22 | 10 | 6 | 0 | 6 | 0 | 0 |
| Reflect.has | 20 | 6 | 8 | 0 | 6 | 0 | 0 |
| Reflect.deleteProperty | 22 | 6 | 10 | 0 | 6 | 0 | 0 |
| Reflect.set | 36 | 22 | 6 | 0 | 8 | 0 | 0 |
| Full object probe | 6,847 | 2,378 | 1,904 | 756 | 1,685 | 2 | 122 |

### Enumeration and assignment

Run `scripts/test.sh`. The [CLI tests](../tests/cli/enumeration.py) begin with the 28 [handoff examples from #115](https://github.com/shaglama/npkjs/blob/42f36fd448e62a09e06b7912faee88491afb18f9/roadmap/STATUS.md#next-for-0506). All 90 positive programs return `42` in fresh Node.js v22.22.1 Script contexts and both builds, with and without forced collection. The 43 diagnostics cover argument and constructor checks, rejected assignments, array length errors, unavailable descriptors and recursion.

The [realm tests](../tests/unit/realms.npk) verify shape, name order, saved methods and nested entry pairs retained across collection after releasing the source. Exercise deletion and recreation above bit 31, including `Reflect.setPrototypeOf`, global `Reflect` and `Function.prototype.bind`. The [source sweeps](../tests/unit/eval_source.npk) cover compilation during a getter, a setter and the second array length conversion, plus Symbol filtering. Repeat at each work and allocation cutoff and at the code size boundary.

Run the following scripts with `--gc-stress --stats -p`, then set `--work-limit` and `--heap-bytes` to the values in each row and repeat with both raised by one. The successful runs returned `42` with identical counters, one collection per request and zero live cells after teardown. Check every lower work limit at the exact heap bound. At the exact work limit, check lower heap sizes from zero in steps of 17 bytes and one byte below the peak. Each build reported `LimitError` with exit 6, empty stdout and zero live cells for all 9,790 work and 10,747 heap refusals.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| `let s=Symbol(),o={[s]:0,b:1,10:2,2:3,a:4};let k=Reflect.ownKeys(o);k.length===5&&k[0]==='2'&&k[1]==='10'&&k[2]==='b'&&k[3]==='a'&&k[4]===s?42:0` | 1,648 | 27,048 | 173 |
| `let a=Symbol(),b=Symbol(),o={[a]:0,x:2,[b]:40};delete o[a];o[a]=2;let k=Object.getOwnPropertySymbols(o);k.length===2&&k[0]===b&&k[1]===a?o[b]+o[a]:0` | 1,587 | 25,942 | 161 |
| `let o={x:0,y:42,z:2};delete o.x;o.x=3;let k=Object.keys(o);k.length===3&&k[2]==='x'?o[k[0]]:0` | 429 | 7,912 | 64 |
| `function f(x){x=42;let k=Reflect.ownKeys(arguments);return k.length===4&&k[0]==='0'&&k[1]==='length'&&k[2]==='callee'&&k[3]===Symbol.iterator?arguments[k[0]]:0}f(0)` | 1,655 | 26,664 | 169 |
| `let n=0,o={get x(){delete this.y;this.z=0;return ++n},y:2};let a=Object.values(o);a.length===1&&n===1?a[0]+41:0` | 414 | 11,972 | 64 |
| `let o={get x(){Object.defineProperty(this,'y',{enumerable:true});return 40}};Object.defineProperty(o,'y',{configurable:true,value:2});let a=Object.entries(o);a.length===2&&a[1][0]==='y'?a[0][1]+a[1][1]:0` | 729 | 12,806 | 83 |
| `let o={get x(){return eval('this.n+2')},n:40},a=Object.entries(o);Array.isArray(a)&&Array.isArray(a[0])&&a[0][0]==='x'?a[0][1]:0` | 780 | 15,656 | 123 |
| `let o={};Object.assign(o,null,{x:40},undefined,{y:2})===o?o.x+o.y:0` | 395 | 7,722 | 61 |
| `let p={set x(v){this.n=v+2}},o=Object.create(p);Object.assign(o,{x:40});!Object.hasOwn(o,'x')?o.n:0` | 610 | 13,074 | 73 |
| `let p={x:40,y:0},o={set x(v){p.y=2;this.n=v}};Object.assign(o,p);o.n+o.y` | 447 | 8,348 | 66 |
| `let o=Object.defineProperty({},'y',{value:2});try{Object.assign(o,{x:40,y:0,z:3})}catch{!('z' in o)?o.x+o.y:0}` | 611 | 12,770 | 76 |
| `let a=[40,0],n=0,v={valueOf(){return ++n===1?1:eval('1')}};Object.assign(a,{length:v});a.length===1?a[0]+n:0` | 485 | 12,500 | 80 |

In a disposable copy, change [save_own_keys](../src/vm/own_keys.npk) to count and copy only the initially enumerable keys. Size the vector for the filtered count. Line 13 of the handoff now returns `0` because the getter cannot reveal the second key. In [advance_set](../src/vm/reflect_access.npk), replace the descriptor lookup with `write_receiver`. This bypasses inherited setters and rejects own accessors. Line 21 returns `0` and line 23 throws `TypeError` at column 60. Both builds caught all three changes with forced collection.

Repeat these loops at 100 and 10,000 iterations with `--heap-bytes 32768 --stats -p` in both collection modes. Both builds agreed on counters, returned `42` and retained no live cells. Forced collection kept the four peak sizes at 7,926, 12,278, 8,122 and 8,218 bytes respectively, including the loop that discards a partially built result on every iteration.

```js
let o={x:40,y:2};for(let i=0;i<10000;i++){let k=Object.keys(o);if(k.length!==2)throw 1}42
let o={x:{n:40},get y(){return 2}};for(let i=0;i<10000;i++){let a=Object.entries(o);if(a[0][1].n+a[1][1]!==42)throw 1}42
let o={x:1,get y(){throw 42}},n=0;for(let i=0;i<10000;i++){try{Object.values(o)}catch(e){n=e}}n
let r={set x(v){this.n=v}},o={get x(){return 42}};for(let i=0;i<10000;i++){Object.assign(r,o)}r.n
```

The [effect comparison](../tests/cli/differential.py) adds 1,024 key lists, 1,024 changes during enumeration and 1,024 assignment cases. Observe the order of reads, inherited writes, changes to later sources and effects before throws. The [session comparison](../tests/cli/session_matrix.py) adds 512 sequences retaining results after dropping the source and methods, and 512 observing assignment effects after a later collection.

Compare each [unscored probe](../tests/test262/README.md#optional-object-and-function-probe) record by path and variant against [#115](https://github.com/shaglama/npkjs/pull/115). Both builds retained the 2,378 prior passes and gained 26 more from the same selection. The two `Object/getOwnPropertyDescriptors/primitive-numbers.js` variants advanced from `TypeError` to `ReferenceError`. The four remaining `Object.create` controls from #109 now pass. The seven new directories contributed 182 passes from zero. Revisit all 22 new runtime `TypeError` outcomes with integrity levels. Six check the integrity of the `Object.keys` output and sixteen set up assignment targets using `freeze`, `seal` or `preventExtensions`.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reflect.ownKeys | 26 | 8 | 12 | 0 | 6 | 0 | 0 |
| Object.getOwnPropertyNames | 90 | 42 | 18 | 28 | 2 | 0 | 0 |
| Object.getOwnPropertySymbols | 24 | 8 | 12 | 0 | 4 | 0 | 0 |
| Object.keys | 118 | 54 | 26 | 36 | 2 | 0 | 0 |
| Object.values | 40 | 20 | 12 | 2 | 6 | 0 | 0 |
| Object.entries | 42 | 18 | 10 | 8 | 6 | 0 | 0 |
| Object.assign | 76 | 32 | 36 | 2 | 6 | 0 | 0 |
| Full object probe | 7,263 | 2,586 | 2,004 | 832 | 1,717 | 2 | 122 |

### Object prototype methods

The first 28 programs in [the CLI suite](../tests/cli/object_prototype.py) reproduce [the handoff at #116](https://github.com/shaglama/npkjs/blob/0bf0b92d0728a16e52d1f577fd45799826eeac83/roadmap/STATUS.md#next-for-0506). Evaluate each program separately with `-p` and `--gc-stress -p` at O0 and O2, then in fresh Node.js v22.22.1 Script contexts. All 78 positive programs return `42`. The 28 diagnostics cover nullish receivers, invalid methods, constructor misuse, prototype cycles, locked properties, recursion and guarded descriptors.

Run `scripts/test.sh`. The [realm fixture](../tests/unit/realms.npk) reads methods in a different order from the [initial names](../src/vm/realm.npk), checks each function and the accessor pair, compares all twelve descriptor keys, deletes the six properties and calls saved functions after a collection. The [source sweeps](../tests/unit/eval_source.npk) force reentry through a method getter, two key conversions and a Symbol setter. A getter that invokes the locale method while a tag read is serving as a setter must finish before the setter discards its result. The following regression formerly exited with code 85 at O0.

```js
let o={n:41,toString(){this.n++;return 'X'}};Object.defineProperty(o,Symbol.toStringTag,{get:Object.prototype.toLocaleString});Object.defineProperty(o,'x',{set:Object.prototype.toString});(o.x=2)===2?o.n:0
```

In a disposable build, convert the delegated object result in [LocaleResult](../src/vm/forward.npk) to a string using the String hint and `Conversion.String` before returning it. Line 3 of the handoff now returns `undefined`. In [lookup_accessor](../src/vm/object_query.npk), continue to the parent's descriptor on a data match. Line 22 now returns `0`. Both builds reproduced both failures with forced collection.

Use the numbered handoff lines below with `--gc-stress --stats -p`. At the exact `--work-limit` and `--heap-bytes` bounds and again with both raised by one, both builds returned `42` with the same counters and one collection per request. Try every smaller work limit at the exact heap bound. At the exact work limit, try all lower heap sizes in steps of 17 starting from zero and one byte below the peak. Each build reported `LimitError`, exit 6, empty stdout and zero live cells for 8,357 work and 9,458 heap refusals.

| Handoff line | Work | Peak bytes | Requests |
| ---: | ---: | ---: | ---: |
| 2 | 385 | 7,720 | 59 |
| 4 | 511 | 12,850 | 77 |
| 8 | 630 | 12,878 | 77 |
| 11 | 470 | 12,414 | 64 |
| 12 | 539 | 12,890 | 69 |
| 15 | 533 | 12,872 | 71 |
| 18 | 734 | 13,958 | 82 |
| 19 | 638 | 8,886 | 66 |
| 21 | 781 | 13,240 | 72 |
| 23 | 1,663 | 25,864 | 162 |
| 27 | 669 | 13,052 | 75 |
| 28 | 804 | 13,860 | 99 |

Repeat each loop at 100 and 10,000 iterations with `--heap-bytes 32768 --stats -p` in both collection modes. Both builds agreed on all counters and returned `42` with zero live cells. With forced collection the peaks stayed at 7,816, 7,906, 8,188 and 7,926 bytes respectively.

```js
let o={n:42,get toString(){return function(){return this.n}}};for(let i=0;i<10000;i++){if(o.toLocaleString()!==42)throw 0}42
let p={n:42},q={},o={};for(let i=0;i<10000;i++){o.__proto__=q;o.__proto__=p}o.n
let o={};for(let i=0;i<10000;i++){o.__defineGetter__('x',()=>42);if(o.__lookupGetter__('x')()!==42)throw 0;delete o.x}42
let o={get toString(){throw 42}},n=0;for(let i=0;i<10000;i++){try{o.toLocaleString()}catch(e){n=e}}n
```

The [effect comparison](../tests/cli/differential.py) adds 1,024 cases each for locale delegation, the prototype accessor and the four legacy accessor methods. Check getter and method calls, primitive and object parents, data shadows, inherited setters and abrupt completions. The [session matrix](../tests/cli/session_matrix.py) adds 512 sequences per group. Drop references to methods and inputs, then check returned objects, changed links and saved endpoints after collection.

Compare [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) records by path and variant with [#116](https://github.com/shaglama/npkjs/pull/116). Only the two `Object/getOwnPropertyDescriptor/15.2.3.3-4-33.js` variants changed in the old selection. Both advanced from `TypeError` to pass. The six new directories contributed 52 passes from zero. Their remaining six runtime `TypeError` outcomes come from `define-non-extensible.js` and `set-non-extensible.js`. The [integrity checks](#object-integrity) record the new outcomes. Both builds produced identical reports.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `toLocaleString` | 22 | 8 | 8 | 2 | 4 | 0 | 0 |
| `__proto__` | 30 | 8 | 16 | 0 | 6 | 0 | 0 |
| `__defineGetter__` | 22 | 2 | 10 | 0 | 10 | 0 | 0 |
| `__defineSetter__` | 22 | 2 | 10 | 0 | 10 | 0 | 0 |
| `__lookupGetter__` | 32 | 16 | 10 | 0 | 6 | 0 | 0 |
| `__lookupSetter__` | 32 | 16 | 10 | 0 | 6 | 0 | 0 |
| Full object probe | 7,423 | 2,640 | 2,066 | 834 | 1,759 | 2 | 122 |

### Object integrity

The first 30 programs in [the CLI suite](../tests/cli/integrity.py) reproduce [the handoff at #117](https://github.com/shaglama/npkjs/blob/8f3281fc6c13dc73c2ae8420c94579eb2dc95cc1/roadmap/STATUS.md#next-for-0506). Run each with `-p` and `--gc-stress -p` at O0 and O2. All 87 positive cases return `42`. Check 42 diagnostics for primitive Reflect targets, invalid construction, strict writes and deletion, failed descriptor or prototype updates, assignment, incomplete intrinsic descriptors and caught engine errors.

Fresh Node.js v22.22.1 Script contexts agree on 85 results. The following two programs return `0` there. Keep both as independent checks in [the comparison](../tests/cli/differential.py).

```js
let a=Object.seal([]);!Object.isFrozen(a)&&Reflect.set(a,'length',42)?a.length:0
let a=Object.preventExtensions(Array(3));Object.freeze(a);!Reflect.set(a,'length',42)&&!Object.getOwnPropertyDescriptor(a,'length').writable?42:0
```

In the first program `length` remains writable. [TestIntegrityLevel](https://262.ecma-international.org/17.0/#sec-testintegritylevel) therefore returns false for frozen. In the second program even an array consisting only of holes has an own `length`. [SetIntegrityLevel](https://262.ecma-international.org/17.0/#sec-setintegritylevel) must make that property read-only. Node reports the first array as frozen and allows the second length write.

Run `scripts/test.sh`. The [realm tests](../tests/unit/realms.npk) check method identity, names, arity, flags, initial ordering and saved methods across deletion and collection. The [source sweeps](../tests/unit/eval_source.npk) cover a Symbol and an accessor, a sparse array, a mapped argument and a constructor with a deferred prototype. Under forced collection the sparse case needs one extra request. Sweep that request too.

Use the numbered handoff programs below with `--gc-stress --stats -p`. Both builds returned `42` at the measured work and heap bounds and again with both increased by one. Each request triggered a collection. At the exact heap bound, try every smaller work limit. At the exact work bound, try every smaller multiple of 17 bytes and one byte below the peak. Both builds reported exit 6, `LimitError`, empty stdout and zero live cells for 9,557 work and 10,631 heap refusals per build.

| Handoff line | Work | Peak bytes | Requests |
| ---: | ---: | ---: | ---: |
| 2 | 670 | 13,682 | 78 |
| 3 | 552 | 13,054 | 73 |
| 5 | 730 | 13,304 | 83 |
| 8 | 526 | 13,156 | 79 |
| 11 | 818 | 13,982 | 91 |
| 12 | 544 | 12,776 | 70 |
| 13 | 1,809 | 27,480 | 181 |
| 15 | 514 | 12,574 | 74 |
| 16 | 889 | 16,360 | 123 |
| 20 | 550 | 13,140 | 81 |
| 24 | 667 | 13,790 | 83 |
| 28 | 1,288 | 17,144 | 117 |

Repeat these loops with `--heap-bytes 32768 --stats -p`, replacing every `10000` in the short run with `100`. Both builds and both collection modes returned `42` at each size with zero live cells. Peak bytes with `--gc-stress` stayed at 26,018, 8,106, 12,750 and 13,122 respectively.

```js
let k=Symbol();for(let i=0;i<10000;i++){let o={[k]:42};Object.freeze(o);if(!Object.isFrozen(o)||o[k]!==42)throw 0}42
for(let i=0;i<10000;i++){let a=Object.seal([,1]);a[1]=42;if(!Object.isSealed(a)||a[1]!==42)throw 0}42
function f(x){Object.freeze(arguments);x=0;return arguments[0]}for(let i=0;i<10000;i++){if(f(42)!==42)throw 0}42
let n=0;for(let i=0;i<10000;i++){let o={};Reflect.preventExtensions(o);try{Object.defineProperty(o,'x',{value:1})}catch{n++}}n===10000?42:0
```

In disposable builds, skip Symbol keys and array length in [the descriptor walk](../src/vm/integrity.npk). Handoff lines 13 and 16 independently changed to `0` under forced collection at O0 and O2. Line 13 inspects the Symbol descriptor and line 16 tries a real length write, so a matching defect in the integrity query cannot hide the missing edit.

The [effect comparison](../tests/cli/differential.py) adds 1,024 cases each for descriptors, indexed objects and receiver writes. Observe getter and setter calls, mutation results, parameter values and exceptions. The [session matrix](../tests/cli/session_matrix.py) adds 1,024 sequences that delete a public method and invoke a saved reference, plus 512 sequences observing holes, lengths and parameter mappings across collections.

Compare the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) with [#117](https://github.com/shaglama/npkjs/pull/117) by path and variant. Both builds produced identical reports. All 2,640 earlier passes remain. Of the 70 previous `TypeError` outcomes that changed, 48 passed and 22 reached `ReferenceError`. The eight new directories went from zero to 241 passes.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Object.freeze` | 104 | 35 | 23 | 0 | 46 | 0 | 0 |
| `Object.isExtensible` | 76 | 44 | 30 | 0 | 2 | 0 | 0 |
| `Object.isFrozen` | 118 | 70 | 46 | 0 | 2 | 0 | 0 |
| `Object.isSealed` | 66 | 20 | 44 | 0 | 2 | 0 | 0 |
| `Object.preventExtensions` | 78 | 27 | 9 | 0 | 42 | 0 | 0 |
| `Object.seal` | 186 | 41 | 93 | 8 | 44 | 0 | 0 |
| `Reflect.isExtensible` | 16 | 2 | 8 | 0 | 6 | 0 | 0 |
| `Reflect.preventExtensions` | 20 | 2 | 12 | 0 | 6 | 0 | 0 |
| Full object probe | 8,087 | 2,929 | 2,283 | 842 | 1,909 | 2 | 122 |

Of the 14 outcomes flagged in #113, ten pass and four now reach `ReferenceError`. All four from #114 reach `ReferenceError`. Both variants of `Reflect/deleteProperty/return-boolean.js` from #115 pass. Of the 28 outcomes flagged in #116 and #117, all six `Object.keys` variants and ten `Object.assign` variants now pass.

All 22 changed variants that now reach `ReferenceError` use `assert.throws(TypeError, …)` in eleven files. They cover six assignment, six legacy prototype, four single definition, four bulk definition and two static prototype setter variants. The missing error constructor raises `ReferenceError` before the callback runs. Recheck them in [05.12](steps/05-objects.md). The CLI suite checks the underlying exceptions directly.

### Reflect calls and construction

The first 32 [CLI programs](../tests/cli/reflect_calls.py) reproduce [the handoff at #118](https://github.com/shaglama/npkjs/blob/cd15d581ecc4bc7b9d0fcadeab840eba562f3739/roadmap/STATUS.md#next-for-0506). Run each program in a fresh Node.js v22.22.1 Script context and with `-p` and `--gc-stress -p` at O0 and O2. All 95 positive cases return `42`. Check the relative order of list reads, prototype getters, coercion and Function parsing. Include [Symbol](https://262.ecma-international.org/17.0/#sec-symbol-description) and [BigInt](https://262.ecma-international.org/17.0/#sec-bigint-constructor) both as distinct new targets and as constructors that throw after list expansion.

Run `scripts/test.sh`. Under forced collection each method passes 65,537 arguments, and a strict `Reflect.apply` loop makes 1,000 tail calls. A list containing itself forwards the call until the 5,000-unit work limit. Check 40 more diagnostics for invalid methods, targets, lists, lengths, stack capacity and recursion. Keep the 256-frame construction cases in [the trace comparison](#todays-gates). A suspended parent job on every direct handoff can exhaust the call budget one frame early.

The [realm tests](../tests/unit/realms.npk) check initial keys, saved methods after deletion, a getter in an earlier script and a bound new target retained by a returned arrow through collection. The [source sweeps](../tests/unit/eval_source.npk) check an argument getter, a bound constructor, a getter on a bound new target and a generated function with a different prototype.

On a loaded machine two different O0 sweeps exceeded ten seconds in the 256-way split. Group 4 took 17.14 seconds on its own, including 3.48 seconds of user CPU time. [The revised split](#todays-gates) keeps the ten-second deadline. To audit it, copy the source fixture under `build/`, retain the successful measurements and replace only the three inner retry calls with output of the source, collection mode, limit kind and cutoff. Compare the sorted records from `check_source_sweeps(-1)` with the combined output from all shards, and check for duplicates. At O0 and O2 both inventories contained exactly 131,259 distinct records for 83 sources. Each mode covered 57,689 work limits and 249 code limits. There were 7,684 allocation indices in ordinary execution and 7,699 with forced collection. The regular gate executes the actual retries. During the same period of heavy load the separate `scripts` group exceeded ten seconds once. It passed on its own in 4.61 seconds and again in the full gate. Both builds accepted `sweep-2047` and rejected `sweep-2048`, `sweep--1`, `sweep-0x` and an empty selector with exit 2.

Use `--gc-stress --stats -p` with the numbered programs below. At the measured work and heap bounds and again with both increased by one, both builds returned `42` and collected on every request. Hold the heap bound fixed and try every smaller work allowance. At the exact work bound try every smaller multiple of 17 bytes and one byte below the peak. Both builds reported exit 6, `LimitError`, empty stdout and zero live cells for 7,118 work and 9,472 heap refusals each.

| Handoff line | Work | Peak bytes | Requests |
| ---: | ---: | ---: | ---: |
| 2 | 424 | 12,068 | 69 |
| 5 | 493 | 12,598 | 81 |
| 6 | 479 | 12,630 | 79 |
| 8 | 528 | 12,476 | 82 |
| 11 | 429 | 12,106 | 67 |
| 13 | 587 | 13,612 | 81 |
| 14 | 642 | 13,742 | 91 |
| 18 | 498 | 12,992 | 80 |
| 22 | 701 | 14,256 | 91 |
| 23 | 648 | 13,870 | 89 |
| 26 | 819 | 14,054 | 107 |
| 28 | 870 | 16,350 | 125 |

Use `--heap-bytes 32768 --stats -p` and repeat with `--gc-stress`. Run both sizes by replacing `10000` with `100` for the short run. Both builds in both collection modes returned `42` with zero live cells. Under forced collection the peaks stayed at 12,758, 13,748, 13,492 and 12,698 bytes respectively.

```js
let o={n:40},l={length:1,get 0(){return 2}};function f(x){return this.n+x}for(let i=0;i<10000;i++){if(Reflect.apply(f,o,l)!==42)throw 0}42
function F(x){this.n=x}let b=F.bind(0,42);for(let i=0;i<10000;i++){if(Reflect.construct(b,[]).n!==42)throw 0}42
function F(){this.n=new.target.x}let b=F.bind(0);b.x=42;for(let i=0;i<10000;i++){if(Reflect.construct(F,[],b).n!==42)throw 0}42
let n=0,l={get length(){throw 42}};for(let i=0;i<10000;i++){try{Reflect.construct(Object,l)}catch(e){n=e}}n
```

In disposable builds, accept a null list as empty by substituting the zero-arity target in [the list check](../src/vm/reflect_calls.npk). Handoff line 8 changed from `42` to `28`. In [guest dispatch](../src/vm/run.npk), bind the callee in place of the supplied new target. Line 14 changed to `0`. Both changes were visible under forced collection at O0 and O2.

The [effect comparison](../tests/cli/differential.py) adds 1,024 calls, 2,048 guest constructions and 1,024 native constructions. The [session comparison](../tests/cli/session_matrix.py) adds 1,024 sequences for each method. Invoke saved methods after deletion, drop references to inputs and observe the receiver, arguments, new target and prototype across collections.

Compare the [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) with [#118](https://github.com/shaglama/npkjs/pull/118) by path and variant. The reports at O0 and O2 are byte-identical. All 2,929 prior passes remain. Twelve more variants pass, including both variants of `Array/is-a-constructor.js`, three bound constructor tests and the two `new.target` tests using Reflect. Of these twelve, ten previously threw `TypeError` and two threw `ReferenceError`. The two new directories add ten passes.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Reflect.apply` | 18 | 4 | 8 | 0 | 6 | 0 | 0 |
| `Reflect.construct` | 20 | 6 | 8 | 0 | 6 | 0 | 0 |
| Full object probe | 8,125 | 2,951 | 2,287 | 842 | 1,921 | 2 | 122 |

All 16 runtime mismatches in the two new directories throw `ReferenceError`. To locate each failing identifier, concatenate the listed helpers and the test into a disposable script, then run both CLIs with `--gc-stress --diagnostic-json`. Seven files stop at `assert.throws(TypeError, …)`. The other file, `Reflect/apply/arguments-list-is-not-array-like-but-still-valid.js`, stops at `new Number()`. Recheck after the error and wrapper globals arrive. Keep the original per-script probe for reporting results.

### Object.fromEntries and Object.groupBy

Run `scripts/test.sh`. The first 34 [CLI programs](../tests/cli/object_iterables.py) reproduce [the handoff at #119](https://github.com/shaglama/npkjs/blob/cb480e4a19bf135f92335bdc8d022ba394d52277/roadmap/STATUS.md#next-for-0506). All 89 positive cases return `42` with `--stats -p` and `--gc-stress --stats -p`. Check the 20 additional failures for argument checks, iterator protocol violations, non-constructible methods, diagnostic frames, work and depth limits. The 256th callback can throw a catchable value. One more call reaches the host limit. An infinite source hits the work bound without invoking its `return` method.

Use a fresh Script context for each Node.js comparison. Node.js v22.22.1 returns `0` for handoff lines 13–15. It observes `return` after a failure in `next`, `done` or `value`. [AddEntriesFromIterable](https://262.ecma-international.org/17.0/#sec-add-entries-from-iterable) propagates these [IteratorStepValue](https://262.ecma-international.org/17.0/#sec-iteratorstepvalue) failures directly. Test the three results independently. Contrast a malformed entry, a failed entry read or a [grouping callback](https://262.ecma-international.org/17.0/#sec-groupby) throw, which requires [IteratorClose](https://262.ecma-international.org/17.0/#sec-iteratorclose).

The [realm tests](../tests/unit/realms.npk) check both function descriptors and the safe integer boundary without iterating 2⁵³ times. Keep a Symbol-keyed array reachable through a result after deleting the methods and dropping the input. The [source sweeps](../tests/unit/eval_source.npk) cover eval during key conversion, a callback with two open builders, a throwing cleanup method and a throwing `return` getter. Refuse each guest allocation, work allowance and final code byte. Require no open builders at exit and retry on the same heap when the resource can be restored.

Repeat the [shard audit](#reflect-calls-and-construction) on these 87 sources. Both builds produced 142,225 distinct records in each inventory. Each collection mode covered 62,539 work limits and 261 code limits. Ordinary execution checked 8,301 allocation indices and forced collection checked 8,324.

Use `--gc-stress --stats -p` on the following handoff lines. Require `42`, collection at every request and identical counters at the exact pair of bounds and again with both raised by one. With the heap bound fixed, try every smaller work allowance. With the work bound fixed, try all multiples of 17 below the heap bound and the last byte below it. Both builds refused 17,519 work limits and 16,276 heap limits with `LimitError`, no output and zero live bytes after collection.

| Handoff line | Work | Peak bytes | Requests |
| ---: | ---: | ---: | ---: |
| 2 | 1,954 | 28,976 | 229 |
| 4 | 959 | 15,592 | 133 |
| 7 | 1,984 | 29,024 | 224 |
| 9 | 1,585 | 25,822 | 169 |
| 10 | 1,627 | 25,982 | 176 |
| 12 | 1,652 | 26,090 | 178 |
| 14 | 1,565 | 25,820 | 167 |
| 16 | 926 | 15,376 | 134 |
| 20 | 918 | 15,430 | 141 |
| 25 | 906 | 15,206 | 138 |
| 27 | 1,644 | 26,034 | 181 |
| 29 | 1,799 | 27,032 | 196 |

Run each loop with `--heap-bytes 32768 --stats -p` in both collection modes. Replace all occurrences of `10000` with `100` and repeat. Each loop returned `42`. Peak bytes stayed constant between the two lengths. Ordinary peaks in order were 28,186, 28,064, 27,194 and 30,056 bytes. Forced collection peaks were 15,510, 15,464, 26,002 and 29,162 bytes. Both builds agreed on every counter and retained no live bytes at exit.

```js
let k={toString(){return 'x'}},a=[[k,42]];for(let i=0;i<10000;i++){if(Object.fromEntries(a).x!==42)throw 0}42
let f=(x,i)=>i%2,a=[40,0,2];for(let i=0;i<10000;i++){let b=Object.groupBy(a,f);if(b[0][0]+b[0][1]!==42)throw 0}42
let n=0,z={[Symbol.iterator](){return this},next(){return {value:1}},return(){n++;throw 0}};for(let i=0;i<10000;i++){try{Object.groupBy(z,()=>{throw 42})}catch(e){if(e!==42)throw 0}}n===10000?42:0
let n=0,z={[Symbol.iterator](){return this},next(){return {value:1}},return(){n++;Object.fromEntries([1])}};for(let i=0;i<10000;i++){try{Object.fromEntries(z)}catch{}}n===10000?42:0
```

To check growth with many items, use `let o=Object.groupBy(Array(1000),(v,i)=>0);o[0].length` at the default limits. Work rose from 50,712 to 507,074 when the input grew to 10,000. With `i%8` as the key it rose from 56,379 to 562,241. This exercises repeated appends to both the most recent group and earlier groups.

In a disposable copy of [the consumer](../src/vm/object_iterables.npk) make `needs_close` return false. Give the groups object `Object.prototype` as its prototype. With forced collection, handoff lines 10 and 26 changed from `42` to `40` and line 22 changed from `42` to `0` at both optimization levels.

The [effect comparison](../tests/cli/differential.py) adds 512 entry, 2,048 grouping and 1,152 cleanup programs. These combine six causes of abrupt completion, eight cleanup behaviors, six failure sites and four enclosing expressions. The [session comparison](../tests/cli/session_matrix.py) adds 512 sequences per method, covering saved references, ordered output, cleanup effects and a second call after collection or failure.

Compare [unscored observations](../tests/test262/README.md#optional-object-and-function-probe) by path and variant with [#119](https://github.com/shaglama/npkjs/pull/119). All 8,125 earlier result, phase and error class combinations were unchanged. Running the two added directories with the earlier binaries gave no passes. Both current builds pass 53 of their 85 variants.

| Selection | Variants | Pass | Runtime mismatch | Unsupported in test | Unsupported in helper | Helper threw | Async skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Object.fromEntries` | 50 | 26 | 16 | 2 | 6 | 0 | 0 |
| `Object.groupBy` | 35 | 27 | 4 | 0 | 4 | 0 | 0 |
| Full object probe | 8,210 | 3,004 | 2,307 | 844 | 1,931 | 2 | 122 |

All 20 runtime mismatches in the added directories throw `ReferenceError`. For diagnosis only, concatenate the listed helpers and each test and run with `--gc-stress --diagnostic-json`. Nine files stop at the `TypeError` argument to `assert.throws`. The remaining file, `string-entry-string-object-succeeds.js`, stops at `new String('ab')`. Repeat after adding those globals. Keep the original probe and scored baselines intact.

### Script declarations on the global object

Run `scripts/test.sh`. The [CLI checks](../tests/cli/script_properties.py) add 98 successful invocations and four diagnostics. Use the [handoff at #120](https://github.com/shaglama/npkjs/blob/29bb8e5b883fde20651722dfc81568c964f05f5f/roadmap/STATUS.md#next-for-0506) to verify the scope of this change. Each of lines 1–9, 15 and 18 returns `42` with ordinary and forced collection in both builds. The other 13 lines remain open. All nine end-of-step controls still return `42`. Keep the `Reflect.set` fault for the end of 05.06.

The [differential suite](../tests/cli/differential.py) runs 2,048 combinations of declaration, strictness, mutation, follow-up write and read, plus 768 cases for direct, indirect, nested and function-local eval. Use a fresh `vm.createContext(vm.constants.DONT_CONTEXTIFY)` per Script. The default Node sandbox intercepts property operations on the global object. Check declaration order independently against [GlobalDeclarationInstantiation](https://262.ecma-international.org/17.0/#sec-globaldeclarationinstantiation). For `var a;function z(){}var b;function m(){}function z(){}`, the last `z` wins after `m` and both functions precede the variables. The engine reports `mzab`. Node.js v22.22.1 reports `azbm`.

The [receiver tests](../tests/unit/receivers.npk) execute a chunk with an escaped variable name and a pending write without access to source, reject missing or invalid name indices and check duplicate spellings before publication. The [eval sweeps](../tests/unit/eval_source.npk) exercise publication inside generated code, captured values, assignment across publication and replacement of a published function. Check both allocation modes and retry after each refusal.

The [shard audit](#reflect-calls-and-construction) on the 91 source programs found 145,369 distinct cutoffs in both builds. The complete inventory matched the combined output of all 2,048 shards. Each collection mode covered 63,856 work limits and 273 code limits. The ordinary run included 8,544 allocation indices and the forced run included 8,567.

With `--gc-stress --stats -p` each program below returned `42` at the exact work and byte bounds and again with both increased by one. Both builds agreed on the counters and collected on every request. Try every smaller work limit with the peak held fixed. At the exact work bound try every smaller multiple of 17 bytes and one byte below peak. Both builds rejected 4,687 work limits and 5,769 heap limits with exit 6, `LimitError`, empty stdout and no live cells.

| Handoff line | Work | Peak bytes | Requests |
| ---: | ---: | ---: | ---: |
| 1 | 520 | 8,208 | 65 |
| 2 | 489 | 12,466 | 63 |
| 3 | 498 | 8,242 | 64 |
| 4 | 434 | 8,112 | 65 |
| 5 | 471 | 7,634 | 61 |
| 6 | 470 | 12,242 | 72 |
| 7 | 584 | 12,212 | 72 |
| 8 | 260 | 6,764 | 43 |
| 9 | 364 | 7,530 | 52 |
| 15 | 277 | 7,156 | 53 |
| 18 | 320 | 7,256 | 54 |

Generate `var a0,a1,…,a3999;this.a0=42;a0` with all names spelled out. Successive definitions initially used 40,153,943 work units. One table reservation reduced the total to 31,138 units with 4,052 requests. Adding `Reflect;` before the assignment uses 31,234 units with 4,063 requests and preserves the initial namespace property. Keep both bounded cases in the CLI suite. The two [trace checks](../tests/cli/tracing.py) still execute 30 and 27 instructions with new work totals of 318 and 364. [Circle](../examples/circle.js) peaks at 12,170 bytes under its existing 12,288-byte cap.

Run the following loops with `--heap-bytes 32768 --stats -p` in both builds, then repeat with `--gc-stress`. Replace every occurrence of `10000` with `100` and compare peaks. Both lengths returned `42` with identical peaks in a given mode. Ordinary peaks were 6,892, 7,604, 20,492 and 8,118 bytes. Forced collection reduced the third peak to 6,956 bytes and left the other three unchanged. Final collection left no live cells.

```js
var x=0;this.x;for(let i=0;i<10000;i++){x++;if(this.x!==i+1)throw 0}x===10000?42:0
var x=0;function step(){++x}for(let i=0;i<10000;i++){this.step();if(this.x!==i+1)throw 0}x===10000?42:0
var x=0n;this.x;for(let i=0;i<10000;i++){x++;this.x--}x===0n?42:0
var x=42;Object.freeze(this);for(let i=0;i<10000;i++){x=0;if(this.x!==42)throw 0}x
```

In a disposable copy under `build/`, mark the new [script properties](../src/vm/script_properties.npk) configurable and skip the [function replacement](../src/vm/eval_vars.npk) for an already published script binding. The first fault changed handoff lines 1 and 2 from `42` to `0` and the second changed `var x=0;this.x;eval('function x(){return 42}');typeof this.x==='function'?x():0` from `42` to `0`. Both builds caught the faults with ordinary and forced collection.

The [optional object probe](../tests/test262/object_probe.py) runs persistent scripts. Compare the sorted path and variant records with those from [#120](https://github.com/shaglama/npkjs/pull/120). Both builds produced byte-identical output on all 8,210 unscored variants, including the same 3,004 passes. Recheck these observations when session declarations start using the receiver.

### Persistent global properties

Build [sessionprobe](../tests/unit/sessionprobe.npk) at `-O0` and `-O2`. Pass the three scripts of each row as separate arguments to a fresh process. Each first script returns `0` and each last script returns `42`. The probe collects between scripts and before guest reservations. The [native session tests](../tests/unit/sessions.npk) also exercise ordinary collection, duplicate functions with a pre-existing Symbol key, inherited setters, a getter deleted during a compound assignment, frozen globals, `Reflect` redeclarations and deletion, and late conflicts in both Script and eval.

| First script | Second script | Second result | Last script |
| --- | --- | --- | --- |
| `var x=40;0` | `this.x+=2;0` | `0` | `x===this.x?x:0` |
| `let get=()=>x;0` | `var x=40;0` | `0` | `this.x=42;get()` |
| `function f(){return 0}let saved=f;0` | `function f(){return 42}0` | `0` | `f===this.f?this.f()+saved():0` |
| `this.x=40;0` | `var x;0` | `0` | `x===40&&delete this.x&&typeof x==='undefined'?42:0` |
| `Object.defineProperty(this,'x',{value:42});0` | `var x;0` | `0` | `x` |
| `Object.defineProperty(this,'x',{value:42});0` | `let x=0;0` | `SyntaxError` | `this.x` |
| `Object.preventExtensions(this);0` | `function x(){}0` | `TypeError` | `typeof x==='undefined'?42:0` |
| `var x=42;Object.freeze(this);0` | `'use strict';x=0;0` | `TypeError` | `x` |
| `var x=40;0` | `eval('function x(){return 42}');0` | `0` | `this.x===x?x():0` |
| `let n=0;0` | `var x,y;function n(){}0` | `SyntaxError` | `typeof x==='undefined'&&!Object.hasOwn(this,'y')?42:0` |

Use one `vm.createContext(vm.constants.DONT_CONTEXTIFY)` per row for comparison. Node.js v22.22.1 exposes `y` in the last row after the declaration fails. Also try `function y(){}function x(){}0` in row five and finish with `typeof y==='undefined'?this.x:0`. Node reports `SyntaxError` and leaves `y` visible. Both npkjs builds report `TypeError` and leave `y` absent. [GlobalDeclarationInstantiation](https://262.ecma-international.org/17.0/#sec-globaldeclarationinstantiation) checks lexical conflicts and permission to declare functions before installing any declarations.

Run `python3 -B tests/cli/session_matrix.py`. Of the 38,188 seven-script sessions, 2,048 vary the starting property, change, read and final write. A further 1,024 vary the starting property, eval body, call site and later declaration or mutation. Each starts with a reader compiled before `x` exists. In 32 sequences a function cannot replace the own property created by `Object.defineProperty(this,'x',{value:40})`. Node.js v22.22.1 reports `SyntaxError`. Require `TypeError` independently and compare every later observation, including the final setter count and property presence. Together with the earlier independent checks, that leaves 267,208 of 267,316 observations per build compared directly.

The [retry sweep](../tests/unit/sessions.npk) replaces `f`, adds eight variables and calls an older reader. Measure the second script alone, then refuse each work allowance below the measured cost and each reservation in turn. Both builds and both collection modes used these totals.

| Second entry | Work units | Reservations |
| --- | ---: | ---: |
| Script with a lexical declaration | 143 | 32 |
| Indirect eval | 252 | 33 |

After each refusal, clear the limit, collect and compare `this.f` with `f` and the presence of the first and last new properties. Before publication the old reader must still return `1` and a retry in the same session must return `42`. After publication the reader must already return `42`. A later lexical can shadow the eval variable. It must conflict with the permanent Script variable.

In a disposable copy under `build/`, change the [declaration planner](../src/vm/session_properties.npk) to initialize `configurable` to `true` and bypass the `!prior.configurable` guard. The following two invocations normally end in `42`. Both faulty builds ended in `0`.

```sh
build/O2/sessionprobe 'var x=42;0' '!delete this.x?x:0'
build/O2/sessionprobe "Object.defineProperty(this,'x',{value:42});0" 'var leak;function x(){}0' "!Object.hasOwn(this,'leak')?this.x:0"
```

Compare [unscored object probe](../tests/test262/README.md#optional-object-and-function-probe) records by path and variant against [#121](https://github.com/shaglama/npkjs/pull/121). Both builds agreed on all 8,210 variants with 3,004 passes. Exactly four records changed. Both variants of `Object/defineProperty/15.2.3.6-4-625gs.js` advanced from `Uncaught` to pass because top-level `var` now creates an own property on the global object. Both variants of `Object/defineProperties/15.2.3.7-2-18.js` moved from pass to `ReferenceError`: `var result=false` is now an own enumerable property on `this`, so `Object.defineProperties(obj, this)` throws `TypeError` as in Node.js v22.22.1 and enters the `catch` block, where `e instanceof TypeError` reaches the missing `TypeError` global. Recheck `15.2.3.7-2-18.js` in [05.12](steps/05-objects.md). Keep the scored baselines unchanged.

### Shell implicit globals and eval declarations

Run `scripts/test.sh`. The [CLI suite](../tests/cli/script_properties.py) adds 72 successful invocations and 10 diagnostics, bringing the gate to 8,888 CLI cases per build. Handoff lines 1–21 and 24 now return `42` with `-p` and `--gc-stress -p` in both builds; lines 22 and 23 remain open for built-in realm bindings. The [receiver tests](../tests/unit/receivers.npk) check verifier rejection of invalid `Implicit` `property_id` metadata, source-free execution of an escaped implicit global with closure promotion and deletion, and rejection of duplicate spellings across `var` and `Implicit` bindings. The [eval sweeps](../tests/unit/eval_source.npk) add four sources covering dormant implicit promotion into an eval-defined setter, dormant eval declarations followed by property mutation and closure reads, rollback of a blocked eval function, and deletion of a global accessor during a compound assignment.

With `--gc-stress --stats -p` each newly passing handoff line below returned `42` at the exact work and byte bounds and again with both increased by one. Both builds agreed on every counter and collected on every request. Holding the peak fixed, try every smaller work limit; holding the work limit fixed, try every smaller multiple of 17 bytes and one byte below peak. Both builds cleanly rejected 5,206 work limits and 6,357 heap limits (`11,563` per build) with exit 6, `LimitError`, empty stdout and zero live cells.

| Handoff line | Work | Peak bytes | Requests |
| ---: | ---: | ---: | ---: |
| 10 | 310 | 6,814 | 45 |
| 11 | 527 | 8,324 | 62 |
| 12 | 482 | 11,764 | 69 |
| 13 | 584 | 12,710 | 74 |
| 14 | 442 | 8,180 | 57 |
| 16 | 336 | 7,182 | 54 |
| 17 | 543 | 12,532 | 71 |
| 19 | 549 | 12,870 | 71 |
| 20 | 481 | 7,934 | 64 |
| 21 | 486 | 7,534 | 62 |
| 24 | 466 | 11,968 | 70 |

Writing 4,000 dormant implicit globals (`a0=0;…;a3999=3999;this.a0=42;a0`) uses 62,028 work units and 4,052 requests in one table reservation. Run the four loops below with `--heap-bytes 32768 --stats -p` in both builds and both collection modes, repeating with `100` in place of `10000`. All four returned `42` with identical peaks across lengths and zero live cells. Ordinary peaks were 6,910, 12,218, 7,544 and 7,960 bytes; forced collection reduced the second peak to 7,764 bytes and left the others unchanged.

```js
for(let i=0;i<10000;i++){x=i;if(this.x!==i||!delete x)throw 0}typeof x==='undefined'?42:0
let n=0;Object.defineProperty(this,'x',{get(){return 40},set(v){n=v}});for(let i=0;i<10000;i++){x=i+2}n===10001?42:0
Object.setPrototypeOf(this,{x:40});for(let i=0;i<10000;i++){x+=2;if(!delete this.x)throw 0}x+2
Object.freeze(this);for(let i=0;i<10000;i++){x=i;if(typeof x!=='undefined')throw 0}42
```

The [differential suite](../tests/cli/differential.py) adds 1,488 `Implicit globals` cases and 2,042 `Eval global declarations` cases using fresh `vm.createContext(vm.constants.DONT_CONTEXTIFY)` realms, matching all 112,773 programs across 97 groups under forced GC at `-O0` and `-O2`. Two additional independent ECMA-262 checks (`23` total) cover cases where Node.js v22.22.1 differs: strict assignment to an inherited global data property (`'use strict';Object.setPrototypeOf(globalThis,{x:40});x=42` creates own `globalThis.x` per [ObjectEnvironmentRecord.HasBinding](https://262.ecma-international.org/17.0/#sec-object-environment-records-hasbinding-n), whereas Node throws `ReferenceError`), and global `eval` replacing a configurable global accessor with a function on a non-extensible global object (ECMA-262 updates the existing configurable descriptor in place, whereas Node deletes it and throws `TypeError`).

In a disposable copy under `build/`, publish dormant created properties with `configurable: false` in [script properties](../src/vm/script_properties.npk), restrict `Op.DeleteName` in [dispatch](../src/vm/run.npk) to `ValueKind.String` / `reflect_name`, and restrict the strict unresolved check in [name_target](../src/vm/lookup.npk) to `ValueKind.String` / `reflect_name`. Under forced collection at `-O0` and `-O2`, `x=40;this.x===40&&delete this.x&&typeof x==='undefined'?42:0`, handoff line 13, and `'use strict';this.y=0;try{x=(this.x=42,0)}catch{this.x}` each changed from `42` to `0`.

`python3 -B tests/cli/session_matrix.py` matched all 38,188 sessions (267,316 observations per build), `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched all six observations per build. The [optional object probe](../tests/test262/object_probe.py) was byte-identical across `-O0`, `-O2` and [#122](https://github.com/shaglama/npkjs/pull/122) on all 8,210 variants (3,004 passes).

### Built-in realm global bindings

Run `scripts/test.sh`. The [built-in globals CLI suite](../tests/cli/global_builtins.py) adds 172 checks (bringing the gate to 9,062 CLI cases and 1,200 execution traces per build), starting with handoff lines 22 and 23 and all nine end-of-step 05.06 controls. All 24 global-binding handoff lines and all nine end-of-step controls now return `42` in both `-O0` and `-O2` (normal, `--gc-stress` and `sessionprobe`). The [realm tests](../tests/unit/realms.npk) check the initial 11-key order (`Object`, `Function`, `Array`, `Infinity`, `NaN`, `undefined`, `Symbol`, `globalThis`, `Reflect`, `eval`, `console`), descriptors, lazy deletion before first read and clean teardown. The [session tests](../tests/unit/sessions.npk) exercise all eleven built-ins across persistent scripts with garbage collection between entries, rollback on blocked `function` declarations (including `undefined`, `NaN`, `Infinity` and locked built-ins), direct `eval` identity restoration and custom `console.log`. The [receiver tests](../tests/unit/receivers.npk) check source-free execution of escaped built-in function declarations and verifier rejection of duplicate or colliding built-in global bindings. The [eval sweeps](../tests/unit/eval_source.npk) add four single-eval fixtures covering dormant `globalThis` replacement, dormant `globalThis` deletion and eval recreation, hoisted `function Array()` with eval `var`, and rollback of a blocked eval `function Symbol()`.

Backing `console` with a real own property on `globalThis` adds its interned string and property entry (`+126` peak bytes on [circle.js](../examples/circle.js), raising its peak from 12,170 to 12,296 bytes under an updated `--heap-bytes 16384` cap, and `+2` requests on demos that call `console.log`). Placing ready built-ins at the front of the single table reservation keeps `var v0,…,v3999;console;Array;Object;this.v0=42;v0` under 34,000 work units (`4000-vars-Reflect` uses 31,232 work units).

With `--gc-stress --stats -p`, each row below returned `42` at the exact work and heap bounds and again with both raised by one. Both builds agreed on every counter, collected on every request and left zero live cells. Holding peak bytes fixed, sweep every smaller work limit; holding work fixed, sweep every smaller multiple of 17 bytes and one byte below peak. Each build cleanly rejected 8,456 work limits and 7,570 heap limits (`16,026` per build) with exit 6, `LimitError`, empty stdout and zero live cells.

| Program | Work | Peak bytes | Requests |
| --- | ---: | ---: | ---: |
| Handoff line 22 (`var Object;…`) | 460 | 8,080 | 58 |
| Handoff line 23 (`let o=Object;delete this.Object;…`) | 371 | 7,524 | 54 |
| `Reflect.ownKeys(this)` 11-key order check | 2,240 | 31,350 | 226 |
| `Object.getOwnPropertyDescriptor(this,'undefined')` flags check | 516 | 8,370 | 62 |
| `delete globalThis;eval('var Object=1;var globalThis');…` | 780 | 13,720 | 85 |
| `delete this.Array&&typeof Array==='undefined'&&!Object.hasOwn(this,'Array')?42:0` | 715 | 14,882 | 101 |
| `let E=eval;Object.defineProperty(this,'eval',{get(){return E}});…` | 528 | 12,772 | 85 |
| `Object.freeze(this);Object.isFrozen(this)&&…` | 2,846 | 31,782 | 241 |

Run the four loops below at 100 and 10,000 iterations with `--heap-bytes 32768 --stats -p` in both builds and both collection modes. All four returned `42` with identical peaks across lengths and zero live cells after teardown. Ordinary peaks were 6,890, 13,956, 8,770 and 32,326 bytes; forced collection held the first three peaks identically and reduced the fourth to 31,414 bytes.

```js
for(let i=0;i<10000;i++){let o=Object;Object=i;if(this.Object!==i)throw 0;Object=o}42
for(let i=0;i<10000;i++){if(!delete Array)throw 0;Array=i;if(this.Array!==i)throw 0}42
for(let i=0;i<10000;i++){if(Reflect.set(this,'undefined',i)||Reflect.deleteProperty(this,'NaN'))throw 0}42
for(let i=0;i<10000;i++){if(Reflect.ownKeys(this).length!==11)throw 0}42
```

The [session matrix](../tests/cli/session_matrix.py) adds 864 seven-script sequences across all eleven built-in globals (39,052 sessions and 273,364 observations per build), including 28 additional blocked global function checks where ECMA-262 requires `TypeError` and Node.js v22.22.1 reports `SyntaxError` (`60` total blocked checks alongside `32` strict tag receivers and `44` hidden arguments observations). The [differential suite](../tests/cli/differential.py) adds 1,208 `Built-in global properties` cases using fresh `vm.createContext(vm.constants.DONT_CONTEXTIFY)` realms (98 groups, 113,981 programs under forced collection, batched in groups of 48 under local CPU load without changing any timeouts). `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched all six observations per build.

In disposable copies under `build/`, run two independent fault checks at both `-O0` and `-O2` under `--gc-stress`:

1. Required 05.06 end-of-step fault: in [advance_set](../src/vm/reflect_access.npk), force a successful `WriteStep.Done` result to `boolean_value(true)`. End-of-step control 3 (`let a=Object.freeze({x:42});!Reflect.set(a,'x',42)&&!Reflect.defineProperty(a,'x',{value:0})&&!Reflect.deleteProperty(a,'x')?a.x:0`) dropped from `42` to `0` at both `-O0` and `-O2`.
2. Built-in global faults: in [realm.npk](../src/vm/realm.npk), reset `b.object_methods` on deletion in `delete_realm_property` and make `GLOBAL_UNDEFINED` writable in `materialize_global`. Both `delete this.Symbol&&typeof this.Symbol==='undefined'&&!Object.hasOwn(this,'Symbol')?42:0` and `this.undefined=1;this.undefined===undefined&&!Object.getOwnPropertyDescriptor(this,'undefined').writable?42:0` dropped from `42` to `0` at both `-O0` and `-O2`.

Compare the [optional object probe](../tests/test262/object_probe.py) by path and variant against [#123](https://github.com/shaglama/npkjs/pull/123). Both builds produced byte-identical output on all 8,210 variants with zero regressions and 14 new passes (`3,004 → 3,018` passes, `2,299` runtime mismatches, `2,891` unsupported, `2` infrastructure): both sloppy and strict variants of `Object/entries/tamper-with-global-object.js`, `Object/getOwnPropertyDescriptors/tamper-with-global-object.js`, and `Object/values/tamper-with-global-object.js` moved from `unsupported` to `pass`, and both variants of `Object/getOwnPropertyDescriptor/15.2.3.3-4-{4,178,179,180}.js` moved from `TypeError` to `pass`. The scored Test262 baselines stay unchanged.

### Spread arguments

Run `scripts/test.sh`. The [call spread CLI suite](../tests/cli/call_spread.py) adds 211 CLI checks (bringing the gate to 9,273 CLI cases and 1,200 execution traces per build), covering the first ten [05.07 handoff probes](STATUS.md#next-for-0507), direct and indirect `eval(...args)`, wrapper conversion resumption across `CallSpread`, `CallMethodSpread` and `ConstructSpread`, optional chains, `Function`, `Array`, `Object`, `Symbol`, `Reflect`, bound targets, strict tail calls under `--heap-bytes 32768`, sparse arrays, surrogates, `arguments`, `with`, structured iterator stack traces, and work, heap and stack-slot limit refusals. The [trace suite](../tests/cli/tracing.py) verifies single-step tracing and strict tail-call annotations on `CallSpread`, `CallMethodSpread` and `ConstructSpread`.

The [literal unit tests](../tests/unit/literals.npk) verify bytecode layouts, stack maps, tail-call marking (including non-tail `ConstructSpread`), `needs_compiler` and rejection of malformed spread-call sequences (nonzero operands, nonzero gaps on `AppendArray`/`SpreadArray`, missing spreads, count mismatches, missing method targets and `CallSpread`/`ConstructSpread` consuming a protected `GetMethod` pair), plus direct `take_arguments` checks for unpacking, stack/work limits, gap rejection and clean teardown. The [eval sweeps](../tests/unit/eval_source.npk) add four fixtures covering compilation inside iterator getters during spread call and construction, direct `eval(...['x'])` and wrapper conversion resumption (`sweep_requests(..., 2i64)` where stress GC reclaims weak iterator keys between array steps).

Budget refusal sweeps across six representative spread programs (normal and `--gc-stress`) rejected 10,652 work limits and 1,192 heap limits (`11,844` clean refusals per build, identical across `-O0` and `-O2`, all with `liveAfterGC == 0`). Four 100-vs-10,000 iteration loops (`call`, `method`, `construct` and strict tail-call spread under `--heap-bytes 65536`) returned `42` with identical peak bytes across both lengths and both builds (`52,376`, `52,874`, `52,602` and `52,460` bytes) and zero live cells.

The [session matrix](../tests/cli/session_matrix.py) adds 256 seven-script spread sequences (`39,308` sessions and `275,156` observations per build). The [differential suite](../tests/cli/differential.py) adds 593 `call and construct spread` comparisons against Node.js v22.22.1 (`99` effect groups, `114,574` programs under `--gc-stress`) plus four independent [ECMA-262 13.3.6.1](https://262.ecma-international.org/17.0/#sec-function-calls-runtime-semantics-evaluation) checks for direct `eval(...['x'])`, where Node.js v22.22.1 treats spread `eval` calls as indirect (`27` independent checks total). `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched six observations per build.

The README cart example printed `42` in Node.js v22.22.1 and in both `-O0` and `-O2` builds with and without `--gc-stress`.

In disposable copies under `build/`, three faults were caught at both `-O0` and `-O2`:
1. Overwriting the receiver slot before `CallMethodSpread` changed `o.add(...[18, 22])` from `42` to `NaN`.
2. Disabling the `ArrayBuilder` walk in `Builtin.Eval` changed `let x=1;function f(){let x=42;return eval(...['x'])}f()` from `42` to `1`.
3. Omitting `Op.CallSpread` from `mark_tail_calls` in [chunk.npk](../src/code/chunk.npk) changed `'use strict';function f(n,a){return n?f(...[n-1,a+1]):a}f(500,0)-458` from `42` to exit 6 (`LimitError: call depth limit exceeded`).

The [optional object probe](../tests/test262/object_probe.py) now includes `language/expressions/call/spread-*.js` (41 files) and `language/expressions/new/spread-*.js` (41 files), bringing the total to `8,374` variants per build. Both builds produced byte-identical output with **3,136 passes**: zero regressions and **+6** new passes on the earlier `8,210` variants (`3,018 → 3,024`), plus **112/164** passes on the new spread call and `new` variants (the remaining 24 runtime mismatches reference missing global `TypeError`/`ReferenceError` constructors). The scored Test262 baselines stay unchanged.

### For-of loops and IteratorClose

Run `scripts/test.sh`. The [`for…of` CLI suite](../tests/cli/for_of.py) adds 165 CLI checks (bringing the gate to 9,437 CLI cases and 1,200 execution traces per build after removing the legacy unsupported `for (x of y);` check in [check.py](../tests/cli/check.py)), covering all ten `for…of` handoff probes, RHS lexical TDZ, per-iteration `let`/`const` bindings, `var`/identifier/member LHS order, built-in iterables (arrays, sparse arrays, strings with surrogate pairs, mapped/unmapped `arguments`, borrowed iterators), custom iterators, all completion kinds (`break`, `continue`, labelled `break`/`continue`, `return`, `throw`, failed LHS writes), `IteratorClose` precedence rules, `try`/`catch`/`finally` nesting, `eval`/`Function`/`with`, structured JSON stack traces, and work/heap/depth refusals. The [trace suite](../tests/cli/tracing.py) verifies `IterClose` handler counts, `flow`/`originSource`/`originPc` records, and full truncation invariance (`0..steps+2`).

The [flow unit tests](../tests/unit/flow.npk) verify bytecode/handler layouts, `BindingKind.Tdz`, stack maps, tail-call suppression inside `IterBody`, `needs_compiler` on `IterOpen`, and rejection of malformed `IterOpen`/`IterNext`/`IterBody`/`IterValue`/`IterEnd`/`IterClose` sequences. The [eval sweeps](../tests/unit/eval_source.npk) add four single-eval refusal fixtures covering `return()` on `break`, `return()` throwing during an incoming `throw`, a throwing LHS setter closing the iterator, and TDZ plus per-iteration closure capture (`sweep_requests(..., 4i64)` where `--gc-stress` reclaims weak `"done"`/`"value"` keys between built-in iterator steps).

Budget refusal sweeps across four representative `for…of` programs under `--gc-stress` rejected `6,043` work limits and `1,550` heap limits (64-byte steps plus peak-minus-one; `7,593` clean refusals per build, identical across `-O0` and `-O2`, all exit 6 with empty stdout and `liveAfterGC == 0`). Four 100-vs-10,000 iteration loops (`array-for-of`, `custom-break-return`, `custom-throw-override`, `string-closure`) returned `42` with identical peak bytes across both lengths and both builds (`52,230`, `53,852`, `53,884`, `52,180` bytes ordinary; `14,446`, `25,708`, `25,740`, `13,932` bytes under `--gc-stress`) and zero live cells.

The [session matrix](../tests/cli/session_matrix.py) adds 256 seven-script `for…of` sequences (`39,564` sessions and `276,948` observations per build). The [differential suite](../tests/cli/differential.py) adds 443 `for-of` comparisons against Node.js v22.22.1 under `--gc-stress` (`100` effect groups, `115,017` programs + `27` independent ECMA-262 checks). `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched six observations per build.

The README `for…of` example printed `42 true` in Node.js v22.22.1 and in both `-O0` and `-O2` builds with and without `--gc-stress`.

In disposable copies under `build/`, three faults were caught at both `-O0` and `-O2`:
1. Required 05.07 fault: skipping `IteratorClose` on `CompletionKind.Transfer` in [completion.npk](../src/vm/completion.npk) changed `for…of` break probe 5 from `42` to `0`.
2. Disabling incoming-throw precedence in [loop_iter.npk](../src/vm/loop_iter.npk) changed `return()`-throws-on-`throw` probe 8 from `42` to `0`.
3. Disabling the non-object `return()` result check in [loop_iter.npk](../src/vm/loop_iter.npk) changed primitive-`return()` probe 9 from `42` to `undefined`.

The [optional object probe](../tests/test262/object_probe.py) now includes `language/statements/for-of/*.js` (183 files / 349 variants), bringing the total to `8,723` variants per build. Both builds produced byte-identical output with **3,273 passes**: zero regressions on all `8,374` earlier variants (`3,136` retained) plus **137/349** passes on `for-of` (`85` runtime + `52` parse; `74` runtime mismatches reference missing globals `TypedArray`/`Map`/`Set`/`Proxy`/`TypeError`/`ReferenceError`, `4` parse mismatches use `using` declarations, and `134` hit unsupported features/helpers). The scored Test262 baselines stay unchanged.

### For-in loops and EnumerateObjectProperties

Run `scripts/test.sh`. The [`for…in` CLI suite](../tests/cli/for_in.py) adds 153 CLI checks (bringing the gate to 9,589 CLI cases and 1,200 execution traces per build after removing the legacy unsupported `for (x in y);` check in [check.py](../tests/cli/check.py)), covering all four remaining `for…in` handoff probes, RHS lexical TDZ, per-iteration `let`/`const` bindings, `var`/identifier/member LHS order, zero-iteration skipping for `null`/`undefined`/empty objects, all five ECMA-262 `order-*` enumeration rules, mid-loop own and inherited deletions, enumerability flips, prototype replacement, primitives, UTF-16 Strings and wrappers, sparse arrays, mapped/unmapped `arguments`, functions, `globalThis`, abrupt exits (`break`, `continue`, labels, `return`, `throw`, `try`/`catch`/`finally`), absence of `IteratorClose` on `break`, strict tail calls at depth 500 (including inside `try`/`finally`), `KeySet` growth across 200 keys, 64-deep prototype chains, structured JSON stack traces, and work/heap/depth refusals. The [trace suite](../tests/cli/tracing.py) verifies `EnumOpen`/`EnumNext`/`IterValue`/`EnumEnd` stepping, strict tail-call marking inside `for…in`, and full truncation invariance (`0..steps+2`).

The [flow unit tests](../tests/unit/flow.npk) verify `for…in` bytecode/map layouts, `BindingKind.Tdz`, malformed `EnumOpen`/`EnumNext`/`EnumEnd`/`Leave` rejection, strict tail calls enabled inside `for…in` and suppressed under `try`/`finally`. The [eval sweeps](../tests/unit/eval_source.npk) guard `heap.key_sets.count == 0` on every retry and add four single-eval refusal fixtures (inherited deletion, UTF-16 String surrogates, non-enumerable shadow with TDZ and closures, and a throwing LHS setter).

Budget refusal sweeps across four representative `for…in` programs under `--gc-stress` (`proto-delete` at 497 work / 8,234 bytes / 65 requests, `nonenum-shadow` at 696 / 12,756 / 79, `string-surrogate` at 807 / 14,304 / 100, and `keyset-growth` at 3,670 / 17,552 / 193) rejected `5,670` work limits and `832` heap limits (64-byte steps plus peak-minus-one; `6,502` clean refusals per build, identical across `-O0` and `-O2`, all exit 6 with empty stdout and `liveAfterGC == 0`). Four constant-peak loops tested at `100`, `1,000` and `10,000` iterations under `--heap-bytes 32768` (`obj-for-in`, `proto-shadow`, `string-for-in`, `tail-call-for-in`) returned `42` with identical peak bytes across all three lengths and both builds (`26,334`, `26,936`, `27,824`, `24,594` bytes ordinary; `7,374`, `12,948`, `14,480`, `7,554` bytes under `--gc-stress`) and zero live cells.

The [session matrix](../tests/cli/session_matrix.py) adds 256 seven-script `for…in` sequences (`39,820` sessions and `278,740` observations per build). The [differential suite](../tests/cli/differential.py) adds 511 `for-in` comparisons against Node.js v22.22.1 under `--gc-stress` (`101` effect groups, `115,528` programs + `27` independent ECMA-262 checks); the two normative [ECMA-262 14.7.5.9.1](https://262.ecma-international.org/17.0/#sec-enumerate-object-properties) behaviors where V8's eager prototype-chain snapshot differs (deleting a non-enumerable own shadow mid-loop and calling `Object.setPrototypeOf` mid-loop) are verified directly in [for_in.py](../tests/cli/for_in.py). `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched six observations per build.

The README `for…in` example printed `42` in Node.js v22.22.1 and in both `-O0` and `-O2` builds with and without `--gc-stress`.

In disposable copies under `build/`, three faults were caught at both `-O0` and `-O2` under `--gc-stress`:
1. Required 05.07 fault reconfirmed: skipping `IteratorClose` on `CompletionKind.Transfer` in [completion.npk](../src/vm/completion.npk) changed `for…of` break probe 5 from `42` to `0`.
2. Disabling the `OwnPropertyState.Absent` check in [loop_enum.npk](../src/vm/loop_enum.npk) changed the mid-loop inherited deletion probe from `42` to `NaN`.
3. Disabling visited-set recording on `OwnPropertyState.Hidden` in [loop_enum.npk](../src/vm/loop_enum.npk) changed the non-enumerable shadow probe from `42` to `141`.

The [optional object probe](../tests/test262/object_probe.py) now includes `language/statements/for-in/*.js` (86 files / 157 variants), bringing the total to `8,880` variants per build. Both builds produced byte-identical output with **3,735 passes** (**+462** total): **+370** new passes on the earlier `8,723` variants (`3,273 → 3,643`, zero regressions) as `for…in` unblocked `propertyHelper.js` (dropping unsupported from `3,047` to `637`), plus **92/157** passes on `for-in` (`57` runtime + `35` parse; `20` `TypeError` mismatches call missing `String.prototype.indexOf`, `6` `ReferenceError` mismatches reference missing global `ReferenceError`, and `39` hit unsupported features/helpers including 10 `order-*` files calling `Array.prototype.push` whose semantics are covered in [for_in.py](../tests/cli/for_in.py)). The scored Test262 baselines stay unchanged.

### Destructuring patterns (Slice 1)

Run `scripts/test.sh`. The [destructuring CLI suite](../tests/cli/destructuring.py) adds 218 CLI cases (bringing the gate to 9,807 CLI cases and 1,200 execution traces per build alongside updated expectations in [arrays.py](../tests/cli/arrays.py), [arrows.py](../tests/cli/arrows.py), [check.py](../tests/cli/check.py), [exceptions.py](../tests/cli/exceptions.py) and [functions.py](../tests/cli/functions.py)), covering the first 12 `05.08` handoff probes (declarations and assignment expressions), nested defaults (`undefined` vs `null`), elisions skipping `.value`, trailing comma step counts, ECMA-262 evaluation order for computed keys, assignment targets, getters, defaults and setters, Symbol and String object rest exclusions on objects, arrays, strings and `arguments`, unboxed strict primitive getter receivers, nested `IteratorClose` ordering, `return()` error suppression vs normal `return()` `TypeError`, non-closing on `next()`/`done`/`value` throws, function name inference on defaults, `var` hoisting and `globalThis` publication, `let`/`const` TDZ, `for (let [a, b] = ...)` closures, direct `eval` and dynamic `Function` via destructuring, cover-grammar acceptance and rejection, nesting depth 128/129, structured JSON stack traces across throwing `return()`, and work limits on endless iterators. The [trace suite](../tests/cli/tracing.py) verifies single-visit opcode tracing for `Dup`, `ObjOpen`..`ObjClose` and `ArrOpen`..`ArrClose` with full truncation invariance (`0..steps+2`).

The [literal unit tests](../tests/unit/literals.npk) add `destructuring_maps()` verifying bytecode structure, stack maps, `needs_compiler` (static `{a}` false vs computed keys or calls true), and malformed rejection for all 12 destructuring opcodes and `IfDefined`. The [eval sweeps](../tests/unit/eval_source.npk) add four single-eval refusal fixtures (object rest exclusions with Symbol and computed keys, array elision/default/rest with six weak iterator-key allocations under stress, throw-initiated `IteratorClose` compiling inside `return()`, and member-setter assignment patterns). `Layout` keeps its exact byte size (`ENTRY_BYTES = 6,079`, `PAIR_BYTES = 10,170`).

Budget refusal sweeps across four representative destructuring programs under `--gc-stress` (`obj-rest` at 1,530 work / 26,174 bytes / 158 requests, `arr-iter` at 767 / 14,334 / 119, `assign-order` at 335 / 7,232 / 57, and `throw-close` at 1,557 / 25,808 / 167) rejected `4,189` work limits and `1,154` heap limits (64-byte steps plus peak-minus-one; `5,343` clean refusals per build, identical across `-O0` and `-O2`, all exit 6 with empty stdout and `liveAfterGC == 0`). Four constant-peak loops tested at `100`, `1,000` and `10,000` iterations under `--heap-bytes 32768` (`obj-rest`, `arr-iter`, `assign-close`, `throw-close`) held constant peaks across all three lengths and both builds (`29,790`, `28,982`, `28,814` and `28,844` bytes) with zero live cells.

The [session matrix](../tests/cli/session_matrix.py) adds 256 seven-script destructuring sequences (`40,076` sessions and `280,532` observations per build). The [differential suite](../tests/cli/differential.py) adds 111 destructuring syntax classifications and 176 destructuring runtime effect comparisons against Node.js v22.22.1 under `--gc-stress` (`102` effect groups, `115,704` programs + `27` independent ECMA-262 checks). `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched six observations per build.

The README destructuring example printed `Pier express 42 false` in Node.js v22.22.1 and in both `-O0` and `-O2` builds with and without `--gc-stress`.

In disposable copies under `build/`, three faults were caught at both `-O0` and `-O2`:
1. Required 05.08 fault: treating `null` as undefined in `Op.IfDefined` ([run.npk](../src/vm/run.npk)) dropped probe 2 from `42` to `0`.
2. Skipping `add_excluded_key` in `Op.ObjKey` ([run.npk](../src/vm/run.npk)) dropped rest-exclusion probes 7 and 8 from `42` to `0`.
3. Skipping `interrupt_destr` in `route_abrupt` ([run.npk](../src/vm/run.npk)) dropped throw-`IteratorClose` probe 12 from `42` to `0`.

The [optional object probe](../tests/test262/object_probe.py) produced byte-identical output across both builds with **3,753/8,880 passes** (**+18** over `main`, zero regressions: `for-in` `92 → 100/157`, `for-of` `137 → 145/349`, +2 earlier passes from pattern syntax negatives). The scored Test262 baselines stay unchanged.

### Destructuring patterns (Slice 2 — closes 05.08)

Run `scripts/test.sh`. The [destructuring CLI suite](../tests/cli/destructuring.py) (alongside updated positive/negative checks in [arrays.py](../tests/cli/arrays.py), [arrows.py](../tests/cli/arrows.py), [check.py](../tests/cli/check.py) and [exceptions.py](../tests/cli/exceptions.py)) adds 144 CLI cases (bringing the gate to **9,951** CLI cases and **1,200** execution traces per build), completing all 14 `05.08` handoff probes and covering function, arrow, concise method, setter and `Function(...)` pattern parameters (including rest patterns, empty patterns, `ExpectedArgumentCount` `.length`, TDZ across parameters, separate `Variables` vs non-split body `function` hoisting over parameters, unmapped and shadowed `arguments`, `eval` in defaults vs body, `new.target`, `Reflect.apply`/`Reflect.construct`, strict tail calls, and parameter `IteratorClose`), `catch (BindingPattern)` (parameter/body scope separation, defaults, rest, `finally`, `eval` conflicts, `IteratorClose` and labelled `break`), `for…of`/`for…in` pattern heads (`let`/`const`/`var`/assignment targets, empty patterns, multi-binding TDZ, per-iteration closures, `with (array)`, and inside-out nested `IteratorClose`), and structured JSON stack traces on throwing parameter defaults. The [trace suite](../tests/cli/tracing.py) verifies `CatchPattern` handler flow, `ArgIndex`/`RestArg`/`StartBody` stepping, strict tail calls from pattern functions, and full truncation invariance (`0..steps+2`).

The [literal unit tests](../tests/unit/literals.npk) expand `destructuring_maps()` to verify `CatchPattern`, `ArgIndex`, `RestArg`, `StartBody`, empty-pattern loop TDZ leaves, and malformed chunk rejection across all new invariants. The [eval sweeps](../tests/unit/eval_source.npk) add four single-eval refusal fixtures (split pattern parameter with `eval` default and `RestArg`, non-split body `function` hoisting over a pattern parameter, `catch` pattern with `eval` default and `finally`, and `for…of` pattern nested `IteratorClose` compiling inside `return()`).

Budget refusal sweeps across four representative Slice-2 programs under `--gc-stress` (`param-rest` at 732 work / 14,554 bytes / 121 requests, `param-hoist` at 652 / 14,320 / 107, `catch-pattern` at 296 / 6,892 / 48, and `for-of-close` at 1,724 / 26,404 / 192) rejected `3,404` work limits and `977` heap limits (64-byte steps plus peak-minus-one; `4,381` clean refusals per build, identical across `-O0` and `-O2`, all exit 6 with empty stdout and `liveAfterGC == 0`). Four constant-peak loops tested at `100`, `1,000` and `10,000` iterations under `--gc-stress --heap-bytes 32768` (`param-call`, `catch-pat`, `for-of-pat`, `for-in-pat`) returned `42` with exact identical peaks across all three lengths and both builds (`14,802`, `7,166`, `14,470` and `14,382` bytes) and zero live cells.

The [session matrix](../tests/cli/session_matrix.py) adds 256 seven-script Slice-2 destructuring sequences (`40,332` sessions and `282,324` observations per build). The [differential suite](../tests/cli/differential.py) adds 134 Slice-2 destructuring runtime effect comparisons against Node.js v22.22.1 under `--gc-stress` (`310` destructuring effects cases, `102` effect groups, `115,838` programs + `111` destructuring syntax classifications + `27` independent ECMA-262 checks). `python3 -B tests/cli/trace_matrix.py` matched 2,940 stack traces and `python3 -B tests/limits/replay.py` matched six observations per build.

The updated README destructuring example printed `Pier express 42 false` in Node.js v22.22.1 and in both `-O0` and `-O2` builds with and without `--gc-stress`.

In disposable copies under `build/`, three faults were caught at both `-O0` and `-O2` under `--gc-stress`:
1. Required 05.08 fault reconfirmed: treating `null` as undefined in `Op.IfDefined` ([run.npk](../src/vm/run.npk)) dropped both probe 2 and the parameter `null`-default control from `42` to `0`.
2. Skipping `instantiate_functions` in `Op.StartBody` ([run.npk](../src/vm/run.npk)) broke body function hoisting over a pattern parameter (`42 → TypeError`).
3. Omitting `Op.CatchPattern` from handler unwinding in [completion.npk](../src/vm/completion.npk) skipped `finally` when a `catch` pattern threw (`42 → 2`).

The [optional object probe](../tests/test262/object_probe.py) now includes 13 Test262 destructuring directories (`language/destructuring/binding/` (19), `statements/{let,const,variable,try,for-in,for-of,for,function}/dstr/` (1,489) and `expressions/{function,arrow-function,assignment,object}/dstr/` (1,346) — 2,814 files / 5,463 variants), bringing the total to **14,343** variants per build. Both builds produced byte-identical output with **6,554/14,343 passes**: **+24** new passes on the earlier `8,880` variants with zero regressions (`3,753 → 3,777`: `for-in` `100 → 109`, `for-of` `145 → 158`, +2 in `arguments`/`objects`), plus **2,777/5,463** passes across the 13 destructuring directories (all remaining non-passing variants hit unimplemented syntax such as generators/`async`/`class`, missing error/built-in globals such as `TypeError`/`ReferenceError`/`Array.prototype.push`, or harness dependencies, with zero destructuring spec bugs). The scored Test262 baselines stay unchanged.

## Values and heap checkpoint

Run `python3 -B tests/limits/replay.py` immediately after `scripts/test.sh` to capture the [milestone 03 results](../research/values.md). The [CLI cases](../tests/cli/limits.py) enforce exact counters, positions, exit codes and output around both boundaries. The [Nitpick checks](../tests/limits/budgets.npk) exercise each intermediate work cutoff, verify constant and result types, force reclamation during evaluation and check that a final collection removes every cell. Refusing one charge must leave the accepted total unchanged. The [allocation checks](../tests/unit/allocation.npk) ensure that a retry never repeats a work charge.

## Heap teardown

The optional [drop probe](../tests/unit/dropprobe.npk) checks whether host storage is actually returned or reused. Each of 384 iterations creates a heap with a 1 MiB text buffer, a 1 MiB BigInt magnitude and two vectors of 32,768 values each for object fields and binding slots. A second heap in each iteration owns a context with 8,191 captured cells and a 256 KiB link vector. Rotate between leaving all owners live at scope exit, releasing them explicitly and sweeping the objects before popping the record. Limit the process address space separately from the guest budget. A trap, timeout or nonzero exit is a failure.

```sh
for mode in O0 O2; do
    scripts/build.sh "-$mode" tests/unit/dropprobe.npk || exit 1
    (ulimit -v 65536 && timeout 30s "build/$mode/dropprobe") || exit 1
done
```

## Tests as features land

* `tests/cli/` captures stdin bytes, argv, exit, stdout, stderr and a deadline. Run each case in a fresh temporary directory beneath `build/`. Include missing and empty inputs, pipes and file paths with spaces. Require a positive case for each refusal family so a program rejecting everything cannot pass.
* `tests/unit/` builds small Nitpick programs for token spans, ASTs, verifier state, conversions, collections and host adapters. Where useful, generate exhaustive bounded domains with a Python model. Record seeds and exact first differences. Check both expected answers and agreement between optimization levels.
* `tests/js/` runs scripts and modules in fresh realms. For differential tests, pin an independent external runtime, record its version and compare typed observations, including throws, traces, signed zero, NaN, holes, descriptors, side effects and UTF-16 units. No source rewriting that changes strictness, scope or goal. Verify reference behavior against the standard before accepting a discrepancy. Model nondeterministic APIs with injected inputs or allowed outcomes.
* `tests/limits/` sweeps below, at and above each resource budget. Record exit, elapsed time, peak memory and handles after teardown. Generate well-formed and mutated JS, bytecode and host event histories with fixed seeds. Minimize any failure in stages while retaining its classification. Keep a small deterministic corpus on PRs. Longer runs save a machine-readable summary and the minimal bad input.
* `tests/proofs/` checks selected finite invariants such as index ranges, stack transitions and time conversion. Try Nitpick obligations with pinned Z3 and selected functions under NIKOS. Record tool availability, proved statements, unknowns, timeouts and scope. Count no unavailable analyzer as a passing proof. Keep expensive analysis local or in an explicit release job.
* `tests/integration/` uses local pipes, isolated fixture trees and loopback endpoints. Force partial writes, EOF, cancellation, callback throws, delayed timers and shutdown. Check exact byte counts and ordering. Count descriptors before and after repeated runs. No outbound dependency during tests. Run the sibling-tool demonstration separately against recorded pins.

## Test262 runner contract

Follow [INTERPRETING.md at the pinned revision](https://github.com/tc39/test262/blob/3bdf15a6e251c469fea90cc613486b84272785a7/INTERPRETING.md). Start from the [census](../research/baseline.md). Preserve original filenames, line endings, fixtures and harness includes. Never treat a reduced selection as the complete denominator.

1. Parse YAML front matter with a pinned safe parser. Inventory every path, feature, flag, include and negative. Fail discovery on unknown metadata semantics until classified. Expand default scripts into ordinary and strict variants, honor `onlyStrict`, `noStrict`, `module` and `raw`, and implement the prescribed strict transformation. No transformation for raw input. Keep the host, harness and test as separate compilation units.
2. Create a fresh realm per variant. Install the test-only `print`, `$262` and other required host hooks. Load `assert.js` and `sta.js` unless raw, then async support and named includes in order. Keep harness errors distinct. Account for realm creation, buffer detachment, agents, collection and features that the shell lacks. Never expose test-only hooks to a normal application.
3. A positive requires normal completion. A negative requires its specified phase and constructor. Check parse errors before evaluation and module resolution errors during linking. Unsupported features, diagnostics from a harness include, a missing dependency, trap, signal or timeout cannot satisfy a negative. Async cases require the specified completion notification, exactly once, within budget. Check for errors through teardown.
4. Write one record per `revision/path/variant/mode` with features, expected outcome, phase, actual result, duration, byte counts, seed and artifact hashes. Classify passed, mismatched, unsupported, excluded, infrastructure error, crash or timeout. Publish counts separately for core, optional, proposal, Intl, harness and staging. Preserve the full denominator. Require a reason, step and reproducer for every exclusion or known failure. Unexpected passes force review of stale exceptions.
5. Select deterministic shards from sorted case IDs. PRs run permanent regressions and a bounded smoke set, growing with each feature. Full runs reconcile the manifest and both modes at milestones and release. Stop on vanished cases, duplicate IDs, new failures, unclassified features, crashes, missing shards or unrecognized skips. Track every normative clause separately, including ones without upstream tests.

### Script adapter checks

Run `scripts/test.sh`. In the [test host](../tests/test262/executeprobe.npk) each triple gives a role, the original label and the path containing that script's bytes. The roles `test` and `parse` each finish a group of zero or more `harness` inputs. Parse the test with the session declaration rules. Only a successful `test` parse proceeds to execution. Emit one tab-separated `npkjs-exec-v1` record per variant after successful teardown. Report the zero-based input index, phase, category and instruction count for that input. The [adapter](../tests/test262/execute_adapter.py) requires exit zero, empty stderr and exactly one valid record per group. Any process failure invalidates the entire batch.

In a disposable copy move session creation and initialization before the input loop in `main` and move close and verification after the loop. Run [check_execute.py](../tests/test262/check_execute.py) against the altered probe. In `test_isolation_in_one_process` the first variant throws after declaring a lexical and adding a global through eval. The next variant can see those names. The final two scripts both try to declare the old lexical. Both optimization levels reported four throws instead of one throw followed by three normal completions. Restore per-variant sessions and repeat the [execution check](../tests/test262/README.md#replaying-execution).

## Milestone and release evidence

At a checkpoint archive the revision and tool digests, corpus ID, per-mode counts, exclusions, limits, failures, last successful demo and the new stage's red proof. Keep a small checked-in summary with commands and paths. Large generated logs stay in ignored output or CI artifacts. An agent must be able to reproduce a failure without a previous chat.

A complete language claim requires every mandatory edition-17 clause accounted for and passing, including tests added for coverage gaps. Separate optional Annex B, ECMA-402, later proposals and host APIs. A release candidate must also pass the documented CLI and API examples, complete the integration ladder, run within declared resource budgets and reproduce the same binary on clean builds. Report limitations publicly. A reduced preview can ship earlier under an explicit preview label. Publishing artifacts or announcing a release is a separate decision.
