# npkjs

[![CI](https://github.com/shaglama/npkjs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/shaglama/npkjs/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**npkjs is an experimental JavaScript engine and command-line runtime written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick).** The goal is a single static executable for x86-64 Linux that can run a script, start a REPL, load modules and serve HTTP. The parser, bytecode interpreter, garbage collector and event loop will all exercise the Nitpick compiler.

**Status** · The [shell](roadmap/steps/01-shell.md) runs small JavaScript arithmetic programs. It accepts comments, a leading hashbang, Unicode whitespace, integer literals, unary signs, addition, subtraction, multiplication, parentheses, expression statements and single-argument `console.log`. The engine parses the entire script, verifies its bytecode and executes it without another JavaScript runtime.

The scanner recognizes Unicode identifier names and escapes. For example, `\u0063onsole.l\u{6f}g(42)` prints `42`. Only the built-in `console.log` call is executable by name so far.

The scanner also recognizes [punctuators and regular expression boundaries](tests/unit/lexical.npk). The syntax checker handles [quoted strings and templates](tests/unit/strings.npk), including nested substitutions. It also checks [expression precedence](tests/unit/expressions.npk), assignment targets, calls, `new`, optional chains and spread in calls, arrays and data objects.

`--check` parses [statements](tests/unit/statements.npk) including blocks, declarations with simple names, ordinary function declarations with simple parameters, conditionals, loops, switches and exception handling. It checks labels, strict directives and conflicting bindings. Execution still uses the arithmetic and logging subset above. Destructuring, arrows, classes, regular expression validation, modules and async I/O are ahead. See [progress](roadmap/STATUS.md) and the [implementation plan](roadmap/README.md). Both npkjs and its compiler are experimental. Use trusted inputs.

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
```

The first run fetches the [pinned compiler](.github/ci/pins.env) and builds it in `.tools/`. Later runs verify and reuse it. Build products stay in `build/`. No sibling repositories are required.

Use `-e` to evaluate source, `-p` to print its result, `-` to read stdin or `--check FILE` to check syntax without running the script. Supply a mode or a filename explicitly.

```sh
build/O2/npkjs -e 'console.log((8 - 3) * -2)'
build/O2/npkjs -p '0x2a + 0b1_0 * 0o10 - 1_6'
# 42
printf 'console.log(6 * 7)' | build/O2/npkjs -
build/O2/npkjs --check examples/first.js
printf '%s\n' '`total: ${2 + 3}`' | build/O2/npkjs --check -
printf '%s\n' 'total = cart?.sum(...items) ?? 0' | build/O2/npkjs --check -
printf '%s\n' 'function first(xs) { for (const x of xs) return x }' | build/O2/npkjs --check -
printf 'console.log(6 * 7)\nconsole.log(8 - 3)\n' | build/O2/npkjs -
```

The [shell](roadmap/runtime.md) evaluates decimal, binary, octal and hexadecimal integers, including numeric separators. Execution currently requires literals and intermediate results in the range −2,147,483,647 through 2,147,483,647. The [VM](src/vm/run.npk) uses [tagged values](src/value/value.npk) and binary64 arithmetic, preserving negative zero. Division and remainder are available to [Number tests](tests/unit/values.npk) only.

`--check` also accepts well-formed [numeric literals](tests/unit/numbers.npk) outside that range, fractions, exponents, BigInts and legacy leading-zero forms in non-strict scripts. Executing those forms produces a diagnostic. Both modes support automatic semicolon insertion. For example, `1` followed by a newline and `+2` still forms a single expression. Source is limited to 1 MiB, with separate limits of 128 levels for expression and statement nesting.

## Test the engine

Install curl and CPython 3.10–3.14 with pip on a glibc system. Run `scripts/test.sh` to build and check both `-O0` and `-O2`. The first run downloads the pinned Unicode properties, Test262 archive and a hashed PyYAML wheel. The [Test262 parser checks](tests/test262/README.md) cover 116 variants from 65 upstream files. Each build must accept 49 scripts and report 67 syntax errors at the expected byte positions. Each error also has a repaired script that must parse. The runner has yet to evaluate upstream JavaScript.

The suite checks [byte I/O](tests/seed.npk), [identifier properties for every code point](tests/unit/identifiers.npk), [tokens, syntax trees and bytecode](tests/unit/core.npk), [CLI behavior](tests/cli/check.py) and [generated expressions](tests/cli/arithmetic.py). After the suite passes, `python3 tests/cli/differential.py` optionally compares both builds with a locally installed Node.js. It checks 3,000 arithmetic expressions, 94 identifier cases, 322 numeric spellings, 289 string and template cases, 1,017 expression syntax cases and 577 statement cases. A [test-only reader](tests/unit/textprobe.npk) compares 1,200 raw and cooked UTF-16 values with Node.js. A [Number probe](tests/unit/numberprobe.npk) compares arithmetic and equality on 2,624 pairs of binary64 values, including subnormals, infinities and NaNs. The script also checks agreement between builds on 1,000 byte inputs.

## What we're building

1. **A JavaScript implementation** targeting [ECMAScript 2026](https://262.ecma-international.org/17.0/), with explicit source locations, a verifiable instruction stream and a tracing heap. [Test262](https://github.com/tc39/test262) and independent examples will measure coverage.
2. **A standalone runtime** with a familiar `-e` / `-p` CLI, ES modules, timers, streams, files, networking, workers and a test runner. Programs will request access to host resources explicitly. [Runtime contracts](roadmap/runtime.md) define where the API differs from Node.js, Deno and Bun.
3. **A compiler testbed** with reduced Nitpick reproducers, optimization comparisons and demos that use the [C toolchain](research/baseline.md). The engine must execute JavaScript itself. Reference runtimes belong in the test harness only.

## Contributing

Start at the [roadmap](roadmap/README.md). Work on a branch in this repository, add a test that can detect the change and open a pull request. GitHub requires a current, passing `gates` check before merge. [Verification](roadmap/verification.md) covers local reproduction and the checks planned for releases.

Licensed under [Apache-2.0](LICENSE). The [generated identifier tables](src/source/identifier_data.npk) incorporate data under the [Unicode License v3](src/source/UNICODE-LICENSE.txt).
