# Engine contracts

These are implementation decisions to test. Use [ECMA-262, edition 17](https://262.ecma-international.org/17.0/) for semantics. Preserve observable evaluation order even across allocation, conversion, accessor calls, suspension and exceptions. An implementation shortcut needs a test showing when it must bail out.

## From bytes to a program

`src/npkjs.npk` owns the process. `driver/` chooses input, goal and budgets. `source/` owns immutable bytes and line starts. `syntax/` scans on demand and builds an arena of nodes. `resolve/` performs early checks, builds scopes and plans bindings. `code/` emits and verifies immutable functions. `vm/` executes them. `heap/` and `value/` serve the VM, `builtins/` implement intrinsics, and `host/` implements effects. Lower layers cannot import the driver or reach a syscall through a guest value. Keep shared data definitions in `contracts/`. Use explicit dispatch by kind for mutually dependent operations if Nitpick's import graph requires it.

* One owned source per compilation. Store `SourceId` and half-open byte offsets in every span. Keep original bytes, including CRLF and a leading BOM. Reject invalid external UTF-8 with the byte position. Recognize LF, CR, CRLF, LS and PS. Human line and column start at 1, columns count UTF-16 code units, tabs count once. Distinguish display cells when drawing an underline. Preserve lone surrogate code units for internally generated source from `eval` or a Function constructor via a separate code-unit reader. Never replace a guest string merely to parse it.
* The scanner consumes a lexical goal from the parser. Cache by offset **and** goal. A token carries its kind, span, preceding line break and optional decoded value. Preserve raw spelling for directives, templates and escaped identifiers. An escaped keyword is still checked in its grammar position. Comments can carry line breaks. Consume or diagnose every byte. No implicit EOF for zero bytes.
* Use recursive descent for statements and precedence climbing for expressions. Bound nesting explicitly, including prefix and right-associative chains. Preserve parenthesized and cover grammar information until assignment, arrow and pattern decisions are final. Track Yield, Await, In, Return, Super, private-name scope, goal, strictness and labels explicitly. Roll back tokens, arena marks and diagnostics together on speculative paths. Implement automatic semicolon insertion at the grammar's permitted sites.
* Resolve the complete script or module before any user effect. Early errors have precise spans. Model script global object and declarative records separately. Prebuild function and block layouts, with TDZ sentinels and mutability. Captures point to shared binding cells. Per-iteration environments copy bindings, not shared cells. Mark dynamic scopes for direct eval and `with`. The slow lookup must still produce a Reference with base, name, receiver and strictness.
* Parser output owns indices into its arena. No stored interior pointers into growable lists. A compiled function owns constants, child function IDs, captures, strictness, formal length, bytecode, exception ranges and a PC-to-span map. Retain source slices needed for function text and diagnostics as long as a function or frame refers to them. Release transient parse state after compilation.

## Binding layouts and active records

The [declaration walk](../src/syntax/declarations.npk) builds a [plan](../src/resolve/layout.npk) on each successfully parsed `Script`. Use the original source with `resolve_name` and supply a decoded spelling. Hash probes compare the complete name, including escaped identifiers. The result is a binding ID, `UNRESOLVED` for no binding or `DYNAMIC_NAME` for a lookup that reaches `with`. Dynamic lookup itself is deferred to 04.09.

* Scope 0 models the global object bindings. Scope 1 owns the script's lexical bindings. Each function likewise has a variable record with simple parameters and a declarative child for its body. Block, catch, loop and switch layouts point to their lexical parent. All switch clauses share one layout. The simple catch parameter and its body share one layout until catch execution in 04.07.
* A scope-producing statement's `scope` identifies the scope to enter for its body. A function statement points at its function record, the body statement at its declarative child. Evaluate a switch discriminant or `with` object in the enclosing scope. Each binding statement records its originating scope and the resolved `binding` ID. The binding stores its owner, slot, kind and declaration token.
* Install lexical names throughout the tree before resolving variable declarations. Walk from the declaration site through the nearest variable environment, rejecting any conflict on that path. Repeated `var` names share one slot. A simple repeated parameter in non-strict code takes the last argument position. The last function declaration overrides a parameter or `var` initializer in the entry plan. Explicit initializer expressions still execute in statement order. Block functions are lexical. Annex B additions remain outside this subset.
* A named function expression has a `FunctionName` record between the surrounding scope and its parameter record. A declaration puts its name in the surrounding scope. The [record API](../src/vm/environment.npk) accepts a single object initializer for the private name. A later write leaves it unchanged. The assignment throws `TypeError` when the write site is strict, including a strict nested function.
* A layout's `first` and each binding's `next` enumerate distinct slots in order. [Body entry](../src/vm/environment.npk) pushes the variable and declarative records together. Failure unwinds any partial entry. Plain `var` starts as `undefined`. Lexical, parameter, function and catch slots begin with `UNINITIALIZED` and are initialized exactly once by their respective operations. Function objects and argument processing are still pending in 04.05–06.
* An ordinary read or assignment before initialization returns `ReferenceError`. Only an unresolved name can supply `undefined` to `typeof` without a read. Reassignment of a `const` gives `TypeError`. Each block entry creates fresh lexical slots on the active record stack. On every exit from `execute`, unwind to its entry depth. Closure calls will require an explicit captured parent and a distinct caller chain.

### Function bodies and captures

The [tree](../src/syntax/tree.npk) stores `start` on each expression root held by a statement, including every initializer, case test and loop update. Iterate from `start` through the root with `next_node`. On seeing `function` in an expression the parser reserves an `Expr.Function` node **before** parsing the body. Its `left` points at a `Stmt.Function` containing the optional name, parameters and block. Its `right` is the first node index after the body. This lets a parent visit the function exactly once and skip all its nested expressions. Each child body uses its own roots in the same arena. Node IDs survive list growth.

The [declaration walk](../src/syntax/declarations.npk) assigns each `Expr.Reference` its use scope in `left`. Once every declaration is known, `right` receives the resolved binding ID, `UNRESOLVED` or `DYNAMIC_NAME`. The [capture plan](../src/resolve/layout.npk) assigns one compact `Binding.cell` index within the owning layout when any use crosses a function boundary. A binding referenced only in its own function has `cell == -1`. Repeated references and sibling closures reuse the same index. Each `Layout.cells` counts those indices. A second pass in parent-first order sets `Layout.outer` to the nearest ancestor with cells, or −1. This preserves a route through an intervening function that never reads the captured name itself. These are static indices. Actual storage must be fresh per activation and per iteration for `for (let …)`. Dynamic lookup, implicit `arguments` and eval need their own treatment in 04.06 and 04.09.

[Lowering](../src/code/lower.npk) walks `Script.body` in source order. A prepass identifies reference contexts, including grouped names, and marks comma discards. Emit each expression's postorder range iteratively so long left spines need no recursive walk. The chunk owns copies of layouts and binding descriptors. The spelling index is temporary. After compilation, the VM uses binding IDs and spans and can run after the syntax arena is released.

For each distinct unresolved spelling reserve a global slot. Initialize `undefined`, `Infinity` and `NaN` at entry, including when redeclared with `var`. Other such slots represent absent names until a successful non-strict write. A direct `typeof` read can return undefined for an absent name. It must still reject an uninitialized lexical slot. A shadowed `console` never selects the `Log` intrinsic.

The VM stores a [Reference](../src/vm/environment.npk) as the active record index, binding ID and strictness at the use site. Binding slots remain roots throughout the reference's lifetime. Keep the old value on the operand stack while right-hand effects can change the slot. `Work.resolutions` lets tests count lookups independently of the instruction counter. The dispatch charge covers static resolution. The internal counter does not change `--stats`.

## Instruction set and interpreter

The current instruction record contains an opcode, one signed operand and a span. Branch targets are absolute instruction indices. The instruction list is private and in memory. Serializing or accepting foreign bytecode is outside the initial interface. Maintain one table for names, operand domains, stack effects, branch successors and possible suspension. Use it in emission checks, disassembly and verification.

| First instructions | Stack effect, bottom to top | Contract |
| --- | --- | --- |
| `Const k` | empty → value | Check every pool entry and the index. Accept Boolean, null, live String and unsigned BigInt literals and unsigned Numbers including +Infinity. Reject stale or incomplete handles, negative numbers, −0 and NaN. |
| `Undefined` | empty → undefined | Supply an empty script result or the value for `let x`. |
| `Begin` | empty → undefined | Reserve operand zero for the current result in scripts with statement control flow. |
| `Clear` | previous → undefined | Begin a conditional statement, loop or switch. |
| `Complete` | previous value → value | Replace the saved result after an expression statement. |
| `Mark`, `Clause` | unchanged | Verified statement or switch body destination. Only the saved result may be live. |
| `Go p`, `Unless p` | unchanged or test → empty | Jump unconditionally or consume a test and jump if falsy. |
| `Transfer p` | unchanged | Unwind intervening lexical records and jump to a break or continue destination. |
| `EnterSwitch s` | key → key | Enter the shared switch scope after evaluating the discriminant. |
| `Case p` | key test → key or empty | Compare with strict equality. Jump on a match and discard the key. |
| `NoMatch p` | key → empty | Go to default or the end of the clause list. |
| `Enter s`, `Leave s` | unchanged | Push or pop exactly the next nested block record. |
| `Init b` | value → empty | Initialize a lexical slot in the current record. |
| `Load b`, `LoadType b` | empty → value | Read a visible binding. Only `LoadType` immediately before `TypeOf` tolerates a missing name. |
| `Target b` | unchanged | Push the resolved reference on a separate target stack. |
| `Read` | empty → value | Read the most recent target, retaining the reference. |
| `Store` | value → value | Pop the target and write once. A failed write produces a guest error. |
| `PreInc`, `PreDec`, `PostInc`, `PostDec` | value → result | Convert the old value with ToNumeric. Pop the target and write the new Number or BigInt. Return the new value for prefix and the old numeric value for postfix. |
| `Pos`, `Neg`, `Not`, `BitNot`, `Void`, `TypeOf` | a → result | Apply one unary operator after evaluating the operand. |
| `Add`, `Sub`, `Mul`, `Div`, `Rem`, `Power` | a b → result | Pop right then left. Apply primitive conversions in source order. |
| `BitAnd`, `BitOr`, `BitXor`, `ShiftLeft`, `ShiftRight`, `UnsignedShiftRight` | a b → result | Use 32-bit patterns for Numbers. Preserve arbitrary precision for BigInts. |
| `Equal`, `NotEqual`, `StrictEqual`, `StrictNotEqual`, `Less`, `Greater`, `LessEq`, `GreaterEq` | a b → Boolean | Compare after evaluating both operands. |
| `Jump p` | unchanged | Transfer to PC p. |
| `JumpFalse p` | test → empty | Consume the test on both paths. Transfer to p when falsy. |
| `And p`, `Or p`, `Coalesce p` | a → a or empty | Jump with a intact when falsy, truthy or non-nullish respectively. Otherwise drop a and fall through. |
| `AndAssign p`, `OrAssign p`, `CoalesceAssign p` | a → a or empty | Same choice. Drop the read reference on the jump. Retain it for `Store` on fallthrough. |
| `Log n` | n values → undefined | Temporary first-program intrinsic, replaced by normal property lookup and call in 05.02. |
| `Pop` | a → empty | Drop a displaced completion, a `var` initializer result or the left side of a comma. |
| `End` | a → empty | Terminal instruction, returns script completion. Empty input supplies undefined. |

For `2 + 3 * 4` emit three constants, `Mul Add End`. Peak operand depth is three. For `x += y` emit `Target x`, `Read`, `Load y`, `Add` and `Store`. The [verifier](../src/code/chunk.npk) checks ordered layout links, visible bindings, lexical initialization instructions, balanced blocks and nested targets. Each target saves the current operand depth. Its right side can consume only operands above that depth. No target can cross a block boundary or survive `End`. A declaration may run with a previous expression completion still on the stack.

### Branch verification and tracing

[Lowering](../src/code/lower.npk) marks the final node of each left subtree that needs an intervening instruction. Pending branch PCs nest in a stack. For `a ? b : c` the question mark emits `JumpFalse`. At the colon emit `Jump` over c and set the first destination to the start of c. Patch the second destination after c. For logical assignment the guard follows `Target` and `Read` and skips past `Store`. Source spans identify the operator responsible for each transfer.

The [structural pass](../src/code/chunk.npk) checks all instruction spans, operands, branch destinations, scope nesting and initialization sites, even in unreachable code. Scope changes, lexical initialization and statement control instructions delimit expression regions. Expression jumps can land on such an instruction but cannot bypass or repeat it. They also cannot enter an update, logical assignment guard, `Read` or the second half of a direct `typeof` query.

The worklist starts with zero operands and no pending references. Each PC gets one entry map. Height −1 denotes unreachable code. A target index names the `Target` or `Read` instruction that produced the current reference. Following its entry map recovers the saved base and preceding state. Every later edge to that PC must agree on height and the same reference chain. This keeps the maps linear in the size of the chunk. Check underflow on each reachable path and reserve the maximum operand depth. Report verifier failure as an engine defect before any guest effect.

The [VM](../src/vm/run.npk) charges each dispatched instruction, including every backward jump. The internal `execute_traced` entry point accepts a bounded branch trace. Each event records the source span, PC, selected successor, taken flag and outgoing operand and reference depths. The trace holds no guest values. A full trace marks truncation and execution continues. [Tests](../tests/unit/branches.npk) compare actual transfers to the verifier maps.

### Statement control flow

Scripts containing statement branches or labels use `Begin`. The verifier protects the saved result below every ordinary operand and reference. This slot is a GC root. Declarations and empty statements leave it alone. `Clear` models the initial undefined value of a conditional, loop or switch. Only `Complete` replaces it with an expression result. Scripts without statement control flow keep the compact straight-line encoding and its work costs.

Each map records the opening instruction of the active scope and the latest lexical initialization in that scope. Ordinary statement jumps must land at a `Mark` in the same scope and initialization state. An outgoing `Transfer` can also walk the opening instructions up to an ancestor, restoring its state. The VM follows that verified path when dropping records. Only a forward case selection in the same switch may jump over a lexical initializer. The skipped slot remains uninitialized at runtime.

The [destination stack](../src/code/labels.npk) resolves unlabelled breaks to the nearest loop or switch and unlabelled continues to the nearest loop. Named jumps use the declaration offset saved by the parser. Multiple labels can share the same continue target. Unresolved transfers link through their operand fields until the destination is known. For `for`, emit the update from its own root after the body. A continue targets that update, or the loop head when no update exists. For `do…while` it targets the test.

Each case test has its own expression root in `Clause.a`. Emit all case tests before the bodies so that the discriminant stays rooted during the search and fallthrough skips the remaining tests. `Work.backedges` counts every taken transfer to the current or an earlier PC, even when the bounded trace is full. This counter is internal and the public statistics format stays unchanged.

### Frames and completions

Frames store realm, function, PC, stack base, environment, receiver, new target and handler depth. A VM loop advances explicit frames, including when getters, proxies, coercions and built-ins re-enter. Carry continuation state across nested calls. Use explicit completions for normal, return, throw, break and continue with optional value and label. Distinguish empty completion from undefined. `finally` saves the pending completion, which an abrupt finalizer supersedes. Suspending a generator or async function saves its stack segment, handlers and resume mode. Primitive operations report language errors as throw completions. An out-of-budget result goes directly to the host. Do not convert Nitpick traps into catchable JavaScript errors.

## Values, references and the heap

Begin with a discriminated value and separate payload fields. Use `flt64` for Number. Keep undefined, null, boolean, string, symbol, BigInt and object distinct. Private names, missing properties, holes, uninitialized bindings and absent descriptor fields are internal states. Never encode them as user-visible undefined. Keep SameValue, SameValueZero, strict and abstract equality separate. Representation changes require differential evidence for all four.

The [current representation](../src/value/value.npk) stores the tag, boolean, binary64 value and a non-owning heap handle separately. `HeapSlot` and `Generation` are distinct types. A reference requires both fields to be nonzero and a tag for String, Symbol, BigInt, Object or an internal private name. The handle carries its own kind. `reference_value` checks that it matches the value tag. Only a lookup in the owning heap proves liveness. Empty completions have their own internal tag.

### Primitive operators

[Operator dispatch](../src/vm/operate.npk) consumes the arity checked by the [verifier](../src/code/chunk.npk). For `+` with a String on either side, convert the other primitive to String and concatenate. For unary `+` use ToNumber. For other arithmetic and bitwise operators use ToNumeric and reject mixed numeric kinds. Keep both inputs rooted during allocating conversions. The join roots the resulting pair before allocating its output. Number shifts mask the right operand to five bits. Unsigned right shift produces a nonnegative Number and rejects BigInts.

[Comparison](../src/value/compare.npk) follows [ECMA-262 `7.2](https://262.ecma-international.org/17.0/#sec-testing-and-comparison-operations). Strict and loose equality share the same test on like kinds. SameValue distinguishes the signs of zero. SameValueZero merges them. Both consider two NaNs equal. Compare strings by UTF-16 code unit, BigInts by signed magnitude and Symbols and objects by live identity. For a BigInt paired with a String in loose equality or ordering, parse the entire string as an integer. Invalid text and unordered numeric pairs make all four relational predicates false.

To compare a BigInt with a finite Number, handle signs first. Record whether the Number has a fraction, then compare its integral part one base-2³⁰ digit at a time. The most significant unequal digit decides. A binary64 value has at most 1,024 integral bits, so the loop takes at most 35 iterations. Reverse the comparison after evaluating operands in source order.

[Number exponentiation](../src/value/power.npk) handles the [specified special cases](https://262.ecma-international.org/17.0/#sec-numeric-types-number-exponentiate) first. The finite approximation uses two binary64 words to retain rounding residuals. Use repeated squaring for integer exponents of magnitude at most 1,024 to preserve halfway products such as `7 ** 19`. For the general path, reduce the logarithm near one, evaluate the odd series for twice the inverse hyperbolic tangent, and reduce the exponent by a multiple of ln 2. Evaluate the exponential series on the small remainder. Round subnormal outputs in units of 2⁻¹⁰⁷⁴ before scaling. This approximation has no general guarantee of correct rounding.

### Primitive conversions

[Conversion dispatch](../src/value/coerce.npk) implements primitive operations from [ECMA-262 §7.1](https://262.ecma-international.org/17.0/#sec-type-conversion). Check `ValueResult.status` before using the value. A TypeError, RangeError or SyntaxError belongs to the guest. A budget refusal goes to the host. Treat stale handles, missing payloads and internal sentinels as engine errors.

1. Call `convert_primitive` on known primitives. ToBoolean also accepts objects directly and never calls a guest method. ToNumeric preserves a BigInt. ToNumber rejects both BigInt and Symbol. ToBigInt accepts BigInts, Booleans and valid integer strings. Invalid text gives SyntaxError here. For comparisons use `big_from_string` directly to retain its undefined outcome. Signed and unsigned 64-bit conversions use `big_width` after conversion.
2. Call `start_conversion` when the input might be an object. A `Done` result is immediate. A `Call` holds a rooted receiver and a hint. Plain ToPrimitive uses the default hint, string and property-key conversions request string, and the numeric family requests number. [05.03](steps/05-objects.md) supplies method lookup, ordering and calls. Finish each request exactly once with `finish_conversion` on both successful and abrupt exits, innermost first. Supply current root views after reentry. The request retains no pointer to an earlier operand stack. Reject an object as a final primitive result.
3. Implicit string conversion preserves existing Strings and prints either Number zero as `"0"`. ToPropertyKey preserves a Symbol and applies ToString to all other primitive results. [Numeric keys](../src/value/numeric_text.npk) have separate tests. CanonicalNumericIndexString recognizes `"-0"` specially and otherwise requires a Number to print back identically. Ordinary array indices use canonical unsigned decimal from 0 through 2³²−2.
4. [Integer conversion](../src/value/integer.npk) checks non-finite and already integral large Numbers before any integer cast. For a fixed width, truncate toward zero, reduce modulo the power of two and adjust the signed range. ToUint8Clamp rounds halfway cases to even. ToLength clamps to 0 through 2⁵³−1. ToIndex checks that range after truncation and raises RangeError outside it.

### Number conversion

The [reader](../src/value/read_number.npk) accepts validated unsigned digit spans from either the scanner or [StringToNumber](https://262.ecma-international.org/17.0/#sec-stringtonumber). Lowering skips explicit base prefixes. Unary negation is a separate instruction, so even a literal that rounds to zero can produce −0. For up to 15 significant digits with an exactly representable integer coefficient and a decimal scale between −22 and 22, each operand is exact and one multiply or divide suffices.

[Numeric string parsing](../src/value/numeric_text.npk) trims ECMAScript whitespace and line terminators and checks the entire remaining UTF-16 span. Only decimal and Infinity forms accept a sign. Leading zeros stay decimal and separators are invalid. Empty trimmed text gives +0. Invalid numeric text gives NaN. Apply the sign after rounding, including on underflow. Once each unit is known to be ASCII, read its low byte with stride two. The source path uses stride one. Both paths share the rounding algorithm and need no full-size text copy.

For longer inputs, form an exact ratio of [bounded integers](../src/value/natural.npk). Extract the representable significand bits and compare twice the remainder with the denominator. Round exact ties to an even significand, including at the subnormal and overflow boundaries. The largest required negative power of two at a rounding midpoint is −1075 and the multiplier has at most 54 bits. Multiplication by 5^1075 thus needs at most 768 significant decimal digits. Keeping 800 digits and recording whether any discarded digit was nonzero resolves every tie. After discarding magnitudes outside the binary64 range, the largest denominator is 10^1123. The 128 limbs of 30 bits leave room for normalization and doubling. Storage stays fixed even for a 1 MiB literal.

The [formatter](../src/value/print_number.npk) follows [Number::toString](https://262.ecma-international.org/17.0/#sec-numeric-types-number-tostring). Track both rounding midpoints while generating digits. Above the smallest normal, a power of two has a closer neighbour below than above. Include a midpoint only if the significand is even. Stop at the first precision that can round back, choosing the nearer candidate and then the even one on ties. Base 10 uses scientific notation below 1e−6 and from 1e21 upwards. The other bases use a radix point as needed and lowercase digits. Both signs of zero convert to `"0"`. Only the shell display preserves `-0`.

### BigInt

The [BigInt entry points](../src/value/bigint.npk) operate on values after primitive conversion. Each `Fields.BigInt` owns [little-endian limbs](../src/value/limbs.npk) in base 2³⁰. The sign is separate. Zero has zero significant limbs and a clear sign. Every other value has a nonzero highest limb. A product of two limbs plus an existing limb and carry fits in a signed 64-bit temporary. Compare signs and magnitudes directly. Handles can differ for equal values.

* Preserve only shape information and rooted handles across an allocation. Reserve the cell, output capacity and scratch space together. Reacquire inputs by handle. The numerical kernels borrow them without calling guest code or collecting. Drop temporary arrays before reducing the reservation to retained capacity. Keep even a zero’s minimum list allocation charged. A BigInt has no child references. Its owning list still drops on release or heap teardown.
* [Arithmetic](../src/value/big_arithmetic.npk) follows [ECMA-262 §6.1.6.2](https://262.ecma-international.org/17.0/#sec-ecmascript-language-types-bigint-type). Divide magnitudes, truncate the quotient toward zero and give the remainder the dividend’s sign. Division or remainder by zero and negative exponents give RangeError. For exponentiation, square from the high bit down. Handle zero, ±1 and ±2 directly. An exponent of zero always gives one.
* [Bit operations](../src/value/big_bits.npk) apply sign extension in two’s complement. Account for any lost bits when shifting a negative value right, which rounds toward negative infinity. Reverse direction for negative shift counts. Counts larger than two limbs can exceed every possible bit position in this heap. Keep their parity for powers of −1. Reject mixed Number arithmetic and unsigned right shift with TypeError. [Width conversion](https://262.ecma-international.org/17.0/#sec-bigint.asintn) takes a width after ToIndex, retains the low bits and interprets the high bit according to the requested signedness.
* The [text operations](../src/value/big_text.npk) distinguish source spans validated by the scanner from [StringToBigInt](https://262.ecma-international.org/17.0/#sec-stringtobigint). The latter trims ECMAScript whitespace and line terminators. Empty text gives zero. A sign is legal only with decimal digits. Invalid syntax returns `Ok` with `undefined` so callers can select the appropriate comparison or exception behavior. Read decimal digits nine at a time. Pack binary, octal and hexadecimal directly. Print bases 2 through 36 using lowercase digits. Power-of-two radices read bit groups directly.
* The guest byte budget covers limb capacity, conversion buffers and scratch space. The cumulative work budget also charges the estimates below. Both refusals produce `ValueStatus.Limit`, distinct from guest exceptions and defects.

### Work accounting

Each execution has a [work counter](../src/work.npk) on its heap. Check a charge against the remaining allowance before the corresponding conversion or result allocation. For a product with a nonzero row count, divide the remaining allowance by that count and reject any larger column count before multiplying. Keep successful charges even if a later part of the operation fails. A rejected charge adds nothing. Storage retries leave prior work intact and never charge it again.

| Operation | Units |
| --- | --- |
| Literal conversion | One per source byte of a Number or BigInt token, including prefixes, separators and suffixes. One per cooked UTF-16 unit for strings, including atom hits. |
| Environment entry | One per record and one per distinct binding slot. A failed second entry preserves charges for the first. |
| Verified bytecode | One before each executed instruction, including jumps, `Pop`, logging and `End`. Literal conversion is charged even for skipped code. Stop at its span before performing effects if this charge fails. |
| String operations | One per input UTF-16 unit for numeric conversion, per input byte for UTF-8 interning and per output unit for slicing or joining. Charge a comparison for the shorter string. |
| Number operations | Fixed-width arithmetic is covered by the instruction. Number exponentiation adds 64 for the bounded kernel. Comparing a finite Number and BigInt adds 35 for the maximum number of 30-bit digits. |
| BigInt operations | Charge initialized output and scratch limbs. Binary operations that compute a new magnitude also pay for both input lengths. Compare two BigInts for the shorter limb count. |
| BigInt conversions | Parsing decimal digits adds the square of the number of nine-digit groups after leading zeros. Formatting charges the digit capacity and sign. Grouped output also pays twice the square of the input limb count. |
| BigInt arithmetic with variable products | Charge the product of operand limb counts for multiplication, dividend bits times scratch limbs for multiword long division and squared output capacity for repeated squaring. Direct small-base powers use the linear path. |
| Display | One per UTF-16 unit including a BigInt suffix, excluding the terminal newline. Charge before UTF-8 encoding and before writing any part of a line. |

These deterministic estimates bound guest work at the indicated operations. They exclude source parsing, bytecode verification, collection, diagnostic reporting and host I/O time. The [CLI limits](runtime.md#resource-limits) apply to one loaded input. The host allocator, parser arena, bytecode, VM lists and native formatting buffers are outside the current guest byte budget.

### Heap contracts

The [slot table](../src/heap/slots.npk) owns a list of cells and an explicit stack of temporary roots. Handles and scope tokens are local to one heap. Do not transfer them between isolates. `slot_index` returns a zero-based index or −1. Check the result before indexing and repeat the lookup after allocation, callbacks or reclamation. Retain handles across list growth. Only the heap manages cell metadata. The [retirement test](../tests/unit/heap.npk) sets one generation just below its maximum to exercise the last reuse.

1. A one-based `HeapSlot` of zero denotes absence and ends the free list. Allocate a new cell at generation one, or pop the free list and increment the generation. Match the expected kind against both the handle and the live cell. On release set the kind to `Empty` and credit its auxiliary storage. If the generation has reached the uint32 maximum, retire the slot permanently. Otherwise link it onto the free list.
2. Open a scope with `begin_roots` and immediately defer a matching `end_roots`. The [push_twice fixture](../tests/unit/heap.npk) demonstrates success and an error return. `root_values` validates a complete argument group before pushing any member. Immediates need no stack entry. Count duplicate roots per cell so release fails until the final pop. The innermost token restores the previous stack length and scope. Reject stale and out-of-order tokens without popping.
3. Charge the capacities of the cell table, environment stack, root stack, atom index and Symbol registry plus live auxiliary reservations. At creation, `new_heap` requires room for one cell, one environment header, one root handle, one atom bucket (a slot number) and one registry bucket (a handle). A single-element push into a full list doubles capacity in the [pinned prelude](https://github.com/alternative-intelligence-cp/nitpick/blob/2ab8d2c4b258d516400371dc8211d513b915d3cf/src/prelude/prelude.npk#L2280-L2328). Recheck this rule on compiler updates. Check the combined cost against remaining bytes before growing any list or taking a free slot. `resize_aux` takes an absolute reservation in bytes. Reserve before allocating payload storage and return bytes after shrinking it. Track peak usage even after release. These charges cover heap storage only. The host allocator's overhead and the fixed `Heap` record are outside this budget.

Each [environment record](../src/heap/slots.npk) reserves its header growth and slot vector together. The vector owns at least one element even when empty. Charge its capacity as auxiliary bytes and release it on scope exit. The header stack retains capacity. On the pinned x86-64 build the first header adds 32 bytes to the [milestone 03](../research/values.md) measurements. The initial heap now uses 188 bytes and the forced collection demo peaks at 2,427 bytes.

### Heap strings

The [string implementation](../src/heap/utf16.npk) uses an owning Nitpick buffer of two bytes per UTF-16 unit, stored low byte first. The byte length is explicit. Empty strings have an initialized payload with zero bytes. Index and slice by code unit. For iteration use `point_at` and advance by the returned width, which can be two for a surrogate pair. Compare by length and content without normalization. Slices and concatenations root their sources, reserve the full output and copy the requested ranges after reacquiring the inputs.

Lowering interns cooked units before releasing the parser arena. Different spellings of the same value share a handle in one heap. An atom is an interned string. The [index](../src/heap/slots.npk) chains atoms by slot number, resolves hash collisions by comparing units and doubles when full. Rehashing, cell growth and payload bytes share one budget check. The index is weak. Unlink an atom before releasing its buffer and recycling its slot. The collector keeps constants alive through the code that owns them, independently of the index.

Host input must be well-formed UTF-8. `Utf8Policy.Strict` refuses unpaired surrogates on output. `Utf8Policy.Replace` substitutes U+FFFD and leaves the stored units untouched. The [VM](../src/vm/run.npk) uses replacement for terminal output.

### Symbols and private names

The [identity operations](../src/value/symbol.npk) take a String after any guest conversion. A local [Symbol](https://262.ecma-international.org/17.0/#sec-symbol-objects) can also have an absent description, exposed as `undefined`. Each local Symbol and each [private name](https://262.ecma-international.org/17.0/#sec-private-names) gets a fresh handle. Its cell holds a strong edge to its description when present. Compare live Symbols by identity and Strings by UTF-16 content. Only those two types can be public property keys. Private names are internal values, even when their descriptions match a public key.

One heap serves one agent. All its realm tables share two sets of strong roots.

* `symbol_for` probes an append-only registry. Compare the full key after a hash match, including for non-interned strings. Store the key as the registered Symbol’s description so `symbol_key_for` needs no reverse search. Only registered Symbols have registry keys. A miss reserves the cell and any table growth together, protecting the pending key during collection. Double the bucket count before the next insertion would take the table above half full. A hit needs no guest allocation.
* `well_known_symbol` fills a fixed array in the heap record on demand. The 13 entries follow [ECMA-262 Table 1](https://262.ecma-international.org/17.0/#sec-well-known-symbols). Publish an entry only after both the description and the Symbol exist. For example, `Symbol.iterator` and `Symbol.for("Symbol.iterator")` are distinct.

[ToString](https://262.ecma-international.org/17.0/#sec-tostring) on a Symbol returns the guest TypeError outcome. Explicit `String(symbol)` wraps its description in `Symbol(...)`, preserving all code units. An empty description and an absent one both display as `Symbol()`. Check `ValueResult.status` before using the value. Keep a guest type error, a budget refusal and an invalid internal handle separate when connecting these operations to the VM.

### Garbage collection

The [VM](../src/vm/run.npk) lends the [collector](../src/heap/collect.npk) a `RootViews` record at a safe point. These cover the entire active constant pool, the live portion of the operand stack and the realm table. The current shell runs a single frame and starts with an empty realm table. The collector also reads all active environment slots, the scoped roots, Symbol registry and well-known Symbol cache. A Nitpick local holding a handle confers no liveness. Publish values before collecting, including the result of a string addition. Keep the pool visible even when the next literal has yet to execute.

Object cells can own an exact-size vector of strong `Value` fields. `set_fields` checks every edge and the byte budget before replacing the vector. This is the storage used to exercise reachability. Guest property descriptors and internal methods follow in milestone 05.

1. Mark on discovery and push the slot onto the gray stack. Live cells lend their unused `next_free` link, so marking needs no separate allocation even when the heap is full. Pop a slot, reset its link and visit its fields. Each reachable cell enters the stack once. An invalid root or traversed edge cancels collection, clears pending links and marks, and leaves all cells and counters intact.
2. Sweep once in slot order, clearing survivor marks and releasing unmarked cells through `release_slot`. The weak atom chains have links in both directions for constant-time removal. Release drops owned buffers and vectors, returns their auxiliary charges and recycles or retires each slot. Table capacity stays charged.
3. `Heap.gc` records completed cycles and the most recent survivor count, reclaimed cell count and reclaimed auxiliary bytes. The [debug verifier](../src/heap/verify.npk) runs outside collection, after constructors have installed string payloads. It checks every field, recomputes atom hashes and root multiplicities, bounds link walks, and reconciles free, retired and live slots with the byte totals. Only this debug pass needs a scratch counter per slot.

### Allocation and recovery

Guest constructors use [allocate.npk](../src/heap/allocate.npk). The `try_` functions in [slots.npk](../src/heap/slots.npk) perform a single storage operation without collecting. Use those directly only inside heap machinery or to set up controlled storage tests.

* Treat a cell, its initial payload and any atom or registry table growth as a single reservation. Replacing a field vector, growing a separate auxiliary reservation and expanding the root stack are also reservations. An intern hit, a root push within capacity and shrinking a reservation need no new storage.
* On a budget refusal, trace the current owners and retry the complete operation once. Recompute capacity charges, atom occupancy, free slots and indices. Never replay the guest instruction or its effects. If marking finds a stale or mistyped edge, `Heap.alloc.invalid` signals an internal error. Ordinary exhaustion remains recoverable.
* During lowering, include the partial constant pool. During execution, include the full pool, operands and realm entries. Keep a host argument on the stack until the call returns. The VM returns a non-owning completion. A caller retaining it must root it before another allocation.
* Pass an entire argument group to `root_values` inside one deferred scope. During stack growth the pending group itself supplies roots, including arguments that have no other owner. Field replacement likewise protects the owner and incoming values. After validating the group, reserve capacity for all references before pushing any of them. A failed registration leaves the scope unchanged.
* The [string operations](../src/heap/utf16.npk) pin conversion inputs and transfer the converted temporary to the join without an intervening allocation. The join pins its inputs before allocating the destination and validates them again afterwards. Releasing a cell unlinks weak entries and overwrites the owning fields, which drops their Nitpick storage before reuse. Live fields drop with the enclosing heap at teardown.
* `Heap.alloc.requests` counts logical guest reservations. `retries` counts attempts after budget refusals. The `--gc-stress` option moves collection before each request and omits the redundant second collection. `fail_at` models terminal failure of a one-based request. The host allocator, compiler arenas and bytecode lists are outside this fault model.

### Further heap work

Extend the [milestone 03](steps/03-values.md) contracts as new owners and value kinds enter the VM.

1. Each entry owns its variable storage exactly once. Handles contain no owning Nitpick strings or lists.
2. Extend the root views as new owners land. Include all frames and code, realm intrinsics, locals, captures, pending completions, handles held by native code, jobs, registered I/O, live modules and suspended continuations. A scoped root stack must unwind to its saved length on every exit, including exceptions. Push temporaries before an operation that can allocate. Mark before following edges. Avoid guest calls while collecting.
3. Trace weak maps to an ephemeron fixed point, then clear dead weak references and queue finalizers for later jobs. Keep dereferenced targets through the appropriate job boundary. Test weak behavior with an explicit test-only collection hook. Heap reachability cannot decide when to close a file or socket. Give host resources explicit close and cancellation rules.
4. Account for auxiliary bytes as well as cells, including backing stores, atoms, bytecode, module records, suspended stacks and queued data. Check arithmetic before allocation. Preallocate room for failure reporting. Extend allocation stress and budget tests to every new owner.
5. Store JS strings as UTF-16 code units with explicit length. An ASCII or Latin-1 fast path must agree at surrogate, NUL and concatenation boundaries. Intern property names per isolate with content equality. A property key is a string or symbol. Enumerate index keys numerically, then other strings in creation order, then symbols in creation order. Deletion and recreation change order.
6. Start objects with a prototype, extensibility bit, internal kind and an ordered property table. Implement the internal methods once. Arrays, integer-indexed objects, mapped arguments, strings, namespaces, bound functions and proxies override the exact operations they need. Accessors receive the original receiver. Capture descriptor presence bits separately from values. Recheck invariants after user code.

## Nitpick stress points

| Workload | Risk to exercise | Required independent observation |
| --- | --- | --- |
| Source arenas and decoded text | Lent slices, moved locals and list relocation | Retain early tokens after thousands of insertions, then drop the owner. Compare owned results with source bytes. |
| NaN, minus zero and conversions | Float predicates, casts, remainder and shifts | Inspect sign via reciprocals and compare bit patterns at both optimization levels. |
| VM joins and abrupt completion | Variant dispatch, nested returns and aliasing | Compare trace, side-effect order and final status with a direct model. |
| Weak edges and host handles | Reclamation, generation reuse and teardown | Track live handles, files and bytes before and after repeated success and refusal. |
| Polling, workers and queues | Partial writes, interruptions and ordering | Replay the same fake clock and readiness trace, then exercise real descriptors. |
| Large generated programs | Compiler scaling, branch depth and stack guards | Record cold compilation cost, bounded diagnostics and the first failing size. |

For a suspected compiler issue reduce the smallest independent `.npk` program under `tests/compiler/`. Record pins, command, expected and observed values at both levels, IR location and a workaround with a removal test in `research/findings.md`. Keep the reproducer here. Do not change a sibling checkout to make the case pass.
