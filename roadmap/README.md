# Building npkjs

Read [status](STATUS.md) first, then the row for the next unfinished step. This directory describes the target. The root [README](../README.md) describes what works. Keep them in sync as changes land.

## Decisions and boundaries

* Target the frozen [17th edition of ECMA-262](https://262.ecma-international.org/17.0/) and a documented Linux host. Include strict and non-strict scripts, modules, proper tail calls, generators, weak references, agents and the memory model. Account for every normative clause. Inventory optional legacy web behavior separately. Locale-sensitive ECMA-402 support has its own track. Proposals follow a separate opt-in decision.
* Write the engine and host in Nitpick, initially `--extra-picky=no-wildx`, linked statically to the pinned Nitpick runtime. Build and test tools can use Python and shell. Use public specifications, black-box behavior and our own tests. No embedded JS engine, transpilation to another runtime or runtime subprocess fallback.
* The useful first product is a shell. The end product also runs multi-file applications, with streaming HTTP, useful offline package resolution, workers, tests and debugging. Node-style conveniences are individually tested and documented. Full npm CLI compatibility, V8 native add-ons, a browser DOM, TypeScript/JSX, a JIT and additional operating systems are separate projects. Revisit after measurements or a product decision.
* Preserve correctness before speed. An unsupported feature gets a diagnostic before it can silently change a program. Engine defects, resource limits and guest exceptions have separate paths. Permission checks are defense in depth. This experimental binary is **not a sandbox**.

## Delivery order

Each row links to step tables. Read down in order. Each step depends on all previous steps unless its card explicitly identifies work that can start sooner. The table gives the last ID and the demonstration required to close each milestone. A step can span multiple PRs. Small related steps can share a PR when they form one testable feature.

| Milestone | Last step | Merge demonstration |
| --- | --- | --- |
| [01 · First program](steps/01-shell.md) | 01.07 | Run an arithmetic expression and a console script from source to verified bytecode. |
| [02 · Source and conformance tools](steps/02-source.md) | 02.10 | Reproduce the corpus census and compare source, tokens, locations and parse failures. |
| [03 · Values and heap](steps/03-values.md) | 03.11 | Collect cyclic objects and preserve live strings and numbers with forced collections. |
| [04 · Execution](steps/04-execution.md) | 04.12 | Run a closure, loop and exception through the same VM and inspect the trace. |
| [05 · Object model](steps/05-objects.md) | 05.12 | Run classes, destructuring and proxy traps in observable order. |
| [06 · Standard library](steps/06-library.md) | 06.13 | Round-trip a binary document through typed arrays and JSON. |
| [07 · Patterns and language audit](steps/07-patterns.md) | 07.09 | Parse Unicode logs, test RegExp state, run strict and legacy suites separately. |
| [08 · Jobs and asynchronous code](steps/08-jobs.md) | 08.10 | Replay an async trace with identical queue and cleanup order. |
| [09 · Modules and local host](steps/09-modules.md) | 09.11 | Run a cyclic graph and a permission-limited file indexer. |
| [10 · Streams and network](steps/10-network.md) | 10.12 | Stream a large response over loopback and stop cleanly after cancellation. |
| [11 · Workers and shared memory](steps/11-agents.md) | 11.08 | Run an atomic work queue across agents and join all workers. |
| [12 · Developer experience](steps/12-tools.md) | 12.10 | Test and debug a locked offline package in a clean directory. |
| [13 · Compatibility and scale](steps/13-quality.md) | 13.10 | Publish the local conformance ledger, findings, profiles and toolchain demonstrations in-tree. |
| [14 · Release](steps/14-release.md) | 14.08 | Rebuild the same binary twice and complete the release checklist on a fresh machine. |

## How to resume

1. Read [status](STATUS.md) and the open PR's diff, checks and comments. Inspect `git status --short --branch` and `git log -5 --oneline --decorate` before touching files. Preserve work already in progress. Fetch `origin/main`, resume the recorded feature branch or create a branch from the current base. Other checkouts are read-only, including their build trees and caches.
2. Run `python3 scripts/check-roadmap.py` for the next ID. Run `scripts/test.sh` to establish the baseline. Consult the [pinned research](../research/baseline.md), [engine contracts](engine.md), [host contracts](runtime.md) and [verification rules](verification.md) relevant to that row. Future filenames describe the intended layout.
3. First capture the smallest success and refusal in a test. Implement in the indicated module, then exercise both optimization levels. Apply the last column's deliberate fault in a disposable copy. Confirm the intended assertion fails. Remove the fault. Follow the hosted proof procedure when adding a new gate.
4. Add a row to [status](STATUS.md) in that PR only after the acceptance tests work. Give an actual tracked evidence path, the command to reproduce and any deviations. Identify the next open ID in bold under **In progress**. For partial work, leave the ID open and record branch, files, passing commands, failing fixture, blocker and next action under **In progress**. A row on a feature branch is provisional until its PR lands. History and the PR give the exact revisions and CI URLs.
5. Update user documentation with changed behavior, inspect the diff, push the branch, and open a PR explaining the observable change, constraints, positive and negative evidence. Merge only with current green CI and resolved feedback. Recheck main before continuing. For a red build, repair or revert via a new checked PR. Never weaken a gate to advance the counter.

### Changing the plan

Keep IDs stable after they enter the completion log. Split oversized rows into substeps recorded under **In progress** until the original acceptance test passes. If a feasibility experiment changes a design choice, document the reproducer, alternatives, decision, migration and affected steps with the fix. Revise the milestone table and its tests together. The final audit checks for omissions even if every row is marked complete.
