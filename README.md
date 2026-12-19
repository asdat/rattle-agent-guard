# Rattle Agent Guard

[![Native Rattle](https://github.com/asdat/rattle-agent-guard/actions/workflows/native.yml/badge.svg)](https://github.com/asdat/rattle-agent-guard/actions/workflows/native.yml)
[![Symbolic checks](https://github.com/asdat/rattle-agent-guard/actions/workflows/check.yml/badge.svg)](https://github.com/asdat/rattle-agent-guard/actions/workflows/check.yml)

A decision function for agent tool calls. A human approves a write to target 22. The agent submits target 23 for the same price and row count. [The Rattle core](guard/src/lib.rt) denies it and leaves every counter untouched.

## Try a session

Use Rust 1.92.0, Python 3.12 and a POSIX shell in the repository root.

```sh
python3 -m venv build/venv
. build/venv/bin/activate
python3 -m pip install z3-solver==4.15.4.0
./check.sh
build/replay 100 3 5 < tests/session.txt
```

The arguments give the initial budget, call count and row allowance. The last accepted ID starts at zero. The [fixture](tests/session.txt) supplies both the request and trusted host data for an offline simulation. Inspect [the expected trace](tests/session.expected) or edit a field and replay it. No external tools are invoked.

## Decision contract

All inputs are unsigned 64-bit integers. Each fixture line after removing comments contains the last three groups below, in order.

| Group | Fields | Owner |
| --- | --- | --- |
| State | budget, calls, changes, last | Host, per session |
| Request | id, op, target, cost, rows | Host resolves the proposed call and computes its bounds |
| Policy | allowed, ceiling | Host selects one permitted operation and a cost cap for this resource |
| Approval | ticket, approved_op, approved_target, approved_cost, approved_rows | Trusted approval store, all zeros when absent |

Every call needs a strictly newer ID, a nonzero target, an available call slot and enough budget under both limits. The operation must equal the policy value. Unknown operations always fail.

- **1 Read** requires zero changed rows. No approval is needed.
- **2 Write** and **3 Delete** require a positive row count within the remaining allowance. Approval must match all five request fields, including the ID.

The result is `(budget, calls, changes, last, flag)`. Success returns flag 1, reserves the cost, one call and the requested rows, and sets last to the request ID. Denial returns flag 0 and the original state. A denied ID can be corrected and retried until a newer ID succeeds. A session that accepts the maximum ID cannot accept further calls.

## Verification

1. **Native Rattle and AnTT.** [The workflow](.github/workflows/native.yml) builds the total function and its ten postconditions with [the proof tactic](guard/proofs/Lib.antt). There are no caller preconditions. Two admission contracts require success on every eligible read or change, so an implementation that always denies fails. Run `RATTLE_HOME=/path/to/bootstrapped/rattle ./native.sh` on Linux with Bazelisk available as bazel.
2. **Symbolic execution.** [The checker](proof/verify.py) asks Z3 for counterexamples over the full u64 domain. It compares a restricted source interpreter with the Rust MIR of the same body after stripping contracts, and checks an independently written admission predicate and exact output relation. It checks arithmetic bounds and return coverage. The interpreters, compiler and solver belong to the trust base of this second check.
3. **Session accounting.** Initially every consumed counter is zero and each remaining counter equals its initial value. The induction query shows that adding only accepted reservations preserves consumed + remaining = initial for each resource. Strictly increasing accepted IDs rule out replay in any serialized sequence carrying the returned state forward.
4. **Regression checks.** [Twelve deliberate defects](tests/mutations.py) must each produce a counterexample. CI compares the transcript with [VERIFICATION.txt](VERIFICATION.txt) and uploads the MIR and SMT-LIB queries. UNSAT means the solver found the negated property unsatisfiable.

## Host responsibilities

The verified boundary is the pure decision and reservation step. Keep policy, state and approvals out of model-controlled input. Authenticate approvals and scope them to a session. Bind each target handle to immutable tool arguments and never recycle it while approvals can survive. Validate costs and row bounds, and enforce them during execution.

Serialize decisions, persist the next state before dispatch and protect against rollback. Use an idempotent dispatcher for crash recovery. The proofs do not cover the replay CLI, approval authenticity, persistent storage, concurrent execution, tool behavior or exactly-once delivery.

[More Rattle projects](https://github.com/asdat/awesome-rattle) · [Apache License 2.0](LICENSE)
