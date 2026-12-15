# AEL Runtime — Design Alignment and Implementation Status

**Current status:** V2.9.0 local prototype with Phase 1 accountability (see `ACCOUNTABILITY.md`). The interactive shell uses a stable per-user data directory outside the versioned package folder by default. It implements and tests selected runtime primitives; it is not a complete AEL runtime or production specification.

**Controlling sources:** the user's five-page AEL reading sequence, `AEL Runtime Accountability — V1`, the technical Design Notes, and the V1 Evidence Pack. Those sources remain authoritative.

## Design constraints preserved

1. Legibility, not self-trust: make decisions and artifacts inspectable; model self-report is not the accountability mechanism.
2. Materiality is a gate: branching is not a blanket ritual. Clarify cheaply when appropriate; offer single-path, branch, or recommend modes and allow overrides. Automatic classification remains unimplemented.
3. Branches expose material trade-offs before expensive execution.
4. Reset is structural: discard the active local context object and rehydrate; do not merely tell the model to ignore rejected content.
5. One active chat maps to one local context; chat identity change destroys and rebuilds it.
6. History is append-only. Active context is a disposable projection.
7. User rejection reasons remain visible as control signals while rejected generated artifacts remain out of active context.
8. Provenance, decision authority, truth status and inference kind are separate dimensions.
9. Retention is separate from relevance and authority. Old or rejected data may remain retrievable without influencing present work.
10. Local memory lessons must pass visible review before becoming shared references, and require a separate use-policy decision before influence.
11. Project context remains scoped; no silent promotion into general account context.
12. Delta-first approval binds to an immutable proposal hash. Rejection resets from stable state; expansion requires acceptance.
13. Post-expansion verification compares actual changed sections with the accepted scope and checks the pinned base hash.
14. Model input is allowlisted and separate from the audit sidecar. The optional local adapter consumes only that model input envelope.
15. Local model calls default to a loopback-only Ollama endpoint. No API token is accepted and remote hosts are refused.
16. No automatic global learning or claims that a live model instance changes model weights.

## Mechanism status

| Source mechanism | V2.8 status | Remaining gap |
|---|---|---|
| 0 — Materiality Gate | Interaction primitive implemented: single-path, clarify, branch, recommend and override choices are logged. | Automatic cheap pre-filter/classifier and interactive UI. |
| 1 — Branch Exposure | Branch records carry real trade-offs. | Automatic branch generation and UI. |
| 2 — Pivot-with-Reset | Local context destroyed and rehydrated; rejected branch output excluded from active context. | Live deployment boundary/integration tests beyond local adapter. |
| 3 — Failed-Pattern Circuit Breaker | Explicit same-strategy rejection counter; normal edits don't count. | UI and caller that forces strategic diversification. |
| 4 — Account Context | Source-linked candidate, visible review, shared read-only reference and separate keep/use decision. | Cross-process service/concurrency and opt-in UI. |
| 5 — Locale Tags | Deferred as an explicit hypothesis. | Only revisit when a real case warrants it. |
| 6 — Tag Weight / Walk-back | Active/dormant/reversed states and read/influence split. | Time-based decay and confirming-use reactivation. |
| 7 — Locale Conflict = Branch | Representable as a manual branch. | Automatic conflict detection. |
| 8 — Context Pollution Control | Asymmetric assistant-turn handling, provenance fields, memory stages and usage rules, rejected-content isolation, model-input allowlist and local adapter. | Live shared-reference service, production concurrency and real-Ollama run on target hardware. |
| 9 — Project Context | Memory scope is project-contained. | Full project frame/tag/branch service. |
| 10 — Delta-First Delivery | Immutable proposal, changed-scope preview, explicit accept/reject, reset/replan, pinned base hash, post-expansion textual-scope conformance record, fail-closed release status. | UI, automatic delta generation, semantic conformance verification and integration with real artifact editor. |
| 11 — Cheap Pre-Filter | Not implemented. | Empirical comparison on false positives/negatives before choosing a method. |
| Context budget | Protected user content is verbatim; protected overflow fails closed; optional events are whole-record inclusion/omission. | Exact model tokenizer and context-window setting for each chosen model. |
| Accountability binding (Phase 1) | Every canonical event assessed at write time: decision events, named human owner (actor or on-behalf-of), audience snapshot, host authority evidence, flags for unowned decisions, out-of-period actions and missing evidence; report of unratified delegated actions. | Decision briefs and presented-information receipts (Phase 2); hash chain and anchor (Phase 3); memory-review decisions in `memory_events` not yet assessed. |
| Model connection | Loopback-only Ollama adapter plus interactive multi-turn shell; model-status check; uses allowlisted input, records request/response, excludes `:cloud` models, refuses remote hosts, no API token. | Ollama and a local model were not installed here, so actual inference/performance remains untested. No ChatGPT/Claude web integration. |

## Mechanism 10: verification boundary

After expansion, `revision verify-output` loads the immutable candidate, checks that its content hash is intact, verifies the supplied base file against the accepted proposal's pinned SHA-256, then compares actual changed Markdown blocks against the declared section scope.

- `pass`: output can be exported through the normal CLI as ready for release.
- `fail` or `unverifiable`: output remains historical but is not release-ready; the proposal enters `rejected_reset`, with the failed scope check available as a correction signal for a fresh delta.
- `heading:Full / Heading Path`, `preamble`, and `whole-artifact` are the machine-checkable selectors. Vague descriptions fail closed.

This catches out-of-scope textual changes; it cannot establish that the new text semantically fulfills the proposal. That needs domain-specific checks, tests, or human evaluation.

## Validation status

**105 unit tests pass** (local run, 7 December 2026, Python 3.13), `runtime.py` compiles, and the end-to-end CLI + interactive shell bridge tests passed against a mocked local Ollama API. This confirms request construction, ledger writes, response/audit separation and the no-token boundary under the tested conditions. It does **not** prove real local model inference or that every mechanism in AEL is complete. See `TEST_REPORT.md`.
