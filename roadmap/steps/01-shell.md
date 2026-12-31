# 01 · First program

Read the [initial CLI and grammar](../runtime.md) and [instruction contract](../engine.md). Leave the byte seed intact. Ship these steps as one working vertical slice or as smaller checked PRs. Keep incomplete paths explicit.

| Step | Implementation | Acceptance test | Fault to catch |
| --- | --- | --- | --- |
| 01.01 | Add `src/npkjs.npk`, `src/driver/` and a CLI harness. Decode mode, arguments and raw file or stdin input. Give each input a label. Until execution exists, refuse a valid run with exit 4. | Compare help, version, empty and missing arguments, missing file, `--` and a filename containing spaces. Prove help never waits on stdin. | Turn missing input into an empty script. |
| 01.02 | Add `src/source/` and `src/syntax/scan.npk`. Track byte spans and line starts. Recognize decimal runs, punctuation, console names and EOF. Check the source and literal bounds before arithmetic. | Snapshot tokens for CRLF, adjacent punctuation and EOF. Cover embedded NUL, overlong input, unsupported division and the first out-of-range digit. | Stop scanning at NUL or split `++` into two pluses. |
| 01.03 | Parse expressions and statement lists into an indexed arena. Enforce precedence, nesting, explicit separators and complete input. Keep syntax errors distinct from unsupported grammar. | Check tree shapes for `8-3-2`, `-(2+3)*4` and nested calls. Reject missing operands, mismatched parentheses and extra tokens with byte positions. | Make subtraction right-associative. |
| 01.04 | Lower complete trees to constant pools and typed instructions with spans. Define stack effects, validate every operand and compute max depth before execution. | Golden disassembly for `2+3*4`. Unit tests reject bad indices, missing End, underflow and extra stack values at End. | Accept a constant index equal to pool length. |
| 01.05 | Implement checked stack execution in `src/vm/`. Represent integers and undefined separately. Widen before arithmetic and check the result. Buffer each log line and propagate write errors. | Invoke the VM directly on hand-built chunks. Verify operand order, range endpoints, signed products, empty completion and overflow exits. | Reverse the operands of Sub. |
| 01.06 | Connect parse, verify, execute, `--check` and print. Implement the [CLI examples](../runtime.md) and a runnable `examples/first.js`. Remove only the temporary execution refusal. | Check file, eval and pipe equivalence. A syntax error after a log leaves stdout empty. A check-only run has no effects. Closed output is never success. | Execute each statement as it is parsed. |
| 01.07 | Add a seeded Python generator with independent exact arithmetic and bounded AST size. Run the CLI suite and sample in `scripts/test.sh` at both levels. Publish the working subset and limits. | Compare at least 200 distinct generated cases against expected output with per-case timeouts. Retain the first minimized difference. Test rejection separately. | Replace Mul with Add while keeping both builds identical. |

**Checkpoint** — From a clean tree run `scripts/test.sh`, `build/O2/npkjs -p '2+3*4'` and `build/O2/npkjs examples/first.js`. Show 14, then the documented example result. Record the hosted failure for the new gate.

[Plan](../README.md) · [Handoff](../STATUS.md) · [Verification](../verification.md)
