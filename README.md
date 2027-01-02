# npkjs

[![CI](https://github.com/shaglama/npkjs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/shaglama/npkjs/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**npkjs is an experimental JavaScript engine and command-line runtime written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick).** The goal is a single static executable for x86-64 Linux that can run a script, start a REPL, load modules and serve HTTP. The parser, bytecode interpreter, garbage collector and event loop will all exercise the Nitpick compiler.

**Status** · The [shell](roadmap/runtime.md) runs small JavaScript programs with `var`, `let` and `const` declarations, nested blocks, assignments, `typeof`, `++` and `--`. You can calculate with Numbers and BigInts, compare values, use bitwise operators, build strings and choose a result with `?:`, `&&`, `||` or `??`. It executes `if`, `while`, `do…while`, classic `for`, [`for…of`](roadmap/engine.md#for-of-loops-and-iteratorclose), [`for…in`](roadmap/engine.md#for-in-loops-and-enumerateobjectproperties), `switch`, labels, `break` and `continue`. You can [throw and catch values](tests/cli/exceptions.py), [run cleanup with `finally`](tests/cli/finalizers.py), [call functions](tests/cli/functions.py), [supply an explicit receiver](roadmap/runtime.md#functionprototypecall), [construct objects with `new`](roadmap/runtime.md#guest-construction), write [arrows](tests/cli/arrows.py), pass callbacks, recurse and return closures. [Strict tail calls](roadmap/runtime.md#strict-tail-calls) reuse a stack frame. Non-strict `with` works on [arrays and arguments objects](tests/cli/with_scope.py). You can [evaluate JavaScript strings](roadmap/runtime.md#eval-calls) that read and update live variables, or [build a function](roadmap/runtime.md#function-constructor) from parameters and a body. The engine parses the whole script, verifies its bytecode and executes it without another JavaScript runtime.

Use [array literals](tests/cli/arrays.py), `Array()` or `new Array()` for dense or sparse data. Arrays can also carry named and Symbol properties. Use `Array.isArray(value)` to test whether a value is an array. Use [array spread](roadmap/engine.md#array-spread) or [spread arguments](roadmap/engine.md#spread-arguments) in calls, optional calls and `new`, or step through [array](roadmap/engine.md#array-iterators) and [String iterators](roadmap/engine.md#string-iterators) with `next()`. Create ordinary objects with [object literals](tests/cli/literals.py) or `Object()`. Literals accept shorthand, computed keys, a prototype, concise methods, getters, setters and [object spread](roadmap/engine.md#object-spread). You can [read, write and delete properties](tests/cli/members.py), check for inherited properties with `in`, [test ownership with `Object.hasOwn`](roadmap/runtime.md#object-queries) and call methods with their original receiver. [Enumerate own properties or copy them with `Object.assign`](roadmap/runtime.md#enumeration-and-assignment). [Reflect.get and Reflect.set](roadmap/runtime.md#reflect-property-access) let you supply a different receiver. [Symbols](tests/cli/symbols.py) work as unique property keys and let objects define how they convert to primitives. [Optional chains](tests/cli/optional.py) support named properties, computed keys, calls and deletion.

The shell accepts a leading hashbang, comments, Unicode whitespace and escaped identifiers. For example, `\u0063onsole.l\u{6f}g(42)` prints `42`. The shell provides a writable `console` object. You can replace its `log` method, save it as a callback or shadow `console` with a local declaration.

The scanner also recognizes [punctuators and regular expression boundaries](tests/unit/lexical.npk). The syntax checker handles [quoted strings and templates](tests/unit/strings.npk), including nested substitutions. It also checks [expression precedence](tests/unit/expressions.npk), assignment targets, calls, `new`, optional chains and spread in calls, arrays and object literals.

`--check` parses [statements](tests/unit/statements.npk) including blocks, `var`/`let`/`const` declarations (both simple names and destructuring patterns), conditionals, loops, switches and exception handling. It accepts ordinary function declarations and [named and anonymous function expressions](tests/cli/functions.py) with [default values](tests/cli/parameters.py), destructuring patterns and a final [rest parameter](tests/cli/rest.py). It checks labels, strict directives, cover-grammar rules and conflicting bindings. Destructuring declarations, assignment expressions, parameters, `catch` patterns and `for…of`/`for…in` pattern heads all execute in the shell; classes, async arrows, regular expression validation, modules and async I/O are ahead. See [progress](roadmap/STATUS.md) and the [implementation plan](roadmap/README.md). Both npkjs and its compiler are experimental. Use trusted inputs.

## Build and run

Use x86-64 Linux, Git, Bash, awk, standard GNU utilities including `timeout`, `flock` from util-linux, and **LLVM 20.1.8** with `llc`, `opt` and `ld.lld`. See [Nitpick's installation guide](https://github.com/alternative-intelligence-cp/nitpick/blob/2ab8d2c4b258d516400371dc8211d513b915d3cf/INSTALL.md).

```sh
git clone https://github.com/shaglama/npkjs.git
cd npkjs
export LLVM_BIN=/usr/lib/llvm-20/bin  # change if installed elsewhere
scripts/build.sh
build/O2/npkjs -p '2 + 3 * 4'
# 14
build/O2/npkjs examples/first.js
# 14
# -10
# 42
build/O2/npkjs examples/mandelbrot.js
```

The first run fetches the [pinned compiler](.github/ci/pins.env) and builds it in `.tools/`. Later runs verify and reuse it. Build products stay in `build/`. No sibling repositories are required.

The [Mandelbrot demo](examples/mandelbrot.js) plots a fractal in your terminal. Each cell counts how many iterations it takes to leave a circle of radius two. A `switch` maps the count to a character. The [expected picture](tests/cli/mandelbrot.txt) is checked byte for byte at both optimization levels.

Use `-e` to evaluate source, `-p` to print its result, `-` to read stdin or `--check FILE` to check syntax without running the script. Supply a mode or a filename explicitly.

```sh
build/O2/npkjs -e 'console.log((8 - 3) * -2)'
build/O2/npkjs -p '0x2a + 0b1_0 * 0o10 - 1_6'
# 42
build/O2/npkjs -p '0.1 + 0.2'
# 0.30000000000000004
build/O2/npkjs -p '1 / -0'
# -Infinity
build/O2/npkjs -p '"Hello, " + "\uD83C" + "\uDF0D" + "!"'
# Hello, 🌍!
build/O2/npkjs -p '"Total " + (6 * 7)'
# Total 42
build/O2/npkjs -p '2n ** 64n'
# 18446744073709551616n
build/O2/npkjs -p '9_007_199_254_740_993n > 9_007_199_254_740_993'
# true
build/O2/npkjs -p 'let x = 2; x++ + ++x'
# 6
build/O2/npkjs examples/bindings.js
# 1. Deposit 125 cents
# 2. Withdrawal 50 cents
# Net change = 75 cents
# Closing balance = 9007199254741068 cents
build/O2/npkjs -p 'let n = 0; n ??= 12; n'
# 0
build/O2/npkjs examples/branches.js
# North 0 C, freeze warning
# South 12 C, clear
# Backup reads = 1, alarms = 1
build/O2/npkjs -p 'let n = 0; for (let i = 0; i < 4; i++) { if (i === 1) continue; n += i } n'
# 5
build/O2/npkjs -p 'function counter(n) { return function () { return ++n } } let next = counter(40); next(); next()'
# 42
build/O2/npkjs examples/hanoi.js
build/O2/npkjs -p 'function area(width = 5, height = width) { return width * height } area(7)'
# 49
build/O2/npkjs examples/median.js
# Morning median = 11 ms
# Evening median = 13 ms
build/O2/npkjs examples/pipeline.js
# 0 °C = 32 °F = 273.15 K
# 25 °C = 77 °F = 298.15 K
# 50 °C = 122 °F = 323.15 K
# 75 °C = 167 °F = 348.15 K
# 100 °C = 212 °F = 373.15 K
build/O2/npkjs examples/orders.js
build/O2/npkjs examples/checkout.js
# In stock: 10
# Cancelled: short by 2
# In stock: 1
# Bought: 9
build/O2/npkjs examples/operators.js
build/O2/npkjs examples/strings.js
build/O2/npkjs examples/numbers.js
printf 'console.log(6 * 7)' | build/O2/npkjs -
build/O2/npkjs --check examples/first.js
printf '%s\n' '`total: ${2 + 3}`' | build/O2/npkjs --check -
printf '%s\n' 'total = cart?.sum(...items) ?? 0' | build/O2/npkjs --check -
printf '%s\n' 'function first(xs) { for (const x of xs) return x }' | build/O2/npkjs --check -
build/O2/npkjs -p 'const fact = function f(n) { return n ? n * f(n-1) : 1 }; fact(5)'
# 120
printf 'console.log(6 * 7)\nconsole.log(8 - 3)\n' | build/O2/npkjs -
```

The [lap reporter](examples/reporter.js) saves `console.log` before replacing it. The replacement adds a lap number and calls the saved method. A `finally` block restores the original even if the race throws.

```sh
build/O2/npkjs examples/reporter.js
# Lap 1 took 58 s, elapsed 58 s
# Lap 2 took 61 s, elapsed 119 s
# Lap 3 took 55 s, elapsed 174 s
# Finish time 174 s
```

The [built-in logger](tests/cli/console.py) separates arguments with a space and ends each call with a newline. Calling it without arguments prints a blank line. It returns `undefined`. Format placeholders such as `%s` print literally, and ordinary objects display as `[Object]`.

The [strings demo](examples/strings.js) shows how grouping changes `+`. For example, `"Digits " + 2 + 3` gives `Digits 23`, while `"Sum " + (2 + 3)` gives `Sum 5`. Strings retain [UTF-16 code units](src/heap/utf16.npk), including NUL and unpaired surrogates. Both `-p` and `console.log` print unquoted UTF-8 and replace unpaired surrogates at output. Templates without substitutions run in the shell. Substitutions and tagged templates still require `--check`.

The [numbers demo](examples/numbers.js) shows rounding, signed zero, underflow and overflow. The [VM](src/vm/run.npk) supports unary signs and the binary operators `+`, `-`, `*`, `/`, `%` and `**`. It evaluates decimal fractions and exponents as well as decimal, binary, octal and hexadecimal integers. You can use underscores between digits. Non-strict scripts also accept legacy leading-zero numbers. The engine rounds literals to the nearest binary64 value, with ties to even. For example, adding one to `9_007_199_254_740_992` leaves it unchanged. Adding two reaches the next representable Number.

For finite values, `-p` and `console.log` use the [shortest decimal](src/value/print_number.npk) that reads back to the same Number, showing `-0` for negative zero. For bases 2 through 36, call `toString` directly on a Number or BigInt. For example, `(255).toString(16)` returns `"ff"` and `42n.toString(2)` returns `"101010"`.

The [operators demo](examples/operators.js) compares a rounded Number with an exact [BigInt](src/value/bigint.npk). Both `-p` and `console.log` display BigInts with an `n` suffix. String addition drops the suffix. BigInt division truncates toward zero. Mixing Number and BigInt in arithmetic, applying unary `+` to a BigInt or using `>>>` with a BigInt raises `TypeError`. Dividing a BigInt by zero or using a negative BigInt exponent raises `RangeError`. Uncaught errors preserve earlier output and exit 1.

The shell runs `==`, `!=`, `===`, `!==`, `<`, `<=`, `>`, `>=`, `!`, `void`, `~`, `&`, `|`, `^`, `<<`, `>>` and `>>>`. For example, `"42" == 42n` gives `true` and `"42" === 42n` gives `false`. The [conversion tests](tests/unit/coercions.npk) show why `+"010"` gives 10 and `+"1_000"` gives NaN. The shell provides the read-only globals `undefined`, `NaN` and `Infinity`.

Both modes support automatic semicolon insertion. For example, `1` followed by a newline and `+2` still forms a single expression. Source is limited to 1 MiB. Expressions and statements each allow 128 levels of nesting. Entering a function expression carries the surrounding expression depth into its body’s statement limit.

The [bindings demo](examples/bindings.js) keeps an exact balance in BigInt cents. Each transaction has its own `amount` and updates the same outer `balance`. Arithmetic and bitwise compound assignments read the original value once. For example, `let x = 3; x += (x = 7); x` produces `10`. A comma expression runs both operands and returns the second. Declarations and empty statements preserve the last expression result for `-p`.

In the [weather station demo](examples/branches.js), `reading ??= (backupReads++, 12)` uses the backup only when a reading is `null` or `undefined`. A reading of zero stays zero. The logical assignments `&&=` and `||=` use truthiness. All three skip both the right operand and the write when the current value wins. For example, `const x = 1; x ||= 2` returns `1` without throwing. Conditional expressions evaluate only the selected arm, so `true ? 42 : missing` gives `42`.

The [resolver](src/resolve/layout.npk) checks even unreachable declarations. A new `var` starts as `undefined`. Redeclaring an existing global such as `eval` preserves its value. Block-scoped names become readable once their initialization finishes. In `var x = 7; { typeof x; let x = 2; }` the inner `x` already hides the outer one, so `typeof x` throws `ReferenceError`. For an undeclared name, `typeof missing` returns the string `"undefined"`. A simple assignment to a missing name creates a global in a non-strict script and throws `ReferenceError` in a strict script. Reassigning a `const` throws `TypeError`.

The [Tower of Hanoi demo](examples/hanoi.js) solves a three-disk puzzle in seven moves. The recursive solver passes each move to a callback that remembers how many moves it has seen. Each call to `reporter()` creates a new counter. Closures from one call can share a binding, and a classic `for (let …)` loop gives each iteration a fresh binding.

The [circle demo](examples/circle.js) estimates π by counting squares whose centers lie inside a quarter circle. Two strict functions pass the running total back and forth in tail position. Together they scan a 10,000 by 10,000 grid in fewer than 30,000 calls.

```sh
build/O2/npkjs --heap-bytes 16384 examples/circle.js
# Squares in a quarter circle = 78539847
# Approximate pi = 3.14159388
```

The [native VM tests](tests/unit/ownership.npk) pass a closure between separately compiled scripts. In the [generated source example](tests/unit/guest_source.npk), one script builds a string containing a lone UTF-16 surrogate. The host compiles that string and passes the resulting function to a third script. Comparing the original code unit succeeds and the call returns `42`. A native host can also [supply a script runner](roadmap/engine.md#compilation-during-execution) to a declared variable. The [VM test](tests/unit/active_compile.npk) compiles and runs 20 scripts while the caller is active, then calls a generated closure after garbage collection.

Native hosts can also run [separate scripts in one session](roadmap/engine.md#persistent-script-sessions). In this [test probe](tests/unit/sessionprobe.npk) each argument is a new script. The first defines a closure. The second calls it. The third attempts to redeclare a lexical binding, and the fourth shows that the original closure still works.

```sh
scripts/build.sh -O2 tests/unit/sessionprobe.npk
build/O2/sessionprobe 'var x=40;let y=2;function sum(){return x+y}' 'sum()' 'var y=9' 'sum()'
# undefined
# 42
# SyntaxError
# 42
```

Each session owns its heap, globals and [core built-in objects](roadmap/engine.md#realm-initialization). Later scripts in that session share the same `eval` and `Function` identities. The native `execute_script` entry point declines string compilation. Hosts can use `execute_script_with_compilation` to enable `eval` and `Function` for a single entry. The probe opts in for each script. Here the first script defines a function that uses a global introduced by the second.

```sh
build/O2/sessionprobe 'let x=40; function read(){return eval("x+later")} 0' 'var later=2; read()'
# 0
# 42
```

An older closure can also see a later `var` declaration through the global object. The probe collects garbage between scripts.

```sh
build/O2/sessionprobe 'let get=()=>x;0' 'var x=40;0' 'this.x+=2;get()'
# 0
# 0
# 42
```

The probe reports numbers, undefined and exception categories. Sessions can inspect and replace the console method. Calling the original method in a session reports that console output is unavailable. Regular `npkjs` invocations still run one script each.

A function created by direct [eval](roadmap/runtime.md#eval-calls) can keep using a local variable after its caller returns. The [sequences demo](examples/sequences.js) compiles two recurrence formulas. Each returned function remembers its own pair of numbers, so you can alternate calls to produce Fibonacci and Pell numbers.

```sh
build/O2/npkjs examples/sequences.js
build/O2/npkjs -p 'function counter(n){return eval("()=>++n")} let next=counter(40); next(); next()'
# 42
build/O2/npkjs -p 'let x=3; function f(){let x=7; return eval("x")*10+(0,eval)("x")} f()'
# 73
build/O2/npkjs -p 'function make(n){let read=()=>value; eval("var value=n"); return read} let a=make(40), b=make(2); a()+b()'
# 42
```

Direct `eval` sees the caller's local variables, strictness and `this`. Indirect calls such as `(0,eval)("x")` or `let e=eval; e("x")` see the script globals. Non-string arguments pass through unchanged.

In `make`, each call adds its own `value` binding. Even the function created before `eval` can read it. Non-strict `eval` can declare `var` and functions in the caller or, for an indirect call, in the global scope. Conflicts with intervening lexical bindings throw `SyntaxError` before the string runs. Strict declarations, `let` and `const` stay local to the string. Generated code can read, replace and shadow `console` under the same rules.

Use `Function` or `new Function` to compile a function from strings. The last argument is the body. Earlier arguments supply the parameters. The function sees the script's globals and gets its own parameters, locals and strictness.

```sh
build/O2/npkjs -p 'let offset=2; function make(offset){return Function("x","return x+offset")} make(9)(40)'
# 42
build/O2/npkjs examples/differences.js
```

The [finite differences demo](examples/differences.js) compiles `n ** 3` once and samples it at six consecutive integers. Subtracting neighboring values three times gives a row of sixes.

```text
0  1  8  27  64  125
1  7  19  37  61
6  12  18  24
6  6  6
```

`Function` also accepts ordinary objects for the parameters and body. It [converts the arguments to strings](tests/cli/constructors.py) from left to right after all argument expressions finish. In this example `body.toString()` runs when `twice` is created. Changing `factor` later leaves the compiled expression unchanged, so the example prints `42`.

```js
let factor = 2
const body = Object()
body.toString = () => "return x * " + factor
const twice = Function("x", body)
factor = 3
console.log(twice(21))
```

Only compile trusted input.

A missing argument supplies `undefined`. [Default parameters](tests/cli/parameters.py) run from left to right whenever an argument is missing or explicitly `undefined`. For example, `area(7)` above uses the width for both dimensions, while `area(7, 0)` gives zero. A default can use an earlier parameter. Reading a later one throws `ReferenceError`, even when the caller supplied its value.

A comma can leave a hole in an [array literal](roadmap/engine.md#array-literals). The hole counts toward `length`. You can distinguish it from an explicit `undefined` with `in`.

```js
const fares = [, 0, undefined]
console.log(fares.length)           // 3
console.log(0 in fares, 2 in fares) // false true
```

The [route finder](examples/routes.js) uses a sparse fare table and Dijkstra's algorithm. A hole means there is no direct connection. A zero fare lets you transfer for free. The direct fare from Market to Museum is 12. Going via Pier and Orchard costs 5.

```sh
build/O2/npkjs examples/routes.js
```

The [Array constructor](roadmap/engine.md#array-constructor-and-prototype) treats one Number as a length. `Array(3)` has three holes. `Array("3")` has one element, the string `"3"`. A fractional, negative or oversized numeric length throws `RangeError`. Calling `Array` with multiple arguments stores them as elements.

Arrays in one realm initially share `Array.prototype`. A hole can reveal an inherited value. An object copy includes only the array's own enumerable properties.

```js
const fares = new Array(2)
fares[0] = 40
Array.prototype[1] = 2
const copy = { ...fares }
console.log(fares[0] + fares[1]) // 42
console.log(1 in copy)            // false
delete Array.prototype[1]
```

A final `...xs` gathers the remaining arguments into a fresh array. For example, `function tail(first, ...xs) { return xs.length } tail(1, 2, 3)` returns 2. The [median demo](examples/median.js) sorts each call's samples using a loop and indexed writes. Arrays accept indices from 0 through 4,294,967,294. Deleting an entry leaves a hole and preserves the length. A hole can expose an inherited property.

[Named and Symbol properties](roadmap/engine.md#array-properties) survive changes to `length`. For example, `"01"` and `"4294967295"` are ordinary names. Object spread copies the array's enumerable entries and skips holes and `length`.

```js
const fares = [5, 7]
const currency = Symbol("currency")
fares[currency] = "USD"
fares.route = "Museum"
fares.length = 1
const ticket = { ...fares }
console.log(ticket.route, ticket[0], ticket[currency]) // Museum 5 USD
```

Call `values()` to visit elements, `keys()` for indices or `entries()` for index and value pairs. `values` and `[Symbol.iterator]` start out as the same method. Each `next()` sees changes to the array until it reports `done`. A hole with no inherited value yields `undefined`.

```js
const fares = [5]
const stops = fares.entries()
const first = stops.next().value
fares[1] = 7
const second = stops.next().value
console.log(first[0], second[0], first[1] + second[1]) // 0 1 12
console.log(stops.next().done)                         // true
```

[Array spread](roadmap/engine.md#array-spread) reads an iterable one value at a time. You can spread an array, a string, an iterator, `arguments` or an object with a `[Symbol.iterator]()` method. Each value becomes an entry in the new array. In this example the source has a hole at index 1. Its iterator yields `undefined` there, so the copy has an entry at that index.

```js
const morning = [5, , 7]
const evening = [8, 9]
const day = [...morning, ...evening]
console.log(day.length, day[0] + day[4]) // 5 14
console.log(1 in morning, 1 in day)       // false true
```

[String iteration](roadmap/engine.md#string-iterators) yields one Unicode code point at a time. The globe takes two UTF-16 units in the string and one place in the array. Indexing, `length` and object spread still work in UTF-16 units.

```js
const text = "A🌍B"
const points = [...text]
console.log(text.length, points.length, points[1]) // 4 3 🌍
```

The shell displays an array as `[Array]`. The [native array tests](tests/unit/array_descriptors.npk) exercise read-only length, non-configurable entries and indexed getters and setters. Use [`Object.defineProperty`](roadmap/runtime.md#defining-a-property) to lock an array’s length or define an indexed getter. [`Object.preventExtensions`](roadmap/runtime.md#object-integrity) blocks new indices and named properties while preserving writable entries. [Spread arguments](roadmap/engine.md#spread-arguments) expand iterables in calls, method calls, optional calls and `new`, [`for…of` loops](roadmap/engine.md#for-of-loops-and-iteratorclose) iterate over arrays, strings, `arguments` and custom iterables with `IteratorClose` on abrupt exits, and [`for…in` loops](roadmap/engine.md#for-in-loops-and-enumerateobjectproperties) enumerate own and inherited enumerable string keys with mid-loop deletion and shadowing checks. Other array methods remain pending.

```js
const cart = {
    fee: 2,
    total(a, b, c) { return this.fee + a + b + c }
}
const items = [10, 12]
console.log(cart.total(...items, 18)) // 42
```

```js
let closed = false
const fares = {
    [Symbol.iterator]() {
        let i = 0
        const items = [10, 12, 20, 99]
        return {
            next() { return { value: items[i++], done: i > items.length } },
            return() { closed = true; return {} }
        }
    }
}
let total = 0
for (const fare of fares) {
    total += fare
    if (total === 42) break
}
console.log(total, closed) // 42 true
```

```js
const base = { fare: 40, fee: 2, bonus: 99 }
const ticket = Object.create(base)
Object.defineProperty(ticket, "bonus", { value: 0, enumerable: false })
let total = 0
for (const key in ticket) {
    total += ticket[key]
}
console.log(total) // 42
```

[Destructuring patterns](roadmap/engine.md#destructuring-patterns) unpack arrays, iterables and objects in declarations, assignments, function/arrow/method/setter/`Function(...)` parameters, `catch` clauses and `for…of`/`for…in` loops with nested defaults (triggered only by `undefined`, not `null`), elisions, computed keys, object rest exclusions (including Symbol keys) and `IteratorClose` on early exit or throw.

```js
const tag = Symbol("tag")
const route = { from: "Pier", fare: 30, fee: 2, [tag]: "express" }
const { from, [tag]: kind, ...costs } = route
function price([base, , extra = costs.fee], { tip = 10 } = {}) { return base + extra + tip }
let total = 0
for (const [, v] of [["a", price([costs.fare, 99, undefined])]]) total += v
console.log(from, kind, total, tag in costs) // Pier express 42 false
```

Ordinary functions can read the values supplied by the caller through the [`arguments` object](tests/cli/arguments.py). In `function f(x) { arguments[0] = 7; return x } f(1)` the result is 7. The same call returns 1 if the body starts with `"use strict"` or the parameter has a default. Indexed writes leave `arguments.length` alone. Deleting a mapped index breaks its link to the parameter, even if you write to that index again. The shell displays the object as `[Arguments]`.

You can add names and Symbol keys to `arguments`. The object initially inherits from `Object.prototype`. Object spread copies its enumerable properties, including the current values of mapped parameters. In this example the callback still reads `x` after `measure` returns. The copied index keeps its earlier value.

```js
function measure(x) {
    arguments.read = () => x
    return arguments
}

let sample = measure(40)
let snapshot = { ...sample }
sample[0] = 42
console.log(snapshot[0], snapshot.read()) // 40 42
```

Use `Object.defineProperty(arguments, 0, { writable: false })` to make a [mapped arguments entry](roadmap/engine.md#arguments-descriptors) read-only. The entry keeps its last value and stops tracking the parameter.

A non-strict function with a simple parameter list can read the called function through `arguments.callee`. It stays available after the call returns, even if the original variable changes.

```js
function capture(x) { return arguments }
let saved = capture(40)
capture = null
console.log(saved.callee(saved[0] + 2)[0]) // 42
```

In a strict function or one with defaults or rest parameters, reading or assigning `arguments.callee` throws `TypeError`. Both forms start with a non-enumerable property.

Each arguments object has its own [`Symbol.iterator` method](roadmap/engine.md#arguments-iterator). It starts with the original `Array.prototype.values` function. Replacing it changes how array spread reads that object. The method stays hidden from object spread.

```js
function pair(x, y) {
    const first = arguments[Symbol.iterator]().next().value
    arguments[Symbol.iterator] = function () {
        return [this[1], this[0]].values()
    }
    const reversed = [...arguments]
    return first + reversed[0]
}
console.log(pair(40, 2)) // 42
```

A bare `return` and reaching the end of the body both return `undefined`. The shell displays a function as `[Function]`. A plain call to an ordinary function sets `this` to the global object in non-strict functions and to `undefined` in strict functions. At script level, `this` is the global object even in strict mode. The writable name `globalThis` initially refers to that object.

Calling an ordinary function through an index gives it the array or arguments object as its receiver. Try this example with `build/O2/npkjs -p`.

```js
function run(...items) {
    return items[0]();
}
run(function () { return this[1] + this[2] }, 19, 23)
```

The result is `42`. Parenthesizing `(items[0])()` keeps the receiver. Assigning `items[0]` to a local and calling that local makes a plain call.

Object literals evaluate properties from left to right. A shorthand like `count` reads the variable of that name. A computed key like `[item]` can be a string or a Symbol. The key is converted before the value expression runs.

```js
const count = 6
const item = "pears"
const prices = { pears: 7 }
const order = { count, [item]: prices[item] }
console.log(order.count * order.pears) // 42
```

Use object spread (`{ ...source }`) for a shallow copy of the source's own enumerable properties, including Symbol keys. A getter runs during the copy. Its result becomes an ordinary writable property.

```js
const cart = {
    count: 6,
    price: 7,
    get total() { return this.count * this.price }
}
const receipt = { ...cart }
cart.count++
console.log(receipt.total, cart.total) // 42 49
```

Later entries can overwrite earlier ones. Spread skips `null`, `undefined` and holes in arrays. It copies a string's UTF-16 code units under their index keys. A copied `__proto__` is a data property.

The [expression tree demo](examples/expression-tree.js) gives each node a shared prototype with `{ __proto__: binary, left, op, right }`. An inherited `Symbol.toPrimitive` method formats the tree as text or reads the `value` getter to evaluate it as a number. Changing one leaf updates both results.

```sh
build/O2/npkjs examples/expression-tree.js
```

```text
(6 * (3 + 4)) = 42
(6 * (3 + 5)) = 48
```

Use `{ __proto__: null }` for a dictionary without inherited keys. A computed `["__proto__"]` or shorthand `__proto__` creates an ordinary data property. The prototype can be an ordinary object, an array, a wrapper, a function, an arguments object or `null`. A caught runtime error as a prototype is still unsupported.

An [object that inherits from an array](roadmap/engine.md#arrays-as-prototypes) can read its entries and `length`. An assignment can give the child its own price without changing the original list. Adding a new index to the child leaves the inherited length alone.

```js
const prices = [40, 50]
const weekend = { __proto__: prices }
weekend[0] += 2
weekend[2] = 60
console.log(prices[0], weekend[0], weekend.length)         // 40 42 2
console.log(Array.isArray(prices), Array.isArray(weekend)) // true false
```

A getter runs when you read a property. A setter runs when you assign to it. In this example the two accessors and the `add` method live on a shared prototype. Each sees `timer` as `this`, so the elapsed time belongs to that timer.

```js
const stopwatch = {
    get seconds() { return this.ms / 1000 },
    set seconds(n) { this.ms = n * 1000 },
    add(ms) { this.ms += ms }
}
const timer = { __proto__: stopwatch }
timer.seconds = 40
timer.add(2000)
console.log(timer.seconds) // 42
```

Methods can use defaults and rest parameters. A getter takes no parameters and a setter takes one. A method cannot be called with `new`. Async methods, generators and `super` are pending.

`new Object()` and `Object(null)` also create fresh objects. Passing an existing object returns it unchanged. The shell displays ordinary objects as `[Object]`.

In the shell and in persistent sessions, top-level `var` and function declarations, sloppy assignments, non-strict global `eval` declarations and all eleven built-in realm globals (`Object`, `Function`, `Array`, `Infinity`, `NaN`, `undefined`, `Symbol`, `globalThis`, `Reflect`, `eval` and `console`) share storage with properties on `globalThis`. A top-level `var` or function declaration with a new name creates a non-configurable property; a top-level `let` or `const` stays separate. Sloppy assignments and non-strict global `eval` declarations create configurable properties, and bare identifier reads and writes also follow inherited properties and accessors on `globalThis`. Built-in constructors and objects start writable, non-enumerable and configurable; `Infinity`, `NaN` and `undefined` are non-writable, non-enumerable and non-configurable.

```js
var score = 40
function readScore() { return score }
globalThis.score += 2
console.log(readScore())                           // 42
console.log(Reflect.deleteProperty(this, "score")) // false
eval("var bonus = 42")
console.log(globalThis.bonus, delete bonus)        // 42 true
let saved = Object
globalThis.Object = 42
console.log(saved.hasOwn(this, "Object"), Object, typeof undefined) // true 42 undefined
```

In a [persistent session](roadmap/runtime.md#script-declarations-on-the-global-object), a plain `var` also preserves an existing own property, including a getter or setter. Deleting or replacing global bindings preserves the VM’s internal intrinsics, direct `eval` identity checks and the hidden global receiver for top-level `this`.

Use [`Object.hasOwn`](tests/cli/object_queries.py) to check whether an object defines a property itself. It works even when the object has no prototype or has its own method named `hasOwnProperty`. Checking a getter this way never calls it.

```js
const defaults = { fare: 40 }
const ticket = { __proto__: defaults, get total() { return this.fare + 2 } }
console.log("fare" in ticket, Object.hasOwn(ticket, "fare")) // true false
console.log(defaults.isPrototypeOf(ticket), ticket.hasOwnProperty("total")) // true true
console.log(ticket.propertyIsEnumerable("total"), ticket.total) // true 42
```

`Object.is` compares two values without converting them. It considers two `NaN` values equal and distinguishes `0` from `-0`.

[`Object.create(parent)`](roadmap/runtime.md#prototype-reads-and-creation) creates an object that inherits from `parent`. Pass `null` to create an object without inherited properties. Supply [property descriptors](roadmap/runtime.md#defining-multiple-properties) as the second argument to define own properties on the new object.

```js
const station = { get fare() { return this.zones * 2 } }
const route = Object.create(station)
route.zones = 21
console.log(route.fare, Object.getPrototypeOf(route) === station) // 42 true

const transfers = Object.create(null)
transfers.constructor = "Museum"
console.log(transfers.constructor, Reflect.getPrototypeOf(transfers)) // Museum null
```

`Reflect.getPrototypeOf` requires an object. `Object.getPrototypeOf` also accepts primitives other than `null` and `undefined`. For example, `Object.getPrototypeOf("abc")` returns the shared String prototype.

Use [`Object.setPrototypeOf`](roadmap/runtime.md#prototype-changes) to change where an object looks for inherited properties. The method returns the object. `Reflect.setPrototypeOf` reports success as a Boolean. For example, switching fares keeps the route’s own zone count. The final call would create a cycle, so it returns `false`.

```js
const weekday = { rate: 10 }
const weekend = { rate: 7 }
const trip = Object.create(weekday)
trip.zones = 6
console.log(trip.zones * trip.rate) // 60
Object.setPrototypeOf(trip, weekend)
console.log(trip.zones * trip.rate) // 42
console.log(Reflect.setPrototypeOf(weekend, trip)) // false
```

[`Object.getOwnPropertyDescriptor`](roadmap/runtime.md#own-property-descriptors) returns a snapshot of one property. You can inspect a getter without calling it. Changing the original property later leaves the snapshot intact.

```js
let reads = 0
const parcel = {
  weight: 21,
  get postage() {
    reads++
    return this.weight * 2
  }
}
const weight = Object.getOwnPropertyDescriptor(parcel, "weight")
const postage = Reflect.getOwnPropertyDescriptor(parcel, "postage")
console.log(weight.value, weight.writable) // 21 true
console.log(reads) // 0
console.log(postage.get.call(parcel), reads) // 42 1
parcel.weight = 30
console.log(weight.value, parcel.weight) // 21 30
```

Both methods return `undefined` for an inherited or missing property. `Reflect.getOwnPropertyDescriptor` requires an object. The Object method can also inspect primitives such as `"abc"`, whose property `"1"` has the read-only value `"b"`.

[`Object.getOwnPropertyDescriptors`](roadmap/runtime.md#bulk-property-descriptors) takes a snapshot of every own property in one call. An array includes a hidden `length` and can have Symbol keys. A hole has no descriptor.

```js
const tracking = Symbol("tracking")
const route = ["Depot", , "Museum"]
route[tracking] = 42
const stops = Object.getOwnPropertyDescriptors(route)
route.length = 0
console.log(stops.length.value, stops.length.enumerable) // 3 false
console.log(1 in stops, stops[2].value, stops[tracking].value) // false Museum 42
```

Each descriptor is a fresh object. A property holding an object still points to that object. Bulk inspection of `Array.prototype` and `Function.prototype` reports `Unsupported` while some of their properties are pending.

[`Object.defineProperty`](roadmap/runtime.md#defining-a-property) creates a property or changes its descriptor. New properties default to non-enumerable and non-configurable. A new data property is also read-only unless you request `writable: true`.

```js
const ticket = { fare: 40 }
Object.defineProperty(ticket, "fee", { value: 2 })
Object.defineProperty(ticket, "total", {
  enumerable: true,
  get() { return this.fare + this.fee }
})
console.log(ticket.total) // 42
console.log(Reflect.defineProperty(ticket, "fee", { value: 5 })) // false
ticket.fare = 50
console.log(ticket.total) // 52
```

`Object.defineProperty` returns the target or throws on rejection. `Reflect.defineProperty` returns a boolean for the same operation. Both throw for invalid descriptors, such as one combining `value` with `get`.

[`Object.defineProperties`](roadmap/runtime.md#defining-multiple-properties) reads and validates the whole collection before it starts defining properties. You can use the same collection with `Object.create`. This example copies a getter and a hidden property without calling the getter during the copy.

```js
const cart = Object.create(null, {
  price: { value: 21, writable: true },
  total: { enumerable: true, get() { return this.price * 2 } }
})
const copy = Object.defineProperties({}, Object.getOwnPropertyDescriptors(cart))
copy.price = 25
console.log(cart.total) // 42
console.log(copy.total) // 50
console.log(copy.propertyIsEnumerable("price")) // false
```

Use [`Reflect.get` and `Reflect.set`](roadmap/runtime.md#reflect-property-access) when an accessor on one object should work with data on another. Here the setter updates `order` and the getter reads the new price from it.

```js
const prices = {
  get total() { return this.base + this.fee },
  set total(amount) { this.base = amount - this.fee }
}
const order = { fee: 2 }
console.log(Reflect.set(prices, "total", 42, order)) // true
console.log(order.base, Reflect.get(prices, "total", order)) // 40 42

const copy = Object.create(order)
console.log(Reflect.deleteProperty(copy, "base")) // true
console.log(Reflect.has(copy, "base"), copy.base) // true 40
```

`Reflect.has` searches the prototype chain without calling a getter. `Reflect.deleteProperty` only removes own properties, so deleting `copy.base` leaves the inherited price visible. Both `set` and `deleteProperty` return `false` when a descriptor prevents the change, even in strict code.

Use [`Object.keys`, `Object.values` and `Object.entries`](roadmap/runtime.md#enumeration-and-assignment) for enumerable properties with string keys. `Object.assign` copies enumerable Symbol properties too. Here each fare goes through a setter, while the route is copied directly.

```js
const fare = { adult: 20, child: 2 }
const route = Symbol("route")
fare[route] = "North"

const tally = {
  total: 0,
  set adult(price) { this.total += 2 * price },
  set child(price) { this.total += price }
}
Object.assign(tally, fare)
console.log(tally.total, tally[route]) // 42 North
console.log(Object.keys(fare).length, Reflect.ownKeys(fare).length) // 2 3

const rows = Object.entries(fare)
console.log(rows[0][0], rows[0][1]) // adult 20
```

Use [`Object.fromEntries` and `Object.groupBy`](roadmap/runtime.md#objectfromentries-and-objectgroupby) to turn pairs into a lookup table and collect items by key. Each group keeps its items in the order they arrived.

```js
const fares = Object.fromEntries([["adult", 20], ["child", 2]])
const tickets = Object.groupBy(["adult", "child", "adult"], kind => kind)
console.log(tickets.adult.length * fares.adult + tickets.child.length * fares.child) // 42
```

The fare table inherits from `Object.prototype`. The groups have a null prototype, so even a ticket named `constructor` can have its own group. Both methods accept Symbol keys.

Use `Reflect.ownKeys` to include hidden properties and Symbols. `Object.getOwnPropertyNames` returns just the string keys and `Object.getOwnPropertySymbols` returns just the Symbols. All three list keys without calling getters.

[`Object.prototype.toLocaleString`](roadmap/runtime.md#object-prototype-methods) calls the receiver’s current `toString` method. For example, a receipt can describe itself using the fare it inherits.

```js
const trip = { fare: 21 }
const receipt = Object.create(trip)
receipt.tickets = 2
receipt.toString = function () {
  return this.tickets + " tickets for " + this.total
}
receipt.__defineGetter__("total", function () {
  return this.fare * this.tickets
})
console.log(receipt.toLocaleString()) // 2 tickets for 42
```

The shell supports the legacy `__proto__` accessor and the getter and setter helpers used by older scripts. For new code, `Object.defineProperty` gives explicit control over the descriptor, and `Object.getPrototypeOf` works even when an object has its own property called `__proto__`.

Use [`Object.seal` and `Object.freeze`](roadmap/runtime.md#object-integrity) to control which parts of a record may change. A sealed order can still change its ticket count. Freezing the order locks that count too.

```js
const order = Object.seal({ tickets: 1, fare: 21 })
order.tickets = 2
console.log(Reflect.set(order, "discount", 5)) // false
Object.freeze(order)
console.log(Reflect.set(order, "tickets", 3)) // false
console.log(Object.isFrozen(order), order.tickets * order.fare) // true 42
```

Both operations are shallow. An object stored in a property keeps its own rules. Use `Object.preventExtensions` to block additions while leaving existing descriptors alone. The [runtime notes](roadmap/runtime.md#object-integrity) cover arrays, setters, primitive arguments and limits on built-in prototypes.

[Functions can carry properties](roadmap/engine.md#guest-function-properties), including Symbol keys. Here the counter keeps its private state after its label is copied and deleted.

```js
function makeCounter(start) {
    const next = () => ++start
    next.label = "tickets"
    return next
}

const issue = makeCounter(40)
const info = { ...issue }
delete issue.label
console.log(info.label, issue(), issue()) // tickets 41 42
```

A function’s [`length`](roadmap/engine.md#function-length) counts the parameters before the first default or rest parameter. For example, `function send(message, retries = 2, ...tags) {}` has length `1`. Passing more arguments leaves that count unchanged. Assignment cannot change the initial `length`, and object spread skips it. Deleting it normally exposes `Function.prototype.length`, which starts at `0`.

The counter also shows how a function gets its [`name`](roadmap/engine.md#function-names). The arrow is created as `next`, so `issue.name` is still `"next"` after the function changes hands. An explicit function name takes precedence over an inferred one. A computed method uses the converted key. For example, the method at `Symbol("work")` gets the name `"[work]"`. Like `length`, `name` starts out read-only and non-enumerable, and you can delete it.

Use [`call`](tests/cli/function_call.py) to run a function with a specific `this` value. The remaining arguments go to the function in order. Here the same method reads prices from two different objects.

```js
const ticket = {
    price: 40,
    total(fee) { return this.price + fee }
}
const pass = { price: 15 }
console.log(ticket.total(2))            // 42
console.log(ticket.total.call(pass, 2)) // 17
```

Strict functions receive exactly the value you pass. A non-strict function uses the global object for `null` or `undefined` and wraps other primitives. An arrow keeps the `this` it captured.

Use [`apply`](roadmap/runtime.md#functionprototypeapply) when the arguments are already in an array or another object with a `length`. The engine reads the length once, then looks up each index in order. A getter can change what a later lookup finds.

```js
function total(price, fee) {
    return price + fee - this.discount
}
const order = { 0: 40, 1: 5, length: 2 }
console.log(total.apply({ discount: 3 }, order)) // 42
```

A missing, `null` or `undefined` list passes no arguments. Other primitive lists throw `TypeError`.

The [Reflect methods](roadmap/runtime.md#reflect-calls-and-construction) take the function as their first argument. Both require a list object. `Reflect.apply` calls a function with the receiver you supply. `Reflect.construct` creates a new receiver and lets you choose its prototype through a third argument.

```js
function Ticket(price) {
    this.price = price
    this.kind = new.target.name
}
function DayPass() {}
DayPass.prototype.total = function (fee) {
    return this.price + fee
}

const pass = Reflect.construct(Ticket, [40], DayPass)
console.log(pass.kind, pass instanceof DayPass)       // DayPass true
console.log(Reflect.apply(pass.total, pass, [2]))     // 42
```

`Ticket` runs the constructor body. `DayPass` supplies `new.target` and the prototype that holds `total`. Omitting the third argument gives the same result as `new Ticket(40)`.

Use [`bind`](roadmap/runtime.md#functionprototypebind) to save a receiver and some leading arguments for later calls. The function keeps a reference to the account, so the next quote reflects a change to the discount.

```js
function price(fee, fare) {
    return fare + fee - this.discount
}
const account = { discount: 3 }
const quote = price.bind(account, 5)
console.log(quote(40)) // 42
account.discount = 4
console.log(quote(40)) // 41
```

Binding again adds more arguments and keeps the original receiver. If the target is a constructor, `new` uses the saved arguments and creates a fresh receiver. For example, `const First = Ticket.bind(null, 1)` lets `new First()` construct ticket 1 using the `Ticket` function below.

Use [`new`](tests/cli/constructors.py) with an ordinary function to create an object. The function receives the new object as `this`. Each ordinary function has an initial [`prototype`](roadmap/engine.md#constructor-prototypes) whose `constructor` property points back to the function. Replacing the prototype affects future instances. Existing instances keep their original parent.

```js
function Ticket(number) {
    if (!new.target) return new Ticket(number)
    this.number = number
}
Ticket.prototype.price = 40
const first = new Ticket(1)
Ticket.prototype = { price: 42 }
const second = Ticket(2)
console.log(first.constructor === Ticket, first.price, second.price) // true 40 42
console.log(first instanceof Ticket, second instanceof Ticket)        // false true
```

Inside `new Ticket(1)`, [`new.target`](roadmap/engine.md#new-target) is `Ticket`. Calling `Ticket(2)` directly gives it `undefined`, so the guard creates an instance for the caller. Parameter defaults, arrows and direct `eval` can read the same target. Using `new.target` outside a function is a syntax error, including in a top-level arrow.

An explicit object return replaces the new instance. A primitive return leaves it in place. Arrows and concise methods reject `new` with a `TypeError` even if you assign them a `prototype`. Construction still reports `Unsupported` for a saved engine exception used as a prototype.

The first ticket still inherits its `constructor` from the original prototype. [`instanceof`](roadmap/engine.md#instance-checks) looks for the **current** `Ticket.prototype` in each ticket’s parent chain, so only the second ticket matches. An object can define its own test with `Symbol.hasInstance`. The method receives the left operand and the operator converts its result to a boolean.

```js
const Even = {
    [Symbol.hasInstance] (value) {
        return typeof value === "number" && value % 2 === 0
    }
}
console.log(42 instanceof Even, 43 instanceof Even) // true false
```

`Object(value)` and `new Object(value)` can [wrap a Number, Boolean, BigInt, String or Symbol](tests/cli/boxing.py). Each call creates a fresh object. You can attach properties and retrieve the original primitive with `valueOf()`. The wrapper itself is truthy even when it holds `false`.

```js
const count = Object(40n)
count.unit = "pears"
console.log(count + 2n, count.unit)       // 42n pears
console.log(count.valueOf() === 40n)      // true
console.log(Object(false) ? "yes" : "no") // yes
```

You can [read properties and call methods](tests/cli/receivers.py) directly on these five primitives. For example, `"cat"[1]` returns `"a"` and `(0).constructor(42n)` returns the Number `42`. A strict method sees the primitive as `this`. A non-strict method gets a fresh wrapper for each call. To keep a property you add, save an explicit wrapper with `Object(value)`. Assigning a new data property directly to a primitive has no effect in non-strict code and throws `TypeError` in strict code.

The global names `Number`, `Boolean`, `BigInt` and `String` are planned for the [standard library](roadmap/steps/06-library.md).

A [boxed string](roadmap/engine.md#string-exotic-objects) counts UTF-16 code units. In the example below the globe occupies two positions. The indices inside the string and its `length` are read-only. You can add other properties, including indices beyond the end, without changing the string.

```js
const label = Object("A🌍")
console.log(label.length)            // 3
console.log(label[1] + label[2])     // 🌍
label[3] = "!"
console.log(label + label[3])        // A🌍!
```

An ordinary object can supply a [number or a property key](tests/cli/conversion.py). Here the assignment calls `crate.toString()` to choose the key `"pears"`. Multiplication calls `crate.valueOf()` to get the weight of one crate. The example prints `42`.

```js
const crate = Object()
crate.kg = 21
crate.valueOf = function () { return this.kg }
crate.toString = () => "pears"
const shipment = Object()
shipment[crate] = 2
console.log(shipment.pears * crate)
```

An object can define a [`Symbol.toPrimitive` method](tests/cli/symbols.py). It receives one hint. Addition passes `"default"`, multiplication passes `"number"` and a computed key passes `"string"`. A present, non-nullish hook must be callable and return a primitive. Otherwise conversion throws `TypeError`.

If the hook is missing, `undefined` or `null`, arithmetic tries `valueOf` first and computed keys try `toString` first. If the first method is missing, is uncallable or returns another object, the engine tries the other method. If neither produces a primitive, the operation throws a catchable `TypeError`. A thrown exception stops conversion immediately. Arrays, functions and arguments objects can supply custom conversion methods. Default string conversion for arrays and functions is pending.

Two calls to `Symbol("score")` produce distinct keys. Use `Symbol.for("score")` to share a key across scripts in one agent. A [conversion hook](tests/cli/symbols.py) can return that key directly.

```js
const score = Symbol.for("score")
const player = Object()
player[score] = 42
const key = Object()
key[Symbol.toPrimitive] = hint => hint === "string" ? score : 0
console.log(player[key], player[Object(score)]) // 42 42
console.log(score.description, Symbol.keyFor(score)) // score score
```

`Symbol.keyFor` returns `undefined` for local and well-known Symbols. The shell displays `Symbol("x")` as `Symbol(x)`. Implicit string conversion and `new Symbol()` throw `TypeError`. All 13 [well-known Symbols](src/value/symbol.npk) in the project's ECMAScript edition are available as keys. The engine uses `Symbol.toPrimitive` during conversion, `Symbol.toStringTag` for object tags, `Symbol.hasInstance` for `instanceof` and `Symbol.iterator` for iteration and spread. Other well-known Symbol protocols are still planned.

```js
const basket = Object()
basket[Symbol.toStringTag] = "Basket"
console.log(basket.toString()) // [object Basket]
delete basket[Symbol.toStringTag]
console.log(basket.toString()) // [object Object]
```

An inherited tag also works. A non-string tag leaves the built-in label in place. Shell output for an ordinary object remains `[Object]` and never calls a tag getter.

Assigning an ordinary object to an [array’s length](tests/cli/rest.py) converts it twice. Both calls can run guest code. In this example the first call returns 1 and the second returns 2. The write throws `RangeError` and the catch prints the unchanged length of 3.

```js
function resize(...items) {
    let size = Object(), calls = 0
    size.valueOf = () => ++calls
    try {
        items.length = size
    } catch {
        console.log(items.length)
    }
}
resize(10, 20, 30)
```

The [station demo](examples/stations.js) uses two optional checks to decide when to take a sample.

```js
const value = stations[name]?.calibrate?.(samples[used++])
console.log(name + " = " + (value ?? "offline"))
```

If the station or its calibration method is missing, the sample counter stays put. The method gets the station as `this`. A reading of zero is valid, so `??` keeps it. Run `build/O2/npkjs examples/stations.js` to see four station lookups consume two samples.

The `in` operator checks the prototype chain. A property counts as present even when its value is `undefined`. The `delete` operator removes an own property, which can reveal an inherited value.

```js
const item = Object()
Object.prototype.cost = 42
item.cost = undefined
console.log("cost" in item)  // true
delete item.cost
console.log(item.cost)       // 42
delete Object.prototype.cost
console.log("cost" in item)  // false
```

Deleting a non-configurable property returns `false` in sloppy code and throws a `TypeError` in strict code. In sloppy code, [`delete name`](tests/cli/delete_names.py) succeeds for a missing name or a configurable binding. A local declaration or a new script `var` stays in place and returns `false`. Strict code rejects this syntax.

```js
let price = 42
function quote() {
    const read = () => price
    eval("var price = 7")
    console.log(read())        // 7
    console.log(delete price)  // true
    console.log(read())        // 42
}
quote()
```

The direct `eval` creates a temporary local binding. Once deleted, the same closure sees the outer price again.

An [arrow](tests/cli/arrows.py) keeps `this` and `arguments` from its enclosing scope. Here the outer function returns before the addition runs.

```js
function build(...items) {
    return (items[0])(20)
}
const add = build(function () {
    return extra => this[1] + arguments[0] + extra
}, 19)
add(3)
```

The result is `42`. An expression body returns its value. Use `return` inside a block body. The [temperature converter](examples/pipeline.js) combines both forms to build reusable pipelines from small functions.

In this non-strict example, `with` lets the returned arrow use the rest array’s `length` even after `stack` has returned. Shortening the array removes the item just read.

```js
function stack(...items) {
    with (items) {
        return () => {
            if (!length) return
            const item = items[length - 1]
            --length
            return item
        }
    }
}
const pop = stack("first", "second")
console.log(pop())
console.log(pop())
```

The output is `second` followed by `first`. Strict code rejects `with` during parsing. The [current lookup rules](roadmap/runtime.md#object-environments) cover `length`, named data properties on arrays and arguments objects, outer bindings and the initial array exclusions. A direct `eval` also searches enclosing `with` statements. General objects and custom `Symbol.unscopables` are pending.

`throw` passes a value to the nearest active `catch`, even across a function call. The [order demo](examples/orders.js) uses this to reject an order without stopping the queue. Try this smaller example with `build/O2/npkjs -p`.

```js
function reserve(quantity) {
    if (quantity > 7) throw quantity - 7
    return quantity
}
try {
    reserve(10)
} catch (shortfall) {
    "Need " + shortfall + " more"
}
```

The result is `Need 3 more`. You can also catch runtime errors such as BigInt division by zero. Use `catch { … }` to handle a failure without naming it. Runtime error objects retain their identity and original stack when rethrown. Reading error properties from JavaScript is still pending.

The [checkout demo](examples/checkout.js) reserves stock for each item in a basket. The first basket requests 4 items and then 8 from a stock of 10. When the second request fails, `finally` restores all 10 before `catch` reports the shortage. The next basket buys 9. Cleanup also runs on `return`, `break` and `continue`. A return or throw from `finally` replaces the pending result. A resource limit stops the run immediately, even during cleanup.

## Trace a script

The [ticket demo](examples/tickets.js) closes each request in `finally`. It skips a cancelled request and stops when it encounters a duplicate ticket. Trace the run to see both labelled transfers and the caught exception.

```sh
build/O2/npkjs --trace 256 examples/tickets.js 2>build/tickets.jsonl
# Duplicate ticket = 42
# Requests closed = 4
grep '"flow"' build/tickets.jsonl
tail -1 build/tickets.jsonl
```

The summary counts 187 instructions, 20 branches and five handler entries. The four visits to `Finally` show `normal`, `transfer`, `normal` and `transfer`. The `Catch` entry points back to the instruction that threw ticket 42.

`--trace N` writes up to 65,536 [instruction records](roadmap/runtime.md#execution-traces) to stderr as JSON lines. Use `--trace 0` for just the summary. Execution continues after the trace fills. Script output stays on stdout.

## Inspect an error

Pass `--diagnostic-json` before the input to get [one JSON record](roadmap/runtime.md#structured-diagnostics) on stderr for a located failure. A successful run produces no diagnostic. Without the flag you get the usual single line of text.

```sh
build/O2/npkjs --diagnostic-json -p 'function read(){return missing} read()'
```

The command exits 1. The `ReferenceError` points to `missing` at column 24. The first frame names `read` and the second points to the script's call at column 37. The record includes UTF-16 columns and byte spans. For a failure in generated code, look for a source label such as `<eval:1>` or `<Function:2>`. Generated spans use UTF-16 code units and each frame identifies its own source. The shell keeps up to 16 frames, innermost first, and sets `truncated` when it omits callers. With `--stats` the counters follow on a separate line.

## Limit a run

Set options before the input. The defaults are **64 MiB of guest heap** and **67,108,864 work units**. Work includes literal conversions, bytecode and the cost of operations such as copying strings. Calls share these budgets. Scripts that can use `eval` or `Function` also have a 64 MiB limit on retained sources and compiled code. The VM allows 256 active call frames and 1,048,576 combined operand and reference slots. A strict `return f(x)` can replace its frame. A call in `return 1 + f(x)` keeps its frame for the addition. The work limit applies to both. Exceeding a limit reports `LimitError` and exits 6. Earlier output is preserved.

```sh
build/O2/npkjs --heap-bytes 4096 --work-limit 7 -p '1+2'
# 3
build/O2/npkjs --stats --gc-stress examples/operators.js
```

The first command uses exactly seven units. Two digits cost two units, four instructions cost four, and printing `3` costs one. Change the limit to six to stop before printing.

`--stats` appends a [JSON counter record](roadmap/runtime.md#resource-limits) to stderr. `--gc-stress` collects before each guest reservation to exercise the [collector](src/heap/collect.npk). The [accounting rules](roadmap/engine.md#work-accounting) exclude parser storage, native allocations and elapsed time. Use trusted scripts.

## Test the engine

Install curl and CPython 3.10–3.14 with pip on a glibc system. Run `scripts/test.sh` to build and check both `-O0` and `-O2`. The first run downloads the pinned Unicode properties, Test262 archive and a hashed PyYAML wheel. The [Test262 parser checks](tests/test262/README.md) cover 116 variants from 65 upstream files. Each build must accept 49 scripts and report 67 syntax errors at the expected byte positions. Each error also has a repaired script that must parse. The [execution checks](tests/test262/README.md#script-execution) revisit seven of those variants. Four raw hashbang scripts run to completion. Three invalid scripts must stop during parsing. Separate repaired controls must reach their `throw` statements.

The execution selection leaves 103,965 variants pending. The standard Test262 harness still needs object operations that npkjs lacks. Separate synthetic scripts test harness order, shared globals and isolation without counting toward Test262 coverage.

The suite checks [byte I/O](tests/seed.npk), [identifier properties for every code point](tests/unit/identifiers.npk), [tokens, syntax trees and bytecode](tests/unit/core.npk), [CLI behavior](tests/cli/check.py) and [generated arithmetic and conversion cases](tests/cli/arithmetic.py). These include exact rounding ties and their neighbours near zero and the largest finite value, plus 11,319 powers checked against exact integer, rational or high-precision decimal results.

The [heap tests](tests/unit/heap.npk) keep 4,097 references alive while storage grows, then release and reuse alternating slots. They check that stale handles fail and that a refused allocation leaves the byte counts intact. The [string tests](tests/unit/guest_strings.npk) cover slicing, joining, interning and stale constants. A separate CLI check sends all 65,536 UTF-16 units through the output encoder.

The [collector tests](tests/unit/collection.npk) check every directed graph and root set on three objects. They also build a chain 32,768 links deep and a group of 8,192 objects with cycles. The [literal checks](tests/unit/literals.npk) also collect a script-created object before inspecting its keys and descriptors.

The global receiver, built-in functions and guest functions use [ordinary object storage](src/object/ordinary.npk). The [read](tests/unit/ordinary_tests.npk) and [write](tests/unit/property_sets.npk) tests check key order, shadowing and prototype cycles. The [accessor tests](tests/unit/accessors.npk) run inherited getters and setters through JavaScript member expressions. They check which object becomes `this`, which value survives a postfix update and which objects remain live after detaching a prototype. The [realm tests](tests/unit/realms.npk) change a built-in’s properties, call it through an alias and check that another live session keeps its original properties. The [integrity tests](tests/cli/integrity.py) cover strict and non-strict writes, descriptor changes and saved methods. The [Reflect tests](tests/cli/reflect_calls.py) cover array-like inputs, bound constructors and explicit new targets. The [iterator tests](tests/cli/object_iterables.py) check entry order, grouping, key conversion and cleanup when a callback throws.

With Node.js installed, run `python3 -B tests/unit/property_model.py` to compare 6,075 cases per build against `Reflect.has`, `Reflect.get`, `Reflect.set` and `Reflect.deleteProperty`. The [probe](tests/unit/propertyprobe.npk) checks the selected receiver and arguments, then inspects the properties left on each object.

Run `python3 -B tests/unit/descriptor_model.py` to compare 66,402 transitions per build against `Reflect.defineProperty`. The probe checks the [descriptor validator](src/object/descriptor.npk) and the actual stored property after each operation, including refusals and exceptions. It forces collection before each guest reservation.

The [closure tests](tests/unit/closures.npk) exercise the VM’s binding records directly. They keep a counter alive after its defining scope exits, share updates between sibling closures and give each loop iteration its own captured `let` bindings. The [call tests](tests/unit/calls.npk) verify bytecode after the parse tree is gone and retry after every allocation refusal in a program with escaped loop closures.

The [resource tests](tests/limits/budgets.npk) sweep every work allowance from 0 to 121 for a program combining Unicode, BigInts, signed zero and comparison. Run `python3 -B tests/limits/replay.py` after the suite to reproduce the [milestone 03 checkpoint](roadmap/verification.md#values-and-heap-checkpoint).

The [allocation tests](tests/unit/allocation.npk) force collection before every guest allocation in `'a' + 1 + ('b' + 'c')`. They check the result `a1bc`, then fail each reservation in turn and check the error location and cleanup. An [optional memory test](roadmap/verification.md#heap-teardown) repeats teardown under a process memory limit.

Run `python3 -B tests/unit/bigint_model.py` for an optional [comparison with Python integers](tests/unit/bigint_model.py). It checks both builds on 15,667 cases, including signed division, shifts, powers, bitwise operations, width truncation and output in bases 2 through 36.

For an optional [session comparison](tests/cli/session_matrix.py) with a local Node.js that supports `vm.constants.DONT_CONTEXTIFY`, run `python3 -B tests/cli/session_matrix.py`. It checks 39,820 sequences of seven scripts on each build. The [global property cases](roadmap/verification.md#persistent-global-properties) include 2,048 sequences of declarations and changes, 1,024 sequences with eval and 864 sequences across all eleven [built-in realm globals](roadmap/verification.md#built-in-realm-global-bindings). Other groups include 768 assignments and updates on data properties, 128 method calls, 1,008 accessor cases, 256 sequences for property presence and deletion, 576 for name deletion, 720 for optional chains with inherited getters, 256 for console bindings and methods, 128 for array length conversion, 96 for wrapper prototypes, 240 for boxed strings, 512 for primitive receivers with inherited accessors, 64 for Symbol identities, 224 for conversion getters, 52 for well-known keys, 512 for tag getters, 512 for object data properties, 384 for methods and accessors defined in JavaScript, 384 for object spread, 512 for array literals, 512 for array properties, 512 for array descriptors, 512 for prototype changes, 1,024 for objects inheriting from arrays, 512 for array iterators, 512 for array spread, 512 for String iterators, 512 for function properties, 512 for function lengths, 512 for function names, 512 for constructor prototypes, 512 for guest construction, 512 for `new.target` across calls, 512 for `instanceof` after prototype and method changes, 512 for properties on escaped arguments objects, 1,536 for changes to arguments descriptors, 512 for `arguments.callee`, 512 for `arguments[Symbol.iterator]`, 744 for Object queries, 640 for prototype reads and changes to the `Reflect` binding, 512 for prototype changes, 1,024 for single-property snapshots, 1,024 for bulk snapshots, 1,024 for single-property definitions, 1,024 for bulk definitions, 1,024 for Reflect property access, 512 for enumeration, 512 for assignment, 512 for locale delegation, 512 for the prototype accessor, 512 for legacy accessor methods, 1,536 for object integrity, 1,024 each for `Reflect.apply` and `Reflect.construct`, 512 each for `Object.fromEntries` and `Object.groupBy`, 256 for [spread calls and construction](roadmap/verification.md#spread-arguments), 256 for [`for…of` loops](roadmap/verification.md#for-of-loops-and-iteratorclose), 256 for [`for…in` loops](roadmap/verification.md#for-in-loops-and-enumerateobjectproperties), and 544 each for `Function.prototype.call`, `Function.prototype.apply` and `Function.prototype.bind`. Each of these three groups includes 32 sequences with an intrinsic or a bound function as a getter or setter. The probe uses independent ECMAScript checks for [32 strict getter receivers](roadmap/verification.md#object-tags), [44 observations of hidden arguments properties](roadmap/verification.md#bulk-property-descriptors) and [60 rejected global functions](roadmap/verification.md#built-in-realm-global-bindings) where Node.js v22.22.1 differs. The probe collects between scripts and before guest reservations.

The [trace model](tests/cli/trace_model.py) independently evaluates 1,200 generated programs in the CLI suite. It checks each result or throw, every branch decision and the order of handler entries and resumptions. To replay a seed, run `python3 -B tests/cli/trace_model.py build/O2/npkjs 411000`. See [trace verification](roadmap/verification.md#execution-traces) for the failure files.

With Node.js installed, `python3 -B tests/unit/coercion_model.py` compares 14 [conversion results](tests/unit/coerceprobe.npk) per input for 3,540 UTF-16 strings. These include every midpoint for clamping a byte, strings containing unpaired surrogates and large signed numbers.

After the suite passes, `python3 tests/cli/differential.py` optionally compares both builds with a locally installed Node.js. It checks 512 console cases, 672 ordinary object conversions, 636 primitive boxing cases, 352 explicit numeric conversions, 1,612 String wrapper cases, 1,700 primitive receiver cases, 1,200 Symbol cases, 974 conversion hook cases, 1,264 object tag cases, 1,472 object literal cases, 2,688 method and accessor cases, 1,792 object spread cases, 2,560 array literal cases, 2,048 array property cases, 1,536 array prototype and constructor cases, 1,088 cases for array inheritance and identification, 960 array iterator cases, 1,024 array spread cases, 768 String iterator cases, 1,280 function property cases, 1,920 function length cases, 1,536 function name cases, 1,536 constructor prototype cases, 1,024 guest construction cases, 1,024 `new.target` cases, 2,048 `instanceof` cases, 1,024 cases for properties on arguments objects, 640 for `arguments.callee`, 640 for arguments iterators, 1,024 guest and 640 native cases for `Function.prototype.call`, 1,024 guest and 160 native cases for `Function.prototype.apply`, 768 guest and 320 native cases for `Function.prototype.bind`, 1,024 own property queries, 256 identity and prototype checks, 1,024 prototype reads, 512 object creations, 2,048 prototype changes, 384 cycle and same-parent checks, 384 deletions of array iterator methods, 1,152 descriptor reads, 512 descriptor key conversions, 2,048 bulk snapshots, 2,048 property definitions, 1,024 descriptor conversions, 1,536 indexed definitions, 1,024 bulk definitions, 1,024 changes during descriptor reads, 512 bulk length conversions, 512 Reflect key conversions, 1,024 Reflect receiver cases, 512 Reflect length conversions, 1,024 own key lists, 1,024 changes during enumeration, 1,024 assignment effects, 1,024 locale delegation cases, 1,024 prototype accessor cases, 1,024 legacy accessor cases, 3,072 integrity cases, 1,024 Reflect calls, 2,048 Reflect constructions with guest functions, 1,024 Reflect constructions with native functions, 512 `Object.fromEntries` cases, 2,048 `Object.groupBy` cases, 1,152 iterator cleanup cases, 2,816 script declaration cases, 1,488 implicit global cases, 2,042 eval global declaration cases, 1,208 built-in global cases, 1,101 binding cases, 1,280 expression branches, 1,255 statement cases, 1,020 call cases, 1,000 defaults, 1,000 rest cases, 128 indexed edits, 768 array length conversions, 384 nested assignments, 1,177 `arguments` cases, 2,088 receiver cases, 640 optional chains, 1,920 arrow cases, 1,312 exception cases, 1,920 `finally` cases, 2,000 `with` cases, 576 named array lookups in `with`, 512 `callee` lookups in `with`, 1,216 non-string `eval` cases, 1,024 string `eval` cases, 1,288 name lookups, 1,608 declaration cases, 1,856 `Function` constructor cases, 768 object arguments to `Function`, 1,536 strict call cases, 593 [spread call and construct cases](roadmap/verification.md#spread-arguments), 443 [`for…of` cases](roadmap/verification.md#for-of-loops-and-iteratorclose) and 511 [`for…in` cases](roadmap/verification.md#for-in-loops-and-enumerateobjectproperties) under forced collection for matching results, output order and error classes. Twenty-seven results differ from Node.js v22.22.1. The comparison checks [two finalizers](roadmap/verification.md#finalizer-results), [one strict assignment](roadmap/verification.md#eval-name-lookup), [three declaration cases](roadmap/verification.md#eval-declarations), [one computed key](roadmap/verification.md#ordinary-object-conversion), [three saved array bindings](roadmap/verification.md#a-saved-with-binding), [two array lengths](roadmap/verification.md#array-length-conversion), [one exhausted iterator](roadmap/verification.md#array-iterators), [three restricted assignments](roadmap/verification.md#arguments-callee), [two array integrity cases](roadmap/verification.md#object-integrity), [three iterator step failures](roadmap/verification.md#objectfromentries-and-objectgroupby), [two global property cases](roadmap/verification.md#shell-implicit-globals-and-eval-declarations) and [four direct `eval` calls with spread arguments](roadmap/verification.md#spread-arguments) separately against ECMAScript. The suite covers primitive comparisons, shifts, BigInt operations and special powers, plus 3,000 arithmetic expressions, 94 identifier cases, 322 numeric spellings, 289 string and template cases, 1,017 expression syntax cases, 1,040 function expression syntax cases, 1,536 `new.target` syntax cases, 768 method and accessor signatures, 480 default parameter syntax cases, 512 rest signatures, 1,136 arrow syntax cases and 577 statement syntax cases. A [test-only reader](tests/unit/textprobe.npk) compares 1,200 raw and cooked UTF-16 values with Node.js. The script also compares the exact output bytes of 2,416 string expressions.

The same script checks decimal output on both sides of every positive, representable power of two. A [Number probe](tests/unit/numberprobe.npk) compares arithmetic, equality and decimal round trips on 2,624 pairs of binary64 values, including subnormals, infinities and NaNs. An independent rational model checks nondecimal output. The script also checks agreement between builds on 1,000 byte inputs.

## What we're building

1. **A JavaScript implementation** targeting [ECMAScript 2026](https://262.ecma-international.org/17.0/), with explicit source locations, a verifiable instruction stream and a tracing heap. [Test262](https://github.com/tc39/test262) and independent examples will measure coverage.
2. **A standalone runtime** with a familiar `-e` / `-p` CLI, ES modules, timers, streams, files, networking, workers and a test runner. Programs will request access to host resources explicitly. [Runtime contracts](roadmap/runtime.md) define where the API differs from Node.js, Deno and Bun.
3. **A compiler testbed** with reduced Nitpick reproducers, optimization comparisons and demos that use the [C toolchain](research/baseline.md). The engine must execute JavaScript itself. Reference runtimes belong in the test harness only.

## Contributing

Start at the [roadmap](roadmap/README.md). Work on a branch in this repository, add a test that can detect the change and open a pull request. GitHub requires a current, passing `gates` check before merge. [Verification](roadmap/verification.md) covers local reproduction and the checks planned for releases.

Licensed under [Apache-2.0](LICENSE). The [generated identifier tables](src/source/identifier_data.npk) incorporate data under the [Unicode License v3](src/source/UNICODE-LICENSE.txt).
