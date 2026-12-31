# npkjs

[![CI](https://github.com/shaglama/npkjs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/shaglama/npkjs/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**npkjs is an experimental JavaScript engine and command-line runtime written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick).** The goal is a single static executable for x86-64 Linux that can run a script, start a REPL, load modules and serve HTTP. The parser, bytecode interpreter, garbage collector and event loop will all exercise the Nitpick compiler.

**Status** · The toolchain and the first compiler regression test work. The JavaScript executable is still to come. [Progress and next steps](roadmap/STATUS.md) distinguish shipped behavior from the [implementation plan](roadmap/README.md). Both the project and its compiler are experimental. Use trusted inputs.

## Try the build today

Use x86-64 Linux, Git, Bash, Python 3.10+, standard GNU utilities including `timeout`, `flock` from util-linux, and **LLVM 20.1.8** with `llc`, `opt` and `ld.lld`. See [Nitpick's installation guide](https://github.com/alternative-intelligence-cp/nitpick/blob/2ab8d2c4b258d516400371dc8211d513b915d3cf/INSTALL.md).

```sh
git clone https://github.com/shaglama/npkjs.git
cd npkjs
export LLVM_BIN=/usr/lib/llvm-20/bin  # change if installed elsewhere
scripts/test.sh
printf 'hello' | build/O2/seed
# [hello]
```

The first run fetches the [pinned compiler](.github/ci/pins.env) and builds it in `.tools/`. Later runs verify and reuse it. The [seed program](tests/seed.npk) checks that source bytes survive the trip through Nitpick, including a NUL, Windows line endings and a character outside the Unicode basic multilingual plane. Both `-O0` and `-O2` must give the same expected bytes. Build products stay in `build/`. No sibling repositories are required.

## What we're building

1. **A JavaScript implementation** targeting [ECMAScript 2026](https://262.ecma-international.org/17.0/), with explicit source locations, a verifiable instruction stream and a tracing heap. [Test262](https://github.com/tc39/test262) and independent examples will measure coverage.
2. **A standalone runtime** with a familiar `-e` / `-p` CLI, ES modules, timers, streams, files, networking, workers and a test runner. Programs will request access to host resources explicitly. [Runtime contracts](roadmap/runtime.md) define where the API differs from Node.js, Deno and Bun.
3. **A compiler testbed** with reduced Nitpick reproducers, optimization comparisons and demos that use the [C toolchain](research/baseline.md). The engine must execute JavaScript itself. Reference runtimes belong in the test harness only.

## Contributing

Start at the [roadmap](roadmap/README.md). Work on a branch in this repository, add a test that can detect the change and open a pull request. GitHub requires a current, passing `gates` check before merge. [Verification](roadmap/verification.md) covers local reproduction and the checks planned for releases.

Licensed under [Apache-2.0](LICENSE).
