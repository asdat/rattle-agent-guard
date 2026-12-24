# Threat model: Rattle Agent Guard

## What this project is

A single pure decision function, `step` in `guard/src/lib.rt`, that admits or denies one AI agent tool call against a per-session budget, a call count and a changed-row allowance. Reads need no approval. Writes and deletes need a human approval record that matches the request ID, operation, target, cost and row count exactly. Request IDs must strictly increase, so approvals are single-use and requests cannot be replayed. Flag 1 is the only permit.

The function is proven with native Rattle/AnTT (`guard/proofs/Lib.antt`) and with Z3 over all u64 inputs (`proof/verify.py`), including an induction showing consumed + remaining = initial for every resource.

## In scope

- `guard/src/lib.rt`: the decision function and its `ensures` clauses.
- `proof/verify.py`, `proof/source.py`, `proof/mir.py`: Z3 obligations and the restricted interpreters.
- `compile.sh`: contract stripping before rustc and MIR comparison.
- `tests/mutations.py`.

## Adversarial inputs

Treat the request fields `id`, `op`, `target`, `cost`, `rows` as attacker-chosen u64 values: the agent proposes the call. State, policy (`allowed`, `ceiling`) and the approval record come from the host and are trusted, but take any u64 value, so edge values matter.

Interesting attacks:

- A write or delete admitted with an approval for a different target, cost, row count, operation or request ID (handle substitution, cost inflation, approval reuse).
- A read that changes rows, or a write with zero rows that skips approval.
- Spending more than the budget, the per-call ceiling, the call slots or the row allowance; any wrap-around in `budget - cost`, `calls - 1`, `changes - rows`.
- Replaying an accepted request ID, or an ID that is not strictly newer.
- An operation outside 1..=3, or one that differs from the policy value, being admitted.
- A denied call that changes state.

## Out of scope

- The host: keeping state, policy and approvals out of model-controlled input, authenticating approvals and scoping them to a session, binding target handles to immutable arguments, validating costs, serializing decisions, persisting state before dispatch and enforcing limits during execution. See README.md "Host responsibilities".
- `replay.rs`: offline simulation where the fixture supplies both sides of the trust boundary; panics on malformed input are not vulnerabilities.
- GitHub Actions, unless a fork pull request can obtain write tokens or secrets.
- The Rattle compiler, AnTT, rustc and Z3 themselves.

## Severity rubric

- **Critical**: flag 1 for a write or delete whose approval does not match all five fields, for a replayed or non-increasing ID, or beyond any limit; any arithmetic wrap. Or a checker bug that lets such a kernel pass CI.
- **High**: an operation other than the policy value is admitted; a read with nonzero rows is admitted; a denied call mutates state.
- **Medium**: an eligible call is denied contrary to `admit_read`/`admit_change` (availability of the guard, not safety); an obligation weaker than the README describes; a surviving mutation.
- **Low**: documentation that could mislead a host integration; non-security CI issues.

## Useful proof-of-concept types

- A concrete `step(...)` call (16 u64 inputs) with the wrong output, using `build/guard.rs`.
- A fixture for `build/replay budget calls changes < poc.txt` whose trace breaks a README rule.
- A wrong `guard/src/lib.rt` that still passes `./check.sh`.
- A Z3 model from a new negated obligation in `proof/verify.py`.
