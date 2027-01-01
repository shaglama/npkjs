# 07 · Patterns and language audit

Use the [RegExp clauses](https://262.ecma-international.org/17.0/#sec-regexp-regular-expression-objects) and grammar summaries. Build the matcher to ECMAScript semantics. A sibling regex library may inform tests but is never assumed equivalent.

| Step | Implementation | Acceptance test | Fault to catch |
| --- | --- | --- | --- |
| 07.01 | Parse literal and constructor patterns, flags, escapes, assertions, quantifiers, groups and backreference names. Separate early errors from constructor errors. | Compare escaped slash inside classes, duplicate flags, invalid ranges, empty patterns and forbidden u/v combinations. | Delay a bad literal until evaluation. |
| 07.02 | Compile patterns to explicit matcher instructions and an iterative backtracking stack. Restore captures on failure and guard zero-width loops. Budget work independently. | Compare greedy and lazy matches, empty alternatives, capture reset and deterministic exhaustion on a long failure. | Leave the previous capture set after backtracking. |
| 07.03 | Add backreferences, named captures, lookahead and reverse lookbehind, word boundaries, anchors and local flag modifiers. | Check negative assertions, variable-length lookbehind, alternative group names and multiline anchors at CRLF. | Evaluate lookbehind forward. |
| 07.04 | Generate Unicode property and case-fold tables. Implement code-point traversal in u and v modes, string sets, subtraction and intersection. | Compare astral ranges, finite string members, complements with ignoreCase and lone surrogates across modes. | Advance one code unit in Unicode mode. |
| 07.05 | Implement RegExp construction, escape, exec, test, lastIndex, indices, species, named result groups and source and flags getters. | Check sticky failure reset, zero-width matches, non-writable lastIndex, d flag ranges and overridden exec. | Always advance lastIndex on empty exec. |
| 07.06 | Integrate symbol-dispatched match, matchAll, search, replace, replaceAll and split. Add substitution grammar and functional replacement arguments. | Compare empty separators, zero-width Unicode iteration, unmatched groups, two-digit references and subclass dispatch. | Treat a replacement function's output as substitution text. |
| 07.07 | Close template literal semantics, per-site identity, cooked errors, raw arrays and String.raw. Complete remaining script grammar and strict-mode negative inventory. | Check frozen arrays at a repeated site, different realms, invalid tagged escapes and newlines inside template expressions. | Cache template objects solely by text. |
| 07.08 | Classify all Annex B clauses as implemented, optional omitted with rationale or host-only. Add selected non-strict legacy syntax under the correct goal. Track the [legacy Object prototype properties](../runtime.md#object-prototype-methods) shipped in 05.06 in the compatibility inventory. | Run paired script, strict and module fixtures for legacy octal, HTML comments, block functions and regex extensions. | Enable legacy syntax in modules. |
| 07.09 | Audit §§6–15 and 18–28 by clause against the edition snapshot. File every outstanding normative gap under a numbered owner. Reduce discrepancies into permanent tests. | Cross-check upstream features against the ledger. Run a Unicode access-log summarizer with named captures and JSON output. | Drop a clause without changing test counts. |

**Checkpoint** — Replay the full synchronous language selection with explicit pending async, module and agent rows. Record matcher step and memory limits on large successful and failing inputs.

[Plan](../README.md) · [Handoff](../STATUS.md) · [Verification](../verification.md)
