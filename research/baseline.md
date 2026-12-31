# Baseline · 2026-12-31

## Toolchain

The initial tree at `da2abf3` contained a license, a one-line README and placeholders. [PR 1](https://github.com/shaglama/npkjs/pull/1) adapted the hosted CI plan, using the same Ubuntu 24.04 packages and compiler digests as [npklibc at 141549c](https://github.com/shaglama/npklibc/tree/141549c/.github/ci). [Pins](../.github/ci/pins.env) also cover the imported library tree. Local setup skipped only installation. It took about 94 seconds from scratch on the development VM and under one second warm. These are observations, not budgets.

| Hosted run | Observation |
| --- | --- |
| [Baseline](https://github.com/shaglama/npkjs/actions/runs/52947364568/job/163928163837) | Compiler setup and byte seed passed at both levels. |
| [Wrong IR digest](https://github.com/shaglama/npkjs/actions/runs/52947382833/job/163928223807) | One changed digit failed setup on `npkc.ll`. |
| [Changed reader](https://github.com/shaglama/npkjs/actions/runs/52947408579/job/163928312289) | `nio_stdin_text` normalized CRLF. Comparison failed at byte 3 despite a successful program exit. |

[Nitpick's I/O library](https://github.com/alternative-intelligence-cp/nitpick/blob/2ab8d2c4b258d516400371dc8211d513b915d3cf/lib/nio.npk) explains that distinction. Use raw input for source. The [type reference](https://github.com/alternative-intelligence-cp/nitpick/blob/2ab8d2c4b258d516400371dc8211d513b915d3cf/meta/specs/TYPE_REFERENCE.md) describes `flt64` division, negation, remainder and unordered inequality. Test them on hardware. Fixed-precision formatting alone cannot implement shortest round trips.

## Read-only integration targets

These observed local revisions are research references. Record full commits and executable hashes for actual trials. Build any needed tools under this project's ignored directories. Never run builds in sibling checkouts.

| Project | Revision | Integration exercise |
| --- | --- | --- |
| [npkcee](https://github.com/shaglama/npkcee) | `b99c87b` | Compile a numeric and binary-layout fixture generator, compare with a system C compiler. |
| [npkasm](https://github.com/shaglama/npkasm) | `8f6366e` | Assemble an ELF routine and compare with a portable fallback. |
| [npkar](https://github.com/shaglama/npkar) | `564df09` | Package objects and verify archive contents and determinism. |
| [npkld](https://github.com/shaglama/npkld) | `899f075` | Link the generator and engine objects. Compare execution with LLD. |
| [npkdebug](https://github.com/shaglama/npkdebug) | `22a606e` | Stop at a VM function and correlate with a guest trace. |
| [npkmake](https://github.com/shaglama/npkmake) | `bb922d3` | Change one input, rebuild the demo and verify the next build is idle. |
| [npklibc](https://github.com/shaglama/npklibc) | `141549c` | Run the C fixture with another library, separately from the engine. |

## Test inventory

The [June 2026 standard](https://262.ecma-international.org/17.0/) sets the language target. The [Test262 snapshot](https://github.com/tc39/test262/tree/3bdf15a6e251c469fea90cc613486b84272785a7) includes separate suites and proposals. Count regular `test/**/*.js` paths excluding `*_FIXTURE.js`. These counts describe the original suffix-based sample. [Full discovery](../tests/test262/README.md) also accounts for one extensionless test and 19 further fixtures.

```sh
mkdir -p .tools/test262
curl -fsSL --retry 3 https://codeload.github.com/tc39/test262/tar.gz/3bdf15a6e251c469fea90cc613486b84272785a7 -o .tools/test262/test262.tar.gz
python3 research/census.py .tools/test262/test262.tar.gz
```

| Directory | Candidate files |
| --- | ---: |
| language | 23,987 |
| built-ins | 24,008 |
| annexB | 1,074 |
| intl402 | 3,436 |
| harness | 119 |
| staging | 1,487 |
| **Total** | **54,111** |

There were 295 additional JS fixtures. [The counter](census.py) verifies the archive and sorted UTF-8 path manifest with LF endings. Investigate transport changes before updating a digest. Preserve [upstream notices](https://github.com/tc39/test262/blob/3bdf15a6e251c469fea90cc613486b84272785a7/LICENSE) with any redistributed material. The compiler bootstrap needs no test archive. The full test command now downloads its own verified copy.
