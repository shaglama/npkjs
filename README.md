# npkjs

[![CI](https://github.com/shaglama/npkjs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/shaglama/npkjs/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**npkjs is an experimental JavaScript engine and command-line runtime written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick).** The goal is a single static executable for x86-64 Linux that can run a script, start a REPL, load modules and serve HTTP. The parser, bytecode interpreter, garbage collector and event loop will all exercise the Nitpick compiler.

**Status** · The [first milestone](roadmap/steps/01-shell.md) runs small JavaScript arithmetic programs. It accepts comments, a leading hashbang, Unicode whitespace, decimal integers, unary signs, addition, subtraction, multiplication, parentheses, semicolon-separated expressions and single-argument `console.log`. The engine parses the entire script, verifies its bytecode and executes it without another JavaScript runtime.

The scanner recognizes Unicode identifier names and escapes. For example, `\u0063onsole.l\u{6f}g(42)` prints `42`. Only the built-in `console.log` call is executable by name so far.

The scanner also recognizes [punctuators and the boundaries of regular expressions and template chunks](tests/unit/lexical.npk). The engine still reports division, regular expressions and templates as unsupported. Variables, strings, functions, modules and async I/O are ahead. See [progress](roadmap/STATUS.md) and the [implementation plan](roadmap/README.md). Both npkjs and its compiler are experimental. Use trusted inputs.

## Build and run

Use x86-64 Linux, Git, Bash, standard GNU utilities including `timeout`, `flock` from util-linux, and **LLVM 20.1.8** with `llc`, `opt` and `ld.lld`. See [Nitpick's installation guide](https://github.com/alternative-intelligence-cp/nitpick/blob/2ab8d2c4b258d516400371dc8211d513b915d3cf/INSTALL.md).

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
printf 'console.log(6 * 7)' | build/O2/npkjs -
build/O2/npkjs --check examples/first.js
```

The current [subset](roadmap/runtime.md) requires semicolons between statements. It limits source to 1 MiB, nesting to 128 levels and each literal and intermediate result to the integer range −2,147,483,647 through 2,147,483,647. It preserves negative zero. Unsupported operations and out-of-range values produce diagnostics.

## Test the engine

Install curl and CPython 3.10–3.14 with pip on a glibc system. Run `scripts/test.sh` to build and check both `-O0` and `-O2`. The first run downloads the pinned Unicode properties, Test262 archive and a hashed PyYAML wheel. [Test262 discovery](tests/test262/README.md) checks the manifest and runner rules. All upstream variants remain pending.

The suite checks [byte I/O](tests/seed.npk), [identifier properties for every code point](tests/unit/identifiers.npk), [tokens, syntax trees and bytecode](tests/unit/core.npk), [CLI behavior](tests/cli/check.py) and [generated expressions](tests/cli/arithmetic.py). The optional `python3 tests/cli/differential.py` compares 3,000 expressions and 94 identifier cases against a locally installed Node.js and checks both builds on 1,000 byte inputs.

## What we're building

1. **A JavaScript implementation** targeting [ECMAScript 2026](https://262.ecma-international.org/17.0/), with explicit source locations, a verifiable instruction stream and a tracing heap. [Test262](https://github.com/tc39/test262) and independent examples will measure coverage.
2. **A standalone runtime** with a familiar `-e` / `-p` CLI, ES modules, timers, streams, files, networking, workers and a test runner. Programs will request access to host resources explicitly. [Runtime contracts](roadmap/runtime.md) define where the API differs from Node.js, Deno and Bun.
3. **A compiler testbed** with reduced Nitpick reproducers, optimization comparisons and demos that use the [C toolchain](research/baseline.md). The engine must execute JavaScript itself. Reference runtimes belong in the test harness only.

## Contributing

Start at the [roadmap](roadmap/README.md). Work on a branch in this repository, add a test that can detect the change and open a pull request. GitHub requires a current, passing `gates` check before merge. [Verification](roadmap/verification.md) covers local reproduction and the checks planned for releases.

Licensed under [Apache-2.0](LICENSE). The [generated identifier tables](src/source/identifier_data.npk) incorporate data under the [Unicode License v3](src/source/UNICODE-LICENSE.txt).
