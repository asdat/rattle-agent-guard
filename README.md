# Rattle Agent Guard

[All Rattle projects](https://github.com/asdat/awesome-rattle) · [Native verification](https://github.com/asdat/rattle-agent-guard/actions/workflows/native.yml) · [Apache 2.0](LICENSE)

A pure admission function for an agent tool gateway. It reserves a budget, one call and a maximum number of changed records before a tool runs. A write or deletion needs an exact match against a trusted approval record. A read cannot declare changes.

[Read the complete contract](guard/src/lib.rt) or [inspect the proof tactic](guard/proofs/Lib.antt). The native job checks both admission and rejection. Only a successful run confirms the contracts for that source revision.

The host owns the policy and approval records, binds targets to immutable tool calls, authenticates the human and commits reservations atomically before dispatch. The library cannot constrain tools that bypass it. Experimental software for trusted inputs and isolated evaluation.
