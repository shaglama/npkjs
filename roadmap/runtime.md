# Runtime and command contracts

The conventions draw on [Node's CLI](https://nodejs.org/api/cli.html) and [Deno's permission model](https://docs.deno.com/runtime/fundamentals/security/). The contracts below are npkjs decisions. Maintain a compatibility table with the first version, tests and known differences as each API lands.

## Process interface

| Form | Behavior |
| --- | --- |
| `npkjs --help`, `--version` | Write to stdout and exit successfully. No input read. |
| `npkjs -e SOURCE [args...]` | Run a script. Discard the final completion. |
| `npkjs -p SOURCE [args...]` | Run and print its completion plus LF, including undefined. Use a stable inspector with no getter calls. |
| `npkjs [--] FILE [args...]`, `npkjs -` | Run the named file or raw stdin. A literal `--` ends option parsing. Subsequent arguments belong to the script. |
| `npkjs --check FILE` | Decode, parse and check early errors only. No evaluation, resolution or I/O beyond reading that file. |
| `npkjs` | Piped stdin acts as `-`. Terminal input starts the persistent REPL once available. Initially require an explicit mode. |
| `npkjs --input-type=module -e SOURCE` | Use the module goal. Files use `.mjs` for modules, `.cjs` for CommonJS once implemented and nearest package type for `.js`, default script. |
| `npkjs test [paths...]`, `npkjs run NAME` | Explicit local test and package tasks. A file with the same name can be selected with `--`. |

Implement options incrementally. Before an option or goal is available, reject it explicitly. Parse options before input only. Keep program arguments byte-for-byte up to the documented UTF-8 boundary. Never treat a missing input as an empty script. Help lists only available options.

| Exit | Meaning |
| --- | --- |
| 0 | Successful execution, including a false completion. |
| 1 | Uncaught guest exception, unhandled rejection, failed test, syntax or module error. |
| 2 | Invalid invocation or conflicting options. |
| 3 | Entry input or output failure, including invalid external encoding. |
| 4 | Explicitly unsupported implementation feature during development. |
| 5 | Host permission denied before guest execution. Guest calls instead throw or reject a structured error. |
| 6 | Configured engine resource limit. |
| 70 | Internal engine or verifier fault. Unexpected Nitpick trap codes and signals also fail the harness. |

A guest's explicit exit code supersedes normal completion. Keep test results on a separate channel. Print diagnostics on stderr in the form `<source>:<line>:<column>: <category>: <message>` for located errors, or `npkjs: <message>` otherwise. Use `<eval>` and `<stdin>` for virtual inputs and numbered labels such as `<eval:1>` and `<Function:2>` for generated sources. Escape control bytes in labels. A failed eval parse can contribute a frame at the syntax error. Preserve the original line, offset, phase, error class and stable code in structured output. Never log a guest object by invoking its accessors while reporting a fault.

## Structured diagnostics

`--diagnostic-json` replaces a located error line with one UTF-8 JSON object followed by LF on stderr. Success and handled exceptions produce no error record. The shell preserves earlier stdout, the process exit status and the order of any following `--stats` record. Usage errors, file-open failures and other failures without a source position retain the `npkjs:` prefix. A failed write exits 3.

| Field | Meaning |
| --- | --- |
| `phase` | `decode` for source encoding, `parse` for syntax and early checks, `compile` for lowering and initial budget checks, or `runtime` for execution. |
| `code`, `category`, `message` | Numeric exit status, diagnostic class and display text. Explicit thrown values use `Uncaught`. JSON escaping preserves controls in the decoded message. |
| `source` | `<eval>`, `<stdin>`, a supplied filename or the generated source label. Each invalid UTF-8 byte in a filename becomes U+FFFD. |
| `offset`, `line`, `column` | Zero-based offset in bytes for external input or UTF-16 units for generated code. Lines and UTF-16 columns start at one. |
| `frames` | Innermost first, up to 16 entries for an uncaught guest exception. Empty before execution and for host refusals. Each entry adds `function` and an exclusive `end` in the same units as its offset. If a generated source appears, each frame also gets `source`. |
| `truncated` | True if the frame limit omitted at least one caller. |

[Stack frame names](../src/driver/diagnostics.npk) come from the decoded declaration or expression identifier. They are independent of the public `name` property. For a method, getter or setter with an identifier key, show the decoded key. Other method keys use `<anonymous>`. An identifier longer than 128 source bytes displays as `<long name>`. Other labels are `<script>`, `<generated>`, `<anonymous>` and `<arrow>`. The top span is the failing token. An explicit caller points to its opening parenthesis. An implicit accessor call points to the triggering property operation. A rethrown runtime error preserves its creation sites, while throwing a caught primitive starts a fresh trace. No guest method runs to obtain a name or message.

## Execution traces

`--trace N` accepts a decimal integer from 0 through 65,536. It records the first N instructions that begin execution. A rejected dispatch charge has no record. A paid instruction that later fails still has one. A full buffer stops recording steps while the VM continues counting. Syntax checks and failures before dispatch produce no trace.

The [writer](../src/driver/trace_output.npk) emits one JSON object per line on stderr after any diagnostic and before `--stats`. The summary appears even with `--trace 0`. A failed write exits 3. For machine-readable errors too, use `--diagnostic-json`. Tracing records positions and control decisions without inspecting guest values.

| Step fields | Meaning |
| --- | --- |
| `trace`, `source`, `pc` | `"step"`, the positive source ID and the zero-based instruction index within that source. The shell starts at ID 1. A failed guest parse can consume an ID without producing any steps. |
| `op`, `operand` | [Opcode name](../src/code/chunk.npk) and signed instruction operand. A jump operand names its static destination. A `Resume` operand identifies the finalizer scope. Its saved transfer supplies the destination. |
| `depth`, `offset`, `end` | Number of suspended callers on entry, then the half-open source span in bytes for the entry script or UTF-16 units for generated sources. |
| `next`, `taken`, `height`, `targets` | For a completed branch, the actual successor PC, branch decision and outgoing operand and reference depths relative to this frame. A transfer can visit cleanup before reaching its static destination. |
| `flow` | `Catch`, `Finally`, `Resume` and `IterClose` report the received or restored completion as `normal`, `throw`, `return` or `transfer`. |
| `originSource`, `originPc` | For abrupt handler flow, the instruction that initiated it. The diagnostic can point inside a string that failed to compile. |
| `tail` | Present and true only on a call that actually replaced its frame. |

The last trace object has `trace` set to `"summary"`. It counts paid `instructions`, completed `branches` (including fallthrough decisions and each transfer through cleanup) and `handlers` (entries into catch, finally or iterator close). A normal resume contributes no branch. The final `completion` is `normal`, `throw`, `limit`, `unsupported`, `io` or `internal`. The `truncated` flag means one or more steps were omitted. An exactly full trace is complete.

## Resource limits

Before `-e`, `-p`, `--check`, `--`, a filename or `-`, the [driver](../src/driver/cli.npk) accepts the following options in any order. Each can appear once. For the heap and work limits supply a separate argument of ASCII decimal digits between 0 and 9,223,372,036,854,775,807 inclusive. Missing arguments, duplicates, signs, separators and overflow are usage errors. A limit-looking token after the input selector is handled by that selector or left as a script argument.

| Option | Effect |
| --- | --- |
| `--heap-bytes N` | Set the guest storage budget, default 67,108,864 bytes. A value below the initial footprint gives a located limit error before lowering. |
| `--work-limit N` | Set the cumulative [work allowance](engine.md#work-accounting), default 67,108,864 units. The first unaffordable charge stops the run. |
| `--diagnostic-json` | Report [located failures](#structured-diagnostics) as JSON. |
| `--trace N` | Retain up to N [instruction records](#execution-traces) and report totals. |
| `--stats` | Append one JSON line to stderr after diagnostics for a loaded input. No extra stdout. |
| `--gc-stress` | Collect before every logical guest reservation. Omit the usual post-instruction threshold collection and the redundant retry. Verify the heap at teardown. |

Work accumulates from lowering through the last instruction. A series of BigInt operations can exceed the new default even if each operation fit the previous per-operation allowance.

Parsing the entry script precedes both guest budgets. A later `eval` or `Function` call shares the running budgets and charges one work unit per UTF-16 unit before copying source. The guest source limit is 524,288 units. The [registry](engine.md#compilation-during-execution) limits retained code and source storage to 64 MiB including the entry. `--check` validates the options and parses without creating a guest heap. Source size and nesting limits still apply. Successful syntax checks and parse errors report zero counters when requested. Usage, help, version and failures to load the input produce no counter record.

The [counter record](../src/driver/stats.npk) contains integer fields. `work` counts accepted charges. `instructions` counts instructions that began, including one that throws or fails a later charge. `peakBytes` measures guest storage. `requests` counts logical reservations, `retries` counts second attempts and `collections` counts cycles through the end of execution. With statistics or stress enabled, drop the completion and constant pool, verify the heap, collect without external roots and verify again. `liveAfterGC` counts remaining live cells after this extra cycle, which is excluded from `collections`. Ordinary runs emit no counters.

## Initial vertical slice

For 01, accept a sequence of expression statements separated by semicolons, with optional final semicolon. Allow decimal integers without leading zeros, whitespace, grouping, unary plus and minus, binary addition, subtraction and multiplication, and `console.log(expression)`. Recognize maximal operators so `1++2` never becomes `1 + +2`. Bind multiplication more tightly than left-associative addition and subtraction. Parse the entire script before printing anything. As of 02.03, recognize line and block comments, ECMAScript whitespace, all line terminators and an initial hashbang. External input must be valid UTF-8. Print decimal values without decoration. `console.log` appends LF and returns undefined.

As of 02.04 the scanner uses [ECMA-262 §12.7](https://262.ecma-international.org/17.0/#sec-names-and-keywords) with Unicode 18.0.0. Keep raw spans and compare decoded names without normalization. Both `\uXXXX` and `\u{...}` escapes work in `console.log`. An escaped unconditional reserved word in an identifier reference is a syntax error. A property name can use that spelling. Private fields and general property evaluation await implementation.

As of 02.05 the parser chooses a [lexical goal](https://262.ecma-international.org/17.0/#sec-ecmascript-language-lexical-grammar) at each token boundary. For example, an opening parenthesis allows a regular expression and a closing parenthesis in an arithmetic expression allows division. An unterminated regular expression at an operand position is a syntax error. The scanner can isolate template chunks, including the middle and tail when requested. Pattern validation and evaluation remain pending.

As of 02.06, scan [numeric literals](https://262.ecma-international.org/17.0/#sec-literals-numeric-literals) before conversion. Preserve the raw span, base, decimal point or exponent marker and legacy flag. The scanner accepts decimal fractions, exponents, prefixed integers and BigInts, with separators between digits. Non-strict scripts also allow legacy leading-zero forms. A digit 8 or 9 after the leading zero selects decimal interpretation. The directive check below enforces strict-mode restrictions.

As of 02.07, `--check` accepts [quoted strings](https://262.ecma-international.org/17.0/#sec-literals-string-literals), bare name references, and [templates](https://262.ecma-international.org/17.0/#sec-template-literal-lexical-components) with substitutions drawn from the current expression grammar. A bare identifier can be a tag. The original bytes remain available through the token span. Template raw values normalize source CRLF and CR to LF. Cooked values decode escapes once, preserving UTF-16 surrogates. An invalid escape leaves a tagged chunk without a cooked value and fails an untagged template. The parser recognizes an unescaped, standalone `"use strict"` or `'use strict'` in the [directive prologue](https://262.ecma-international.org/17.0/#sec-directive-prologues-and-the-use-strict-directive) and checks legacy literals, escapes and strict reserved identifiers throughout the script. Lowering rejects tagged templates and templates with substitutions before any VM effects.

`--check` parses [expressions](https://262.ecma-international.org/17.0/#sec-ecmascript-language-expressions) from member access through the comma operator. It accepts calls, construction, member tags, array holes, object data properties, computed keys, shorthand, methods, accessors and spread. A leading brace is reserved for a statement block. Parentheses allow an object literal there. A line break forbids a postfix update. Parenthesize a unary left operand of `**` and group expressions that mix `??` with `&&` or `||`.

The parser retains groups. For example, `(a?.b).c = 1` is valid and `a?.b.c = 1` is a syntax error. The core [assignment target rules](https://262.ecma-international.org/17.0/#sec-static-semantics-assignmenttargettype) reject writes to call results at parse time. The optional legacy web behavior that defers some errors to runtime is outside this profile. Strict scripts reject updates and assignments to `eval` or `arguments` and deletion of a bare name. `--check` accepts binding and assignment destructuring patterns in declarations, assignments, parameters, arrows, `catch`, and `for…of`/`for…in`; declarations and assignment expressions execute in the shell while parameter, `catch`, and loop pattern execution await the second 05.08 slice. Async functions and generators await later grammar work. Unsupported expressions prevent the VM from starting.

As of 02.09, the shell applies [automatic semicolon insertion](https://262.ecma-international.org/17.0/#sec-automatic-semicolon-insertion) after complete statements. Continuations such as `+2`, calls and computed access stay part of the preceding expression across newlines. A line break after `return` ends the return statement. After `throw` it is a syntax error. Empty statements and both separators in a classic `for` header require actual semicolons. A completed `do…while` can end before another statement on the same line.

`--check` handles [statements and declarations](https://262.ecma-international.org/17.0/#sec-ecmascript-language-statements-and-declarations) in scripts. These include blocks, simple `var`, `let` and `const` bindings, `if`, `switch`, loops including `for…in` and `for…of`, labels, jumps, `try`, `throw`, `debugger` and non-strict `with`. Ordinary function declarations and [function expressions](../tests/cli/functions.py) accept names with optional default initializers. A declaration needs a name. The name in `const f = function inner() { return inner }` is private to the function. Parameters and local declarations can shadow it. Each body has its own directive prologue and inherits strictness. Jumps cannot cross a function boundary. The parser checks duplicate lexical bindings and conflicts with parameters and `var`, even in unreachable code. The core profile excludes optional web extensions such as initializers on `for…in` declarations and redeclaring a catch parameter with `var`. Pattern conversion, async functions and generators remain pending.

[Parameter defaults](../tests/cli/parameters.py) accept assignment expressions, including nested functions and parenthesized comma expressions. A [rest parameter](../tests/cli/rest.py) must be last, with no initializer or trailing comma. A list containing a default or rest parameter requires distinct parameter names and forbids a local `"use strict"` directive. Inherited strictness still applies. An escaped or parenthesized string does not count as a directive.

A function expression can occur inside an argument, initializer or template substitution. Its closing brace resumes the caller’s lexical goal. For example, `let f = function(){} / 2` parses the slash as division. On entry to the body, add the surrounding expression nesting to the active statement depth. This bounds recursive transitions between the two grammars.

As of 04.02 the interpreter executes empty statements, expressions, declarations of simple names and straight-line blocks. `-p` prints the last nonempty statement completion, or `undefined` if there was none. The comma operator discards the left value. Assignments return the stored expression value. For compound arithmetic and bitwise assignments, read the target once before evaluating the right side. Prefix updates return the new numeric value and postfix updates return the previous numeric value.

A script starts with fresh [binding records](engine.md#binding-layouts-and-active-records). The shell supplies `undefined`, `NaN` and `Infinity`. A top-level lexical declaration of any of these names passes `--check` but fails script instantiation with `SyntaxError`. Inner blocks may shadow them. A non-strict assignment to a read-only global returns its right side without changing the global. Strict writes throw `TypeError`. The writable `globalThis` name initially holds the script’s global object. The host supplies a writable, configurable `console` binding. As with `Object` and `Function`, the binding and the corresponding property on `globalThis` still use separate storage until 05.06.

Reading an undeclared name throws `ReferenceError` except for a direct `typeof` query, which returns `"undefined"`. Parentheses preserve the reference. A comma discards it, so `typeof (0, missing)` throws. A non-strict simple assignment creates its implicit global only after evaluating the right side. A strict assignment to a missing name throws at that point. Reading or writing an uninitialized lexical binding always throws `ReferenceError`, including through `typeof`. Reassigning a constant throws `TypeError` at the write.

As of 04.03 the [shell](../tests/cli/branches.py) evaluates `&&`, `||`, `??` and `?:`. The logical operators preserve the selected operand, including the sign of zero. `&&` skips its right side for a falsy left value and `||` skips it for a truthy one. `??` takes the right side only for `null` or `undefined`. Group expressions mixing `??` with `&&` or `||`. A conditional evaluates its test once and runs exactly one arm.

For `&&=`, `||=` and `??=`, read the name once. If its value wins, return it immediately. Otherwise evaluate the right operand and perform a normal assignment. A missing or uninitialized name fails at the read. A constant throws only on a write. Parsing, name resolution and literal conversion still cover both sides. A skipped arm can consume compilation resources or expose a syntax error or unsupported feature. Its instructions consume no execution budget and perform no effects.

As of 04.04 the [interpreter](../tests/cli/control.py) runs `if` and `else`, `while`, `do…while`, traditional `for`, `switch`, labels, `break` and `continue`. A `for` continue runs the update before the next test. A `do…while` continue runs its test. A labelled jump exits every intervening block, including the shared scope of a switch. Each new block entry starts with fresh lexical slots. The work limit bounds even a loop with an empty body.

An empty block, label or declaration can leave a previous completion intact. A conditional, loop, switch or `with` statement starts with `undefined`. For example, `1; {}` returns 1, `1; if (false) 2` returns `undefined` and `while (true) { 7; break }` returns 7. The loop initializer, test and update do not become its result.

A switch evaluates its discriminant once before entering the clause scope. It tests cases in order with strict equality, including those after a middle default. A match stops further tests. If there is no match, execution starts at default when present. Bodies fall through to the next body without retesting. A declaration in a skipped clause can still hide an outer name and leave its own slot uninitialized.

[Script and call receivers](../tests/cli/receivers.py) have separate rules. The top-level `this` is always the global object. The shell displays it as `[globalThis]`. Reassigning `globalThis` or shadowing it with a lexical declaration leaves the receiver unchanged. A plain call to an ordinary function gets `undefined` for `this` in a strict function and the global object otherwise. The callee's strictness determines this choice.

[Ordinary objects](../tests/cli/members.py) support data properties through dot and bracket notation. `Object()` and `new Object()` create a fresh object with `Object.prototype` as its prototype. A nullish argument also creates a new object. Passing an object returns it unchanged. Numbers, Booleans, BigInts, Strings and Symbols get fresh [wrappers](engine.md#primitive-boxing). The shell prints ordinary objects as `[Object]`. A [top-level `var x`](#script-declarations-on-the-global-object) in the shell is accessible as `this.x`. The [Reflect binding](#prototype-reads-and-creation) shares its property with the global receiver.

[Object literals](engine.md#object-literals) create fresh ordinary objects even when `Object` is shadowed. Names can be identifiers, quoted strings, numbers, BigInts or computed keys. Shorthand reads the current binding. A colon definition of `__proto__` can select an ordinary object, an array, an arguments object, a function or null as prototype. A saved error in this position gives `Unsupported`. [Methods and accessors](engine.md#object-literals) use the receiver of the call, read or assignment. A setter's return value is ignored. A throwing getter or setter propagates its exception. Inferred function names and `super` are pending.

[Object spread](engine.md#object-spread) evaluates its source once. It copies own enumerable properties in key order, invoking getters with that source as the receiver. A throwing getter interrupts the literal. Later spreads and definitions can replace earlier properties. A copied `__proto__` creates a data property. String indices, present array entries, enumerable array names and Symbols, and mapped arguments participate.

[Wrapper methods](../tests/cli/boxing.py) return the stored primitive from `valueOf()` and its string representation from `toString()`. Borrowing a method across different kinds raises TypeError. Number and BigInt accept an optional radix from 2 through 36. Use `.constructor` on the primitive or its wrapper for explicit conversions. Number, Boolean and String accept `new`. The global names `Number`, `Boolean`, `BigInt` and `String` follow in milestone 06.

[`Symbol`](engine.md#symbols-and-private-names) is available as a global function. It rejects construction. `Symbol.for` converts the key to a string. `Symbol.keyFor` requires a Symbol primitive and skips conversion. The `description` getter distinguishes `Symbol()` from `Symbol("")`. A Symbol used as a property key stays distinct from its displayed text. The 13 well-known keys have fixed properties on `Symbol`. Protocols such as iteration still require separate implementation.

[Object tags](engine.md#object-tags) come from `Object.prototype.toString`. An own or inherited string at `Symbol.toStringTag` supplies the label, including an empty string. The method ignores other values and propagates exceptions from getters. BigInt and Symbol inherit configurable tags from their prototypes. After deleting either tag, a wrapper without another inherited tag gives `"[object Object]"`. A wrapper's own kind-specific `toString` method still formats its primitive.

A [String wrapper](engine.md#string-exotic-objects) has a fixed `length`. Each in-range index exposes one UTF-16 unit. Writes to those indices or `length` have no effect in non-strict code, and deletion returns false. Both operations throw TypeError in strict code. Adding an out-of-range index leaves the length unchanged. `Object("ab")[-0]` reads `"a"` because the key becomes `"0"`. The string key `"-0"` names a separate property.

[Ordinary conversion](engine.md#ordinary-object-conversion) runs during arithmetic, updates, relational comparisons and loose equality with a non-nullish primitive. The VM looks up `Symbol.toPrimitive` first. For a computed property key, it passes the string hint and preserves a returned Symbol. Without a hook, key conversion tries `toString` before `valueOf`. A simple write converts the key after the right-hand side, while a compound write saves the key on its initial read. The default `valueOf` returns the object itself and the default `toString` returns `"[object Object]"` for ordinary objects. Shell display bypasses both methods.

Calling an ordinary function with `a.x()`, `a[i]()` or `(a[i])()` supplies `a` as the receiver. For an object, `this` refers to that object throughout parameter initialization and the body. The base and key are evaluated once. The selected function and its receiver survive argument expressions that replace the property or reassign `a`. In `(0,a[i])()`, the comma yields the function value, so the call is plain. The same rule applies to a conditional or assignment result.

For a [primitive receiver](engine.md#primitive-receivers), a strict function gets the primitive itself. A non-strict function gets one fresh wrapper shared by its defaults, body and captured arrows. The same rules apply to inherited accessors. A setter can save the assigned value elsewhere. A direct data write such as `false.x=1` leaves the primitive unchanged and throws TypeError in strict code. Deleting an inherited property returns true and leaves the prototype alone. String indices and length have the same deletion rules as on an explicit wrapper. The right operand of `in` must be an object.

An [optional chain](../tests/cli/optional.py) checks for `null` or `undefined` before evaluating a key or arguments. In `a?.b.c`, a nullish `a` skips both properties. A nullish `b` on a present object still causes a TypeError at `.c`. Use `a?.b?.c` for both checks. Parentheses end the chain, so `(a?.b).c` always attempts the last access. Deleting a skipped property returns true. An unbound base in `missing?.x` throws ReferenceError before the check.

In `(a?.m)(f())`, the call keeps `a` as the receiver when present. If `a` is nullish, the call still evaluates `f()` and then fails. In `a?.m?.(f())`, either nullish check can skip `f()`. A present, non-callable value such as zero still causes a TypeError after argument evaluation. The optional call `eval?.(source)` is indirect.

[Arrow functions](../tests/cli/arrows.py) accept a single bare name or a parenthesized list, including an empty list, defaults and a final rest parameter. Names must be unique even in non-strict code. A line break before `=>` is a syntax error. A block gets its own label and loop context. A `"use strict"` directive in a body with defaults or rest is a syntax error. An expression body returns the expression's value. To return the result of a comma expression, group it in parentheses.

An arrow has its own parameters and locals. Its `this` comes from the surrounding ordinary function or script, even when the arrow runs later through a different index. An arrow creates no `arguments` object. Lookup follows the enclosing scopes, including any local binding called `arguments`. For example, `function make(x){return ()=>arguments[0]=++x} make(4)()` gives 5. At script level, `(()=>typeof arguments)()` gives `"undefined"` unless the script supplies the name.

As of 04.05, [ordinary calls](../tests/cli/functions.py) evaluate the callee and each argument in order. Reading an unbound callee throws before any argument runs. Calling a number throws `TypeError` at the opening parenthesis after evaluating all arguments. A missing argument supplies `undefined`. Extra arguments still have effects. In non-strict code a repeated parameter takes its last position, even when missing. The last function declaration of a name wins over a parameter or plain `var`. The shell rejects a function declaration replacing `undefined`, `NaN` or `Infinity` with `TypeError` at the name. See [GlobalDeclarationInstantiation](https://262.ecma-international.org/17.0/#sec-globaldeclarationinstantiation).

Function declarations are available on body or block entry. An expression creates a new closure each time it runs. The closure sees its defining bindings after return, through intervening calls and in sibling closures. A classic `for (let …)` copies the captured bindings before the first test and before the update, including on continue. A `var` stays shared. Block functions follow lexical scoping without the optional legacy web additions. A bare `return` or fallthrough returns `undefined`. The [Hanoi demo](../examples/hanoi.js) exercises both recursive calls and a callback with private state.

A call evaluates every argument before entering the function. The callee binds parameters in order. For each argument whose value is `undefined`, it evaluates that parameter's default if present. Values such as `null`, `false` and zero skip the default. A read or write of a later parameter during initialization raises `ReferenceError`. The same applies to self-reference. A closure can refer to a later parameter and read it after initialization.

The body’s declarations are invisible to the defaults. In `let x=7; function f(a=x){var x=1; return a} f()`, the result is 7. In `function f(x=2,read=function(){return x}){var x=5; return read()} f()`, it is 2. The body has its own `var x`. If the body only assigns `x=5`, the closure sees that change and returns 5.

[Array literals](engine.md#array-literals) create a fresh array before evaluating the elements in source order. Elisions add to the length without creating properties. A trailing comma after an expression adds nothing. For `let a = [,undefined,]`, both reads yield undefined and the length is two. Only `1 in a` is true. A throw interrupts the literal before later initializers or the enclosing assignment can run. The [route example](../examples/routes.js) uses holes and zero fares for different kinds of connections.

[Array](engine.md#array-constructor-and-prototype) works as a function and with `new`. No arguments produce an empty array. One Number sets the length without creating entries. A single non-Number becomes the only element, without conversion. Multiple arguments become consecutive elements. Literal and rest arrays use the same prototype even if a script replaces the global `Array` binding.

[Array.isArray](engine.md#arrays-as-prototypes) accepts an array literal, a rest array, the result of the Array constructor or `Array.prototype`. It returns false with no argument or for other values, including an arguments object and an ordinary object that inherits from an array. It never reads `Symbol.toStringTag`.

[Array iterators](engine.md#array-iterators) support `values()`, `keys()`, `entries()` and `[Symbol.iterator]()`. Each call starts a new cursor. Call its `next()` for a `{value, done}` result. The iterator's own `[Symbol.iterator]()` call returns that same iterator. A detached `next` or a receiver that merely inherits from an iterator throws `TypeError`. An ordinary array-like object can borrow a method, for example `({length: 1, 0: 42, read: [].values}).read().next().value`. `Iterator` helpers remain pending.

[Array spread](engine.md#array-spread) consumes arrays, strings, iterators, arguments objects and user-defined synchronous iterables. A hole in the source can yield an inherited value or `undefined`. Each yield creates an own element. An elision outside the spread still creates a hole. The iterator method runs with the original source as receiver. Its result and each `next()` result must be objects. An exception stops the literal before subsequent initializers or assignment.

[Spread arguments](engine.md#spread-arguments) apply the same iterator protocol to calls (`f(a, ...xs)`), method calls (`o.m(...xs)`), optional calls (`f?.(...xs)`, `o?.m(...xs)`, `o.m?.(...xs)`) and construction (`new F(...xs)`). The callee and receiver evaluate before the argument list; an optional short-circuit skips every argument and spread expression. All arguments and iterators complete before checking callability or constructibility. Direct `eval(...args)` follows [ECMA-262 13.3.6.1](https://262.ecma-international.org/17.0/#sec-function-calls-runtime-semantics-evaluation), taking the first expanded argument in the caller's environment while `eval?.(...args)` and `(0, eval)(...args)` remain indirect. Strict tail calls in `return f(...xs)` and `return o.m(...xs)` reuse the active frame.

[`for…of` loops](engine.md#for-of-loops-and-iteratorclose) iterate over arrays, strings, `arguments` and user-defined synchronous iterables with `var`, `let`, `const`, identifier or member left-hand sides. For lexical `let` and `const` bindings, the right-hand side executes in a temporal dead zone for the loop variable and each iteration receives a fresh binding. Non-lexical target expressions evaluate after each `next()` step and before assigning the yielded value. Normal exhaustion and errors from `next()`, `done` or `value` do not read `return`. Leaving the loop early by `break`, labelled `break`/`continue`, `return`, `throw`, or a failed left-hand-side evaluation or write invokes [IteratorClose](https://262.ecma-international.org/17.0/#sec-iteratorclose) with the iterator as receiver: an incoming `throw` takes precedence over any error or non-object result from `return()`, while a `break`, `continue` or `return` exit throws `TypeError` on a non-callable `return` or non-object `return()` result.

[`for…in` loops](engine.md#for-in-loops-and-enumerateobjectproperties) enumerate own and inherited enumerable string property keys using [EnumerateObjectProperties](https://262.ecma-international.org/17.0/#sec-enumerate-object-properties) with `var`, `let`, `const`, identifier or member left-hand sides. `null` and `undefined` complete silently with zero iterations and without evaluating a non-lexical target; other primitives box to their wrapper objects (so strings enumerate UTF-16 code-unit indices). Symbol keys and non-enumerable properties are skipped, and an own non-enumerable property shadows any inherited property of the same name. Each key is rechecked against the current object before it is yielded, so deleting a not-yet-visited own or inherited key skips it, flipping a key to enumerable reveals it if it was already in the current object's snapshot, and replacing an object's prototype mid-loop follows the new prototype when moving up the chain. Lexical `let` and `const` declarations use a temporal dead zone for the right-hand side and fresh per-iteration bindings. Because `for…in` has no `IteratorClose`, strict tail calls inside a `for…in` body reuse the caller's stack frame.

[Strings](engine.md#string-iterators) use the same iterator protocol. For `[..."🌍"]` the default iterator yields one string of length two. An isolated surrogate survives as one unit. The iterator captures its text when called, so a later change to the binding or conversion method cannot change the remaining values. Replacing or deleting the method affects new spreads.

The rest parameter gets a fresh array of the remaining actual values, including explicit `undefined` entries. If no values remain, its length is zero. A default can create a closure that reads the array later. Reading the rest binding before its turn throws `ReferenceError`.

The [median example](../examples/median.js) uses indexed reads and writes. Arrays support `length` and indices 0 through 4,294,967,294, including canonical decimal string keys. An index missing from the array and its prototype chain reads as `undefined`. Writing past the end raises the length to the index plus one. Shortening the length removes higher entries in descending index order until a non-configurable entry stops it. Invalid numeric lengths throw `RangeError`. Display uses `[Array]` and `typeof` returns `"object"`. Resolve a member's base when execution reaches it. A skipped key such as `missing.x` in `null?.[missing.x]` performs no lookup. Reading or writing through `null` or `undefined` throws `TypeError`. A computed key expression runs first. Plain assignment also evaluates its right side before the failed write. A call or compound assignment fails at the read, before its arguments or right side run.

[Array properties](engine.md#array-properties) include ordinary strings and Symbols. Numeric `-0` selects index 0. The strings `"-0"`, `"01"` and `"4294967295"` are ordinary names. Creating them leaves the length unchanged. Changing the length preserves them. A hole can expose a property on the [current prototype chain](#prototype-changes). The default chain visits `Array.prototype`, then `Object.prototype`. Methods and inherited accessors receive the array. The shell recognizes pending `Array.prototype` members for `in`. Reading one without an override along that chain reports `Unsupported` until the built-in methods are installed.

Read [array descriptors](engine.md#array-descriptors) with [`Object.getOwnPropertyDescriptor`](#own-property-descriptors). A read-only length blocks growth and direct length writes. An extensible array can still fill a hole below that length. A non-extensible array can still update an existing writable element. Strict assignment throws `TypeError` on a refused write. Use [`Object.preventExtensions`](#object-integrity) to prevent new entries. The [native fixture](../tests/unit/array_descriptors.npk) exercises the same restriction directly.

An array with writable length converts an ordinary object assigned to `length` [twice](engine.md#array-length-conversion). Each conversion tries `valueOf` before `toString`. The first result becomes an unsigned 32-bit integer and the second becomes a Number. They must compare equal, counting both signs of zero as equal. A mismatch throws `RangeError`. A BigInt result throws `TypeError`. On failure, any effects of the conversion methods remain visible. A successful assignment expression returns the original object.

An ordinary function's [`arguments` object](../tests/cli/arguments.py) contains one entry for every supplied argument. `arguments.length` starts at the supplied count. Assigning it any value leaves the entries intact. Assigning an index leaves the length intact. The shell displays `[Arguments]`. [Named and Symbol properties](engine.md#arguments-properties) support assignment, deletion, inheritance and object spread. An arguments object inherits from `Object.prototype`. Deleting and recreating `length` makes it enumerable.

An [arguments iterator](engine.md#arguments-iterator) starts with the original `Array.prototype.values` function even after you replace either public Array method. The own `Symbol.iterator` property is writable, configurable and non-enumerable. Assignment replaces its value and preserves those attributes. After deletion, array spread can use an inherited method or throw `TypeError` if no callable method is available. Recreating the property by ordinary assignment makes it enumerable, so object spread copies it too.

[`arguments.callee`](engine.md#arguments-callee) starts as a hidden own property. In a non-strict function with a simple parameter list it holds the function being invoked. You can overwrite or delete it. Recreating it by ordinary assignment makes it enumerable. In a strict function or one with defaults or rest parameters, a read or write throws `TypeError`. Testing presence and attempting deletion do not invoke the getter. Deletion fails, which throws in strict code.

A non-strict function with a simple signature shares the binding of each supplied parameter with its corresponding entry. For a repeated name only its last declaration can share. In `function f(x,x){x=9;return arguments[0]} f(1)` the result is 1. With two actuals the write updates `arguments[1]`. Shared entries stay linked through closures after the call returns. Strict functions and functions with defaults or rest have independent entries. Their values are copied before the first default runs. Writing `arguments[1]` during the first default leaves the next parameter's incoming value unchanged.

The [internal descriptor operations](engine.md#arguments-descriptors) preserve the link on writable data changes. Making an entry read-only, replacing it with an accessor or deleting it breaks the link permanently. A rejected change leaves the link intact. The [native tests](../tests/unit/argument_descriptors.npk) and [JavaScript definitions](#defining-a-property) exercise the same indexed operations.

Functions are truthy. `typeof` reports `"function"` and equality between two functions compares identity. Display uses `[Function]`. A function can supply custom conversion methods. Falling back to the built-in `Function.prototype.toString` reports `Unsupported`. Calls share heap and work budgets. Attempting a 257th active call or exceeding 1,048,576 live operand and reference slots reports `LimitError` and exits 6. These bounds apply to active frames after tail call replacement.

[Guest functions](engine.md#guest-function-properties) support assignment, update, presence tests, deletion and object spread. They initially inherit from `Function.prototype`. An inherited method or accessor receives the original base. A function can supply its own `Symbol.iterator`, `Symbol.toStringTag` or `Symbol.toPrimitive`. The [function length](engine.md#function-length) counts formal positions before the first default or rest parameter. It is initially read-only, configurable and non-enumerable. Deleting it exposes the current inherited value. The [function name](engine.md#function-names) starts with the same attributes. Named expressions retain their explicit identifier. An anonymous definition can take its name from the surrounding binding, assignment, default or property. Otherwise its name is empty. Functions produced by `Function` start with `"anonymous"`.

Each ordinary guest function starts with a writable, non-enumerable, non-configurable [`prototype`](engine.md#constructor-prototypes). Its initial value inherits from `Object.prototype` and has a writable, configurable, non-enumerable `constructor` pointing to the function. Replacing either property leaves the other unchanged. Arrows, methods and accessors start without this own property. Assigning one to any of them leaves `new` throwing `TypeError`.

### Function.prototype.call

[`fn.call(receiver, arg1, arg2)`](engine.md#functionprototypecall) evaluates all supplied arguments before checking whether `fn` is callable. The first argument supplies the receiver and defaults to `undefined`. Only the remaining arguments count toward the target’s `arguments.length`.

A strict ordinary function sees the exact receiver. A non-strict function substitutes the realm’s global object for `null` or `undefined` and boxes other primitives once. Arrows keep their lexical receiver. Built-ins perform their own checks, so `Object.prototype.toString.call(null)` returns `"[object Null]"`. Calling `eval` this way is always indirect.

The method has name `"call"` and length 1. It is writable, configurable and non-enumerable. Constructing it, detaching it and calling it as a plain function, or using a non-callable target throws `TypeError`.

### Function.prototype.apply

[`fn.apply(receiver, list)`](engine.md#functionprototypeapply) uses the same receiver rules as `call`. The engine evaluates all arguments, including any extras, then checks whether `fn` is callable. A bad target throws `TypeError` before any property access on the list.

Omitting the list or passing `null` or `undefined` supplies zero arguments. Any other primitive throws `TypeError`. For an object, read `length` once and convert it with `ToLength`. For example, `"2.9"` supplies two arguments. Look up each index from zero in order. A hole may find an inherited property. An absent property supplies `undefined`. A getter can change later values, even when it also changes `length`. A throw stops the reads and prevents the call. The iterator is never consulted.

The method has name `"apply"` and length 2. The property is writable, configurable and non-enumerable. Construction throws `TypeError`. Forwarded `eval` runs indirectly. A list too large for the remaining [VM stack](#resource-limits) fails with `LimitError` before the first index lookup.

### Function.prototype.bind

[`fn.bind(receiver, arg1, arg2)`](engine.md#functionprototypebind) creates a fresh function that saves the receiver and leading arguments. Supply the arguments individually. Subsequent calls append their arguments to the prefix. Rebinding adds another prefix after the first. The first receiver wins, even for a call through `call` or `apply`. Sloppy functions box a primitive receiver anew on each invocation. Arrows retain their lexical receiver. Calling bound `eval` is indirect.

The method has name `"bind"` and length 1. Its property is writable, configurable and non-enumerable. A non-callable target and `new Function.prototype.bind` throw `TypeError`. The returned function has configurable, read-only, non-enumerable `length` and `name` properties. For example, binding one argument of `function add(a,b){}` gives length 1 and name `"bound add"`.

A bound function starts without an own `prototype` property. Construction with `new` requires a constructible target and uses its current prototype. The target sees the new receiver and itself as `new.target`, even after repeated binding. [`Reflect.construct`](#reflect-calls-and-construction) can supply a separate new target. An explicit object result still replaces that receiver. Default `instanceof` delegates to the target, including a custom `Symbol.hasInstance` hook. Assigning `prototype` to the bound function leaves ordinary `new` and default `instanceof` unchanged.

### Object queries

[`Object.is(a,b)`](engine.md#object-queries) uses SameValue. It compares objects and Symbols by identity, strings by UTF-16 content and BigInts by value. `Object.is(NaN,NaN)` is true and `Object.is(0,-0)` is false. Missing arguments supply `undefined`.

`Object.hasOwn(value,key)` and `Object.prototype.hasOwnProperty.call(value,key)` test for an own property. `Object.prototype.propertyIsEnumerable.call(value,key)` also requires it to be enumerable. An array hole is absent. An explicit `undefined` element is present and enumerable. Neither a data value nor a getter result is needed. The static method rejects a null or undefined value before converting the key. Both prototype methods convert the key first, so a key that throws can determine the error.

`Object.prototype.isPrototypeOf.call(parent,item)` returns false for a primitive item before examining the parent. For an object it searches the chain starting at the immediate prototype. The parent must be coercible to an object. The search ignores `Symbol.hasInstance`.

Both static methods have length 2 and each prototype method has length 1. All five are writable, configurable, non-enumerable and reject construction.

### Prototype reads and creation

[`Object.getPrototypeOf(value)`](engine.md#prototype-reads-and-creation) returns the immediate prototype. It boxes primitive inputs, except `null` and `undefined` which throw `TypeError`. `Reflect.getPrototypeOf(value)` throws `TypeError` for every primitive. Both methods have length 1. They read the current parent and leave guest `constructor` and `__proto__` properties alone.

`Object.create(parent)` makes an ordinary object, including when the parent is an array or a function. The parent must be an object or `null`. This method has length 2. Omit the second argument, supply `undefined` or provide a [descriptor collection](#defining-multiple-properties). All three methods are writable, configurable, non-enumerable and reject construction.

`Reflect` exposes [`apply` and `construct`](#reflect-calls-and-construction), [`isExtensible` and `preventExtensions`](#object-integrity), [`ownKeys`](#enumeration-and-assignment), [`get`, `set`, `has` and `deleteProperty`](#reflect-property-access), `getPrototypeOf`, `setPrototypeOf`, `getOwnPropertyDescriptor`, `defineProperty` and the configurable, read-only `Symbol.toStringTag` value `"Reflect"`. Its global property is writable, non-enumerable and configurable. Deletion and assignment through the identifier or the global object update the same property. A lexical binding can shadow it. Saving the namespace or method preserves its identity after replacement.

### Prototype changes

[`Object.setPrototypeOf(target, parent)`](engine.md#prototype-changes) rejects a nullish target. After checking that the new parent is an object or `null`, it returns other primitive targets unchanged. For an object it returns the target on success and throws `TypeError` if the operation is refused. `Reflect.setPrototypeOf(target, parent)` requires an object target, validates the parent and returns `true` or `false`. Both methods have length 2. Both are writable, configurable and non-enumerable, and reject construction.

Setting the existing parent again succeeds. Creating a cycle or changing the parent of `Object.prototype` fails without modifying the target. An explicit `null` ends lookup. Changes affect inherited reads, writes, `in`, `instanceof`, `isPrototypeOf` and conversion. Own properties and the underlying object kind survive. For example, an array can lose access to the default iterator while `Array.isArray` still returns `true`. A bound function keeps the parent selected when it was created.

An inherited accessor receives the original object. If it changes the chain, subsequent lookups use the new links. This also applies to a deleted global `Reflect` property supplied by the global object's new parent. A guest `__proto__` property does not intercept either method. Using a caught engine error as the target or new parent currently reports `Unsupported`. These errors still lack ordinary property storage. See [05.12](steps/05-objects.md).

### Own property descriptors

[`Object.getOwnPropertyDescriptor(value, key)`](engine.md#own-property-descriptors) boxes a primitive value except `null` or `undefined`. `Reflect.getOwnPropertyDescriptor(value, key)` requires an object. Both throw `TypeError` on an invalid target before converting the key. A key can be a Symbol or convert to a string or Symbol. If that conversion changes the target, inspection sees the changed property.

A missing own property returns `undefined`, including a hole with an inherited value. Each successful read produces a fresh ordinary object. Data properties have `value` and `writable` fields. Accessors have `get` and `set` fields, with `undefined` for an absent endpoint. Both forms include `enumerable` and `configurable`. All four fields are writable, enumerable and configurable. Reading a descriptor leaves getters idle. It copies a reference for an object value, so the snapshot and the source can still refer to the same object.

Both methods have length 2. They are writable, configurable, non-enumerable and reject construction. Inspection works on String indices, array length, mapped arguments and function metadata. It reports `Unsupported` for caught engine errors and guarded intrinsics such as `Array.prototype.map`. The global object exposes only the properties currently installed on it. These now include ordinary script `var` and function declarations in the shell.

### Bulk property descriptors

[`Object.getOwnPropertyDescriptors(value)`](engine.md#bulk-property-descriptors) boxes a primitive once and throws `TypeError` for a missing, null or undefined target. It returns an ordinary object with a fresh descriptor for each own property. Hidden properties and Symbols appear alongside enumerable strings. An inherited entry at a hole contributes nothing. No getter on the source runs. The outer fields are writable, enumerable and configurable even for a read-only or hidden source property. An own `"__proto__"` becomes an ordinary field.

The method has length 1, is writable and configurable, is non-enumerable and rejects construction. A saved function still works after replacement or deletion. As with single-property inspection, the global object and built-ins expose only implemented properties. Bulk reads of `Array.prototype` and `Function.prototype` report `Unsupported` because some of their known properties lack descriptors. Caught engine errors also remain unsupported.

### Defining a property

[`Object.defineProperty(target, key, descriptor)`](engine.md#defining-a-property) returns the target on success and throws `TypeError` when a property change is refused. `Reflect.defineProperty` returns true or false. Both methods have length 3, are writable, configurable and non-enumerable, and reject construction. Both require an object target, convert the key once, then require an object descriptor. An exception during conversion or a descriptor read propagates through either method.

A descriptor can inherit its fields. The engine looks for `enumerable`, `configurable`, `value`, `writable`, `get` and `set` in order. Each getter can change which fields the next lookup finds. Flags use boolean conversion. A getter or setter must be callable or undefined. Combining an accessor field with `value` or `writable` throws even if either field is explicitly undefined. Omitted fields preserve existing attributes on a compatible update. For new properties, omitted flags default to false and omitted values or accessor endpoints default to undefined.

Defining an own property bypasses inherited setters. It can update a mapped argument, change a function’s name or install an indexed getter. Defining an array length converts an object value twice. An invalid length throws `RangeError` even through Reflect. If a non-configurable index blocks a shrink, higher configurable entries may already be gone. The length stops just past the blocking index and a requested read-only length takes effect.

The shell reports `Unsupported` for unimplemented intrinsic descriptors or when a caught engine error object serves as the target or descriptor.

### Defining multiple properties

[`Object.defineProperties(target, properties)`](engine.md#defining-multiple-properties) requires an object target and returns it on success. The method has length 2, is writable, configurable and non-enumerable, and rejects construction. `Object.create(parent, properties)` uses the same operation on a fresh object unless `properties` is undefined. For `Object.defineProperties`, a missing, undefined or null collection throws `TypeError`. Other primitives are boxed. A nonempty string therefore supplies a character as a descriptor and fails the descriptor object check.

Both methods snapshot the collection’s own string and Symbol keys, then check each key’s current enumerability. A getter can hide, reveal, remove or replace a later property. A newly added key is ignored. Each value goes through [descriptor conversion](#defining-a-property) as soon as it is read, including inherited fields on that descriptor.

If a read or conversion throws, none of the queued definitions run. Once every descriptor has been collected, the definitions run in key order. A rejected change throws `TypeError` and keeps earlier writes. Converting an array length to a number happens during this second phase. Changes made by guest getters or conversion methods survive either kind of failure.

### Reflect property access

[`Reflect.get(target, key, receiver)` and `Reflect.set(target, key, value, receiver)`](engine.md#reflect-property-access) start lookup on `target`. An omitted receiver defaults to the target. A supplied receiver becomes `this` for an accessor, even when it is a primitive, `null` or `undefined`. Ordinary function receiver conversion still applies to a non-strict accessor.

Reading a data property returns its value. A missing property or getter yields `undefined`. Writing through a setter returns `true` after a normal return, whatever the setter returned. Writing through writable data or a missing property updates or creates data on the receiver. A primitive receiver, an own accessor on that receiver or a read-only property can prevent this data write. A missing setter also rejects the write. These refusals return `false` even for a strict caller.

`Reflect.has(target, key)` includes inherited properties. `Reflect.deleteProperty(target, key)` only attempts deletion on the target itself. It returns `true` for an absent own property and `false` for a non-configurable one. Neither method invokes the property's getter.

All four methods evaluate arguments before rejecting a non-object target with `TypeError`. Then they convert the key once with the string hint. Conversion and accessor exceptions propagate. An invalid array length can throw `RangeError` and a blocked shrink can remove higher indices before returning `false`. The methods are writable, non-enumerable and configurable. None accepts construction. Their lengths are 2 except for `set`, whose length is 3.

### Enumeration and assignment

[Enumeration](engine.md#enumeration-and-assignment) returns a fresh array. Array index keys appear first in increasing numeric order, then other strings in creation order, then Symbols in creation order. Deleting and recreating a string or Symbol puts it last in its group. Replacing its value leaves the position unchanged.

| Method | Own properties selected | Result elements |
| --- | --- | --- |
| `Reflect.ownKeys` | All | Strings and Symbols |
| `Object.getOwnPropertyNames` | All strings | Strings |
| `Object.getOwnPropertySymbols` | All Symbols | Symbols |
| `Object.keys` | Enumerable strings | Strings |
| `Object.values` | Enumerable strings | Values |
| `Object.entries` | Enumerable strings | Fresh `[key, value]` arrays |

`Reflect.ownKeys` requires an object. The Object methods box primitive inputs and reject `null` and `undefined` with `TypeError`. For example, `Object.keys("ab")` returns `["0", "1"]`. The string's non-enumerable `length` also appears in `Object.getOwnPropertyNames`. Sparse arrays contribute present indices only. Exact key lists for `Array.prototype` report `Unsupported` while some intrinsic descriptors are unavailable. Other built-ins and the global object expose the implemented surface. The Function prototype includes the reserved names `arguments`, `caller` and `toString`, whose descriptors remain guarded.

Only `values` and `entries` read property values. They snapshot the keys once, then recheck whether each property is still own and enumerable. A getter can hide, reveal, delete or replace a later property. Newly added keys outside the original snapshot do not appear.

`Object.assign(target, ...sources)` returns the target, boxing it first if necessary. It skips nullish sources and processes each remaining source in argument order. For each enumerable own string or Symbol key it reads the source and writes the target, including through inherited setters. A refused write throws `TypeError`. Earlier changes remain visible if any read or write throws. [Object spread](engine.md#object-spread) creates own data properties directly.

All seven methods are writable, configurable and non-enumerable. They reject construction. `assign` has length 2 and the other methods have length 1.

### Object prototype methods

[`Object.prototype.toLocaleString`](engine.md#object-prototype-methods) reads `this.toString` once and calls it without arguments. Its result can be any value. A strict override sees a primitive receiver unchanged. A missing or non-callable method, `null` or `undefined` raises `TypeError`. Array and Function stringification still have their own guards.

The shell supports these legacy Object prototype properties in strict and non-strict code.

| Property | Behavior |
| --- | --- |
| `__proto__` | Get the immediate prototype or attempt to set it to an object or `null`. A cycle or a prohibited change throws `TypeError`. Other proposed parents are ignored. |
| `__defineGetter__(key, fn)` and `__defineSetter__(key, fn)` | Define one half of an enumerable, configurable accessor and return `undefined`. A non-callable endpoint or rejected definition throws `TypeError`. |
| `__lookupGetter__(key)` and `__lookupSetter__(key)` | Return the requested function from the first matching descriptor on the chain. Return `undefined` for a data property, missing endpoint or absent property. No getter runs during the search. |

Both `__proto__` functions and all four helpers reject nullish receivers. A saved reference still works after deletion of the original property. Deleting the inherited `__proto__` accessor lets a subsequent assignment create a normal data property. A null-prototype object has no inherited accessor to begin with. `Object.assign` honors an inherited setter. A computed literal key such as `{["__proto__"]: value}` and object spread create own properties directly. Looking up a guarded intrinsic descriptor or resolving a `with` accessor reports `Unsupported`.

### Object integrity

The [integrity methods](engine.md#object-integrity) inspect or change an object's own properties. They leave its prototype and the contents of nested objects alone.

| Call | Effect on an object |
| --- | --- |
| `Object.isExtensible(o)` or `Reflect.isExtensible(o)` | Return whether `o` can acquire new own properties. |
| `Object.preventExtensions(o)` | Block new own properties and changes to the prototype link. Return `o`. |
| `Reflect.preventExtensions(o)` | Request the same change and return a boolean. Repeating it succeeds. |
| `Object.seal(o)` | Prevent extensions and make every own property non-configurable. Return `o`. |
| `Object.freeze(o)` | Seal the object and make each own data property read-only. Return `o`. |
| `Object.isSealed(o)` | Return true if extensions are blocked and no own property is configurable. |
| `Object.isFrozen(o)` | Require a sealed object with no writable own data properties. |

On primitives, including `null` and `undefined`, the three Object operations return the input unchanged. `Object.isExtensible` returns false and both `Object.isSealed` and `Object.isFrozen` return true. Both Reflect operations require an object and throw `TypeError` on primitives.

An inherited setter can still run on a non-extensible receiver. Sealing and freezing never call a getter and preserve accessor endpoints. An ordinary write to a frozen data property fails, even if the proposed value equals the current value. A sloppy assignment ignores that failure, a strict assignment throws `TypeError` and `Reflect.set` returns false. Redefining just the value with `Reflect.defineProperty` succeeds when `Object.is` considers the two values equal.

A sealed array can grow its writable `length`, but it cannot fill a hole. Shrinking stops at the highest protected index. Freezing also locks `length`, even on an empty array. In a non-strict function with a simple parameter list, sealing `arguments` preserves mapped parameters. Freezing snapshots their current values and disconnects the mappings.

`Array.prototype` and `Function.prototype` still have incomplete descriptors. Their extensibility can be queried and disabled. Sealing, freezing and testing their integrity once non-extensible report `Unsupported`. The same diagnostic applies to integrity operations on caught engine errors. Global object integrity operations cover all eleven built-in realm globals and every script or `eval`-created property on `globalThis`.

### Reflect calls and construction

[`Reflect.apply(target, receiver, list)`](engine.md#reflect-calls-and-construction) checks that `target` is callable, then collects the arguments using the same [array-like reads](#functionprototypeapply) as `Function.prototype.apply`. It ignores its own receiver. A forwarded `eval` call is indirect. A strict target sees the exact receiver, including `null` and primitive values.

`Reflect.construct(target, list, newTarget)` checks that both functions support construction before reading the list. Omitting `newTarget` selects `target`. Passing `undefined` explicitly throws `TypeError`. Both Reflect methods require an object for `list`, even for zero arguments. They read `length` once and each index in ascending order. They never ask for an iterator. A throw stops the operation at that point.

For an ordinary constructor, `target` supplies the body and `newTarget` supplies `new.target` and the receiver's prototype. The engine reads `newTarget.prototype` after the argument getters. A primitive prototype selects the original `Object.prototype`. Constructors such as Array and Function use their corresponding intrinsic fallback. Passing a different new target to Object creates a fresh instance even when the first argument is already an object.

A bound target prepends saved arguments and ignores its saved receiver. Each bound wrapper substitutes its own target only when it matches the current `newTarget`. A bound function supplied solely as `newTarget` can have an inherited or computed `prototype`. `Symbol` and the BigInt constructor can serve as new targets. Invoking either as the actual constructor throws `TypeError` after the list has been read.

The methods have lengths 3 and 2 respectively. Both are writable, configurable and non-enumerable on `Reflect`. Neither method is a constructor. Oversized argument lists and excessive call depth raise [resource errors](#resource-limits).

### Object.fromEntries and Object.groupBy

[`Object.fromEntries(items)`](https://262.ecma-international.org/17.0/#sec-object.fromentries) builds an ordinary object from a synchronous iterable. Each entry must be an object. The method reads its `0` and `1` properties in that order, then converts the first value to a property key. The entry itself needs no iterator. The last value for a key wins. A key such as `__proto__` becomes an own data property. Inherited setters do not run.

[`Object.groupBy(items, callback)`](https://262.ecma-international.org/17.0/#sec-object.groupby) rejects nullish input and checks that the callback is callable before looking up the iterator. Each call supplies `undefined` as the receiver and exactly two arguments, the current item and its zero-based index. Ordinary receiver substitution still applies to non-strict functions. The return value becomes a property key before the next step. Each group is a dense array in encounter order. Iterating a sparse array visits its holes. The result has a null prototype.

Both methods preserve Symbol keys and create writable, enumerable, configurable data properties. Their lengths are 1 and 2 respectively. The methods are writable, configurable and non-enumerable on `Object`. Neither supports construction.

An invalid entry, a failed entry read, a failed key conversion or an exception from a callback [closes the iterator](engine.md#objectfromentries-and-objectgroupby). Cleanup may have observable effects. If cleanup throws too, the first exception wins. Normal exhaustion and errors from `next`, `done` or `value` skip cleanup.

### Script declarations on the global object

The [shell tests](../tests/cli/script_properties.py) cover new names declared by `var` and function declarations at script level. The properties exist before the first statement runs. For example, `this.f(); function f(){return 42}` returns `42`. A `var` declaration inside a block also contributes a global name even when the block never runs. Repeated declarations share one property. The last function declaration wins. Its property appears in declaration order among the winning functions, followed by the remaining variable names.

Each property starts writable and enumerable and cannot be deleted or converted to an accessor. A descriptor change can make the value read-only. After `Object.freeze(this)` a strict assignment throws `TypeError` and a non-strict one leaves the value unchanged. Sealing alone permits updates. A bare call `f()` still passes `undefined` to a strict function. Calling `this.f()` passes the global receiver.

An existing script declaration is also visible to generated functions and global eval. Non-strict eval can replace a writable declaration with a function. A conflicting read-only property blocks the entire declaration list before any replacement. Local declarations, including strict eval declarations, can shadow the global. The original receiver remains accessible through top-level `this` even when a lexical variable shadows `globalThis`.

Both the shell and [persistent sessions](engine.md#persistent-script-sessions) route ordinary global identifiers, implicit writes, non-strict global `eval` declarations and all eleven built-in realm globals (`Object`, `Function`, `Array`, `Infinity`, `NaN`, `undefined`, `Symbol`, `globalThis`, `Reflect`, `eval` and `console`) through the global receiver. Identifier lookup also follows inherited properties and accessors on `globalThis`, passing the global object as receiver to getters and setters and `undefined` to bare strict calls. Sloppy assignments and non-strict global `eval` declarations create configurable properties; deleting them through either the identifier or the object reveals any inherited value. A strict assignment to an unresolved name throws `ReferenceError` even if evaluation of the right operand creates the property, and a blocked global `eval` or script function declaration (including `function undefined(){}`, `function NaN(){}`, `function Infinity(){}` or replacing a locked built-in) throws `TypeError` before publishing any preceding declaration. Deleting or replacing built-in globals preserves internal VM intrinsics, direct `eval` identity checks (including when `%eval%` is returned by a getter or inherited from a prototype) and the hidden global receiver for top-level `this`. In persistent sessions, a plain `var` also preserves an existing own property without calling a getter, a lexical declaration can shadow a configurable property, and redeclaring a lexical binding or trying to shadow a non-configurable own property throws `SyntaxError`.

### Eval calls

The global `eval` binding is writable. A plain global `var eval` keeps the intrinsic, a function declaration can replace it and a local name can shadow it. `typeof eval` initially returns `"function"`. The [call tests](../tests/cli/eval_calls.py) cover an alias, a shadowing parameter, a saved indexed method and an assignment during argument evaluation.

The caller evaluates every argument from left to right before invoking the built-in. With no arguments it returns `undefined`. It returns a non-string first argument unchanged, including the sign of zero and the identity of an object. A thrown argument prevents the call. See [PerformEval](https://262.ecma-international.org/17.0/#sec-performeval).

For a string, the shell compiles the source when the call executes. Direct eval such as `(eval)("this")` inherits the caller's strictness, receiver and any enclosing [new target](engine.md#new-target). An indirect call such as `(0,eval)("this")` starts with the global receiver and the default Script grammar. A `"use strict"` directive in the string applies in either case. Syntax errors and guest throws can be caught by the caller. The last nonempty completion becomes the result, or `undefined` for an empty script.

A direct call starts [name lookup](engine.md#eval-name-lookup) at its lexical call site. For example, `function run(x){return eval("x+1")}run(6)` returns 7. A string can read and update parameters, mapped arguments, block and catch bindings, and the supported properties of a `with` base. Closures keep the same cells after return. A local declaration hides outer bindings even before initialization. An indirect call starts at the entry script's lexical and global object records, including when called by another string.

The usual errors apply at the use site. For example, `eval("typeof x");let x` throws a catchable `ReferenceError`, and writing a constant throws `TypeError`. Non-strict assignment to a missing global creates it on success. The value remains visible to later strings during the same shell execution. Assigning to `globalThis` leaves the receiver unchanged.

Strings may declare local `let` and `const` bindings. Strict eval also keeps its `var` and functions local. For example, `'use strict';eval("var x=7;x")+":"+typeof x` produces `7:undefined`. A non-strict direct call can add variables to the current invocation. In `function f(){eval("var y=3");return y}f()` the result is 3. At script level or in a non-strict indirect call, additions are visible globally for the rest of the execution.

[Declaration checks](engine.md#eval-declarations) run after the arguments and before any instruction in the string. A conflict with an intervening `let`, `const` or catch binding throws `SyntaxError`. For example, `let x;try{eval("function y(){};var x")}catch{}typeof y` yields `"undefined"`. A plain `var` preserves an existing value. A function declaration installs its function before execution. A `var` initializer uses ordinary lookup, so an intervening `with` can receive the assignment.

`eval` and `Function` resolve `console` through ordinary name lookup. A direct eval can introduce a local `var console` or `function console` in a non-strict caller. The native [script runner](engine.md#compilation-during-execution) remains an explicit host facility.

### Function constructor

The [ordinary function constructor](engine.md#function-constructor) compiles a new function on each call. Both `Function("x","return x+1")(5)` and `new Function("x","return x+1")(5)` yield 6. Calling `Function()` gives a function that returns `undefined`. Replacing the writable global binding leaves saved aliases usable.

Evaluate the callee and all arguments. In an execution with string compilation enabled, convert each argument to a string from left to right. An ordinary object tries `toString` first and then `valueOf`. Each occurrence is converted separately. A conversion can change a later object's method. A throw stops the remaining conversions and prevents parsing.

The final argument supplies the body. Join the preceding arguments with commas for the parameters. The two parts must each parse independently. For example, `Function("/*","*/ ) {")` throws `SyntaxError` even though the comment could close in the other string. Combined checks also reject conflicts such as `Function("x","let x")`. The caller can catch these errors before any generated body runs.

The function captures the global environment. In `let x=2;function make(x){return Function("return x")}make(9)()` the result is 2. The name `anonymous` appears in stack traces but creates no private binding. A strict caller alone does not make this function strict. A strict directive in the body does. Each numbered source contains the complete function, including the opening `function anonymous(` and separators. With no line breaks in the parameters, the body starts on line 3. Parameter and body offsets count UTF-16 units.

Arrays, functions and arguments objects can provide conversion hooks. Default string conversions for arrays and functions are pending. The [native entry](../tests/unit/eval_source.npk) keeps string compilation disabled even after a successful shell execution in the same program. It rejects the constructor after argument evaluation and before invoking any conversion getter.

### Guest construction

[`new F` and `new F(...)`](../tests/cli/constructors.py) accept ordinary guest functions, including those created by `eval` and `Function`. The engine evaluates the target once, evaluates the arguments from left to right and then checks the function kind. Arrows, concise methods and other non-constructors throw `TypeError`. In `new obj.F()`, the constructor receives the new object as `this`, even when `F` came from a getter.

The current value of `F.prototype` supplies the parent. Ordinary objects, arrays, wrappers, functions and arguments objects can be parents. A primitive value, including null, selects the realm’s original `Object.prototype`. Using a saved engine exception as a parent still reports Unsupported. A later reassignment of `F.prototype` leaves existing instances linked to their old parent.

The fresh receiver is available to parameter defaults, arrows and direct eval. On normal completion the [VM](engine.md#guest-construction) returns an explicit object result or the original receiver for any other result. A throw escapes normally. A `finally` block can replace either outcome. [`new.target`](engine.md#new-target) is the effective constructor selected by `new` or [`Reflect.construct`](#reflect-calls-and-construction). Ordinary calls, including method calls, supply `undefined`. A nested ordinary function gets its own target. Arrows and direct eval inherit the surrounding target. A script, a top-level arrow and the top level of indirect eval reject `new.target` with a SyntaxError.

### Instance checks

[`instanceof`](engine.md#instance-checks) evaluates both operands before reading `Symbol.hasInstance` on the right. A custom method receives the right object as `this` and the left value as its only argument. This also works for an inherited method or a getter returning a method. A getter or method can throw. A primitive right operand, a non-callable method or a non-callable object with no method raises a TypeError.

Ordinary functions inherit `Function.prototype[Symbol.hasInstance]`. A [bound function](#functionprototypebind) delegates to its target first. For other callables, the method returns false for a primitive candidate. For an object, the current `prototype` must be an object or the method throws a TypeError. The check follows parent links by identity. Changing the candidate’s `constructor` property has no effect. The method itself has length 1 and name `[Symbol.hasInstance]`.

### Strict tail calls

In a strict function or arrow, `return f(x)` or `x => f(x)` can pass control directly to `f`. The caller's strictness decides eligibility. The callee still uses its own rules for `this` and `arguments`. Parentheses preserve a tail position, as do both result arms of `?:`, the right operand of `&&`, `||` and `??`, and the final operand of a comma expression. Calls made with `new`, calls in parameter initializers and direct `eval` retain their caller.

A protected call needs its frame for a possible `catch` or `finally`. A return inside a catch with no remaining cleanup can replace that frame. So can a return from the finalizer itself, overriding the saved result or throw. An enclosing handler can still prevent replacement. See the [tests](../tests/cli/tail_calls.py).

The [VM](engine.md#strict-tail-calls) permits 256 active calls. Replaced frames occupy no further depth and disappear from `--diagnostic-json` traces. A conversion method can tail-call `Function` again at the same depth. The VM independently bounds pending constructors at 256, with the same `LimitError` on overflow. Errors while evaluating arguments or checking callability still show the caller. In `"use strict";function f(){return f()}f()` the work limit stops the run with exit 6.

### Exceptions and cleanup

[Throw and catch](../tests/cli/exceptions.py) work across nested blocks, calls and parameter defaults. On success the `try` block supplies the result and the catch block is skipped. A thrown value goes to the nearest active catch. An empty arm gives `undefined` even if an earlier statement produced a value. The optional catch name is mutable and local to that arm. A closure can keep it alive. Throwing again from the arm looks for an enclosing handler.

[Cleanup](../tests/cli/finalizers.py) runs once when control leaves a `try` or its `catch`, including by `return`, `throw`, `break` or `continue`. A jump that stays inside the block does not trigger cleanup. A normally completed `finally` preserves the previous result, so `try{7}finally{8}` gives 7. A new abrupt exit from `finally` replaces the pending one. A catch handles only exceptions from its own `try` block. In the [checkout example](../examples/checkout.js) an outer catch sees the error after the inner cleanup has restored the stock.

A caught runtime `ReferenceError`, `TypeError` or `RangeError` has object identity. The shell displays its class and message without calling guest code. Rethrowing the same object preserves the original diagnostic location. The shell exposes the stack in [structured diagnostics](#structured-diagnostics). JavaScript error properties and constructors are pending. An uncaught explicit value reports `Uncaught` at its `throw` with the shell display of the value. In plain text diagnostics, ASCII controls and DEL in thrown values and filenames appear as `\xNN`. Both kinds of uncaught exception exit 1. Syntax and lowering failures, unsupported operations, host I/O errors, resource limits and internal errors bypass both `catch` and `finally`.

Unsupported statements still prevent all execution, including inside uncalled bodies. For example, executing `console.log(7); function f(){debugger}` exits 4 with empty stdout. A syntax error in the same position still exits 1. A script or function may nest statements up to 128 levels.

### Values and output

The VM executes Number, BigInt, String, Boolean and null literals. `void` evaluates its operand and yields undefined, as does a successful call to the original `console.log`. Conversions, unary operators, arithmetic, bitwise operations and comparisons follow the [primitive operator rules](engine.md#primitive-operators). An operator can throw a catchable `TypeError` or `RangeError`. Preserve earlier side effects. A later parse or lowering error still prevents the entire program from running.

The [console method](../tests/cli/console.py) ignores its receiver. Calls through a saved reference keep working after the original property is replaced or deleted. The function has name `log`, length zero and no constructor. An attempted construction evaluates its arguments and then throws TypeError. An ordinary replacement function receives the original object in a method call.

The built-in method displays each argument using the shell's value format. Join the fields with one ASCII space and append LF, even for an empty list. Preserve literal format markers. Finish conversions and work charges before emitting any bytes of that line. A refused charge leaves earlier lines intact. A failed write gives exit 3. A native session has no output sink, so calling the built-in there raises an unsupported-operation diagnostic after argument evaluation. This restriction travels with the method through aliases and generated code. Session scripts can still call their own replacements.

Display Numbers with the [decimal formatter](engine.md#number-conversion) and preserve `-0`. Append `n` to the decimal output of BigInts. In JavaScript string addition the same values use `"0"` for either zero sign and omit the BigInt suffix. Concatenation of quoted strings and untagged templates without substitutions preserves all UTF-16 units. The shell displays strings without quotes, preserving embedded NULs and adding one LF. Replace each isolated surrogate with U+FFFD only when encoding for output. A high and low surrogate can pair across a concatenation boundary.

The [heap budget](engine.md#heap-contracts) defaults to 64 MiB. After an allocating instruction publishes its result, the VM checks the collection threshold. It starts at half the configured byte limit. Each [collection](engine.md#garbage-collection) moves it halfway from retained bytes to the limit. If a reservation would exceed the budget, [collect and retry](engine.md#allocation-and-recovery) the reservation once. A collection during an instruction also satisfies the threshold check at its end. A stale traced handle gives `InternalError`. Exhausting the heap or work allowance reports `LimitError` and exits 6. A compile-time refusal produces no output. A runtime refusal preserves effects of already executed instructions.

Limit expression depth to 128 and input to 1 MiB. Async arrows still produce an unsupported-feature diagnostic before the first effect.

| Invocation or input | Observable result |
| --- | --- |
| `-p '2 + 3 * 4'` | `14` and LF on stdout, exit 0. |
| `-e 'console.log((8-3)*-2)'` | `-10` and LF, exit 0. |
| `-p 'console.log(7)'` | Two lines containing `7` and `undefined`. |
| `-e 'console.log(1); 2 + '` | Exit 1, no stdout, syntax diagnostic at EOF. |
| `--check` on `console.log(1)` | Exit 0, empty stdout and stderr. |
| `-p '"x" + -0'` | `x0` and LF, exit 0. |
| `-p '"\uD83C" + "\uDF0D"'` | `🌍` and LF, exit 0. |
| `-p 'console.log(7); +"3"'` | Print `7` and `3` on separate lines, exit 0. |
| `-p '1/2'` | `0.5` and LF, exit 0. |
| `-p '2147483647 + 1'` | `2147483648` and LF, exit 0. |
| `-p '1 / (-4 % 2)'` | `-Infinity` and LF, exit 0. |
| `-p '0 / 0'` | `NaN` and LF, exit 0. |
| `-p 'console.log(1); 2n'` | Print `1` and `2n` on separate lines, exit 0. |
| `-e 'console.log(7); 1n+1; console.log(8)'` | Print `7` and LF. TypeError at the plus sign, exit 1. |
| `-p '2n ** -1n'` | RangeError at the exponentiation operator, exit 1. |
| `-p 'console.log(1); 0 && eval("2")'` | Print `1` and `0` on separate lines, exit 0. |
| `-p 'eval("2", console.log(1))'` | Print `1` and `2` on separate lines, exit 0. |
| `-e` without an operand | Exit 2. Empty source supplied explicitly succeeds. |

## Object environments

Non-strict [`with` statements](../tests/cli/with_scope.py) evaluate the base once in the enclosing environment. A null or undefined base throws a catchable `TypeError`. Arrays and mapped or unmapped arguments objects are executable. Other bases currently exit 4 at entry. Strict code rejects the statement during parsing, including in a skipped branch.

A closer declaration wins, including during its temporal dead zone. Both kinds of base can supply `length`, `constructor` and other own or inherited data properties. A name such as `fare` can resolve to the same value as `a.fare` inside `with (a)`, including in a closure or direct eval. Assigning to `length` resizes an array or sets the arguments object's ordinary length property. This also applies to the initializer in `var length = 4`, even though the variable declaration belongs to the outer variable record. A function found on the object receives it as `this` in `length()` or `(length)()`. A function found in an outer binding makes a plain call.

The engine recognizes the 16 names on the [initial Array.prototype unscopables object](https://262.ecma-international.org/17.0/#sec-array.prototype-%symbol.unscopables%). A lookup for `values` or `at` continues outward when the chain includes `Array.prototype`. Changing the parent can add or remove that inherited mask. The restricted `callee` accessor throws on a read or write through `with`. An assignment still evaluates its right side first. Other accessors, custom masks, primitive boxing, global object properties and general object environments are pending.

## Host boundaries and scheduling

Use one isolate per worker. An isolate owns realms, heap, pending jobs, resource table, module registry, monotonic clock and policy. JavaScript executes on its owning thread. Auxiliary I/O reports records back to that thread. A test host injects a fake clock, fixed random stream, input files and deterministic readiness events. Real time, entropy, OS errors and raw descriptors stay behind typed host operations.

* Run the entry, drain promise jobs and `queueMicrotask` in FIFO order through quiescence, then process one ready task followed by another checkpoint. Queue equal-deadline timers by creation sequence. Track cancellations with generations. Check for rejected promises after the checkpoint. Observe later handlers. Split resource budgets from event-loop liveness. A pending promise alone keeps no process alive. A stalled top-level module evaluation with no possible event reports a diagnostic. Bound microtask starvation with the configured execution budget.
* Each resource has an owner, kind, generation, open/closing/closed state, ref bit and pending operations. Keep callbacks rooted until delivery or cancellation. Close exactly once. Race cancellation, shutdown and completion under the deterministic host. Preserve partial I/O counts, retry interrupted operations as appropriate and handle EOF distinctly. Avoid blocking the loop on filesystem or name resolution work.
* Default access is the chosen entry, its explicitly defined local module tree and standard streams. Authorize imports under the entry directory, with no ambient file read API. Eval and stdin have no implicit import root. Explicit grants narrow by directory, environment key, endpoint or executable. Resolve file accesses relative to opened roots, check at use, and refuse if the OS cannot enforce the requested policy. Check every redirect and resolved endpoint. Workers may only inherit a subset. No automatic permission prompts in CI. Never grant broad capabilities for package installation.
* Start with `npk:fs`, `npk:path`, `npk:process`, `npk:net`, `npk:http` and `npk:test`. Build selected `node:` facades only after differential fixtures cover their arguments, output, errors and cancellation. Prefer ES modules and explicit file extensions for the native resolver. Resolve relative specifiers against the importer. Cache by canonical URL, module type and realm. Cache errors as well as successful linking. Model graph loading, linking, evaluation and top-level await separately.
* For TLS use a maintained, independently tested provider via a narrow adapter. Record platform, licensing, certificate store, pin and static-link implications before enabling it. Keep the default static build until the adapter meets the release checks. If no appropriate provider is available, mark the HTTPS milestone blocked and retain the loopback HTTP demo. Never substitute cleartext for HTTPS.
