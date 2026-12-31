# 11 · Workers and shared memory

Use [§29](https://262.ecma-international.org/17.0/#sec-memory-model) and §§25–26. Start with isolated workers and transfer, then add sharing. Gate shared memory behind a documented implementation of required atomicity and ordering.

| Step | Implementation | Acceptance test | Fault to catch |
| --- | --- | --- | --- |
| 11.01 | Define worker ownership, lifecycle, startup policy, module entry, error propagation and join. Decide thread vs process isolation from a measured Nitpick prototype. | Start and stop 100 workers, fail initialization, cancel at startup and show globals and permissions remain isolated. | Let a worker inherit grants the parent lacks. |
| 11.02 | Implement structured clone with an identity map, cycles, built-in types and transfer lists. Validate the whole operation before detachment. | Round-trip cycles, maps, shared subtrees and views. Duplicate transfers or an uncloneable member leave the source attached. | Detach the first buffer before validation ends. |
| 11.03 | Implement MessageChannel, ports, posting, transfer, close, queue limits and backpressure. Connect worker event loops without sharing owning VM references. | Verify per-port FIFO delivery, late listener, transferred port ownership, closing with queued data and cleanup after a worker exception. | Dispatch on both owners after transfer. |
| 11.04 | Implement SharedArrayBuffer stores with independent owner lifetime, bounded growth, shared views and agent-cluster policy. Document memory events and access widths. | Observe growth from another worker, zeroed new bytes, view behavior on races and last-owner reclamation. No double release. | Free shared data on first collector sweep. |
| 11.05 | Map Atomics operations and ordinary shared accesses to verified platform primitives. Specify ordering and integer conversions, including BigInt. Prototype support before enabling the JS API. | Run deterministic read-modify-write, compare-exchange, tear-free and allowed-outcome memory litmus tests across available CPU counts. | Implement an atomic update as two ordinary operations. |
| 11.06 | Implement wait, waitAsync, notify, deadline conversion, blocking policy, waiter lifetime and termination wakeups. Synchronize tests via barriers. | Test initial mismatch, zero timeout, limited notify count, waiting worker cancellation and no lost wakeup between check and park. | Register a waiter after releasing synchronization. |
| 11.07 | Implement Test262 agent hooks, shared buffer broadcasting, reporting, monotonic timing and shutdown. Count unsupported host options independently. | Run upstream multi-agent cases with deterministic host self-tests. A dead worker, late report or timeout fails the case. | Treat missing worker reports as success. |
| 11.08 | Create a work-queue demo with message passing and a shared-ring variant. Compare results and measure steady-state resources under repeated start and stop. | Process uniquely numbered tasks with one and several workers. Assert exactly one result per task and join on early cancellation. | Lose the final item during shutdown. |

**Checkpoint** — Run the agent suite under CPU contention and with a single available CPU. Document allowed outcomes, platform assumptions, unresolved compiler dependencies and any behind-flag APIs.

[Plan](../README.md) · [Handoff](../STATUS.md) · [Verification](../verification.md)
