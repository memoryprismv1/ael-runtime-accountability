# AEL Runtime Prototype V2.9.0 — Phase 1 Accountability

**Status:** Local implementation prototype. It tests selected AEL Runtime Accountability mechanisms; it is not the complete AEL runtime or a production specification.

AEL and its source framework remain the user's work. This package tests implementation correspondence to the user's source documents; it does not replace them or claim authorship of the framework.

## Why AEL exists

AI cannot anticipate real-world consequences, and it cannot pay for them. AEL (Anticipated Enforcement Logic) shifts consequences back to people. Every consequential AI-assisted decision is bound to a named human who could see enough to weigh it, and who cannot later escape it.

The deterrent works at decision time. Social animals weigh consequences, and how the group will respond, before they act. A person who knows a decision is permanently attributed to them does the same. Consequences come later and sit outside AEL. AEL makes the binding inescapable and the whole process auditable: who decided, from which options, with what in front of them, and who else was in the chain.

AEL is an accountability mechanism. It records and exposes; it does not run workflows, administer permissions or police deliberation. See [`ACCOUNTABILITY.md`](ACCOUNTABILITY.md) and [`AEL_SCOPE_AND_CONTEXT_REUSE.md`](AEL_SCOPE_AND_CONTEXT_REUSE.md).

## V2.9.0 addition: Phase 1 — bind decisions to accountable humans

- **Decision events and owners.** Every canonical event is assessed when it is written. A decision event names its human owner (the actor, or the human an agent acts for). If none can be named, the decision is still recorded and flagged `unowned_decision`.
- **Record, don't police.** The PR #32 membership gate no longer refuses out-of-period actions. They are recorded, attributed, flagged `outside_recorded_participation`, and kept out of the model's active context.
- **Authority evidence.** Host-supplied evidence (`authority_evidence`) is stored separately from the self-declared `authority` label. Its absence on a decision is flagged `authority_evidence_missing`.
- **Audience.** Each decision stores who was in the decision chain at that moment, including passive participants.
- **Report.** `accountability_report()` and `python runtime.py accountability` list decisions, owners, audiences, every flag, and delegated actions with no owned human decision behind them (`unratified_action`).

See [`ACCOUNTABILITY.md`](ACCOUNTABILITY.md).

## Public-review staging and ownership

This repository is a public-review prototype. AEL belongs to its author; this implementation is an engineering experiment and does not replace or claim authorship of the original framework. The software implementation is offered under the [PolyForm Noncommercial License 1.0.0](LICENSE). This is source-available, not an OSI-approved open-source license. The license applies only to the implementation material the licensor is entitled to license; it does not grant rights to the original AEL essays, framework publications, or linked source pages. See [LICENSE_STATUS.md](LICENSE_STATUS.md) and [OWNERSHIP_AND_LICENSE.md](OWNERSHIP_AND_LICENSE.md) for the intended scope.

## V2.8.1 addition: interactive local Ollama chat

The runtime includes `ollama-chat`, a standard-library HTTP adapter for a **local Ollama server**, plus `ael_chat.py`, an interactive multi-turn shell that reuses the same persistent event ledger. `ollama-status` checks the local service and lists local models without sending a prompt. By default, the database and audit trail live in a stable per-user data directory outside the versioned program folder; `AEL_RUNTIME_HOME` can override it. It uses no paid API token and refuses non-loopback endpoints by default. The request is built only from the allowlisted `working_context` and `current_user_message`; the audit sidecar, full history, omitted-event details, rejected artifacts, and memory diagnostics are not serialized to the model.

Each call stores the user request and returned assistant response in the persistent event ledger, emits a response JSON file, and writes the runtime audit to a separate file. The runtime rejects identical response/audit destinations so one cannot overwrite the other.

The bridge has been tested end-to-end against a local mock server that implements Ollama's documented non-streaming `/api/chat` response shape. **Ollama is not installed in this development environment, so no real model inference was run here.** The code is ready for a local Ollama installation and a model available on that machine; actual model latency, answer quality and model-specific token counting remain untested.

See [`LOCAL_MODEL_BRIDGE.md`](LOCAL_MODEL_BRIDGE.md) for optional setup and the interactive launcher (`START_AEL_CHAT.bat` on Windows).

## V2.7 addition retained: Delta-First conformance

After an approved delta has been expanded, `revision verify-output` checks that actual changed Markdown sections stay inside the approved `changed_sections` declaration and compares the output against the pinned base artifact SHA-256.

- A successful scope check marks the output `ready_for_release`.
- Out-of-scope edits, stale bases, unpinned bases, vague section locators, ambiguous headings, or no-op candidates fail closed.
- The verifier checks **textual scope**, not semantic correctness. It cannot prove that prose satisfies the intent of the approved summary.

Machine-checkable `--changed-section` selectors are `heading:Exact / Heading Path`, `preamble`, or `whole-artifact`. A vague description such as `methodology paragraph` is not treated as verified.

See [`DELTA_FIRST_DELIVERY.md`](DELTA_FIRST_DELIVERY.md).

## Existing implemented primitives

- Append-only event ledger with separate provenance, decision authority, inference kind, truth status, source reference, actor, represented principal and recorder.
- Multi-user participant registry with organisation-issued or generated stable IDs, repeated participation periods, role/scope boundaries, participant-at-event reconstruction, and out-of-period actions recorded and flagged rather than refused.
- Active context as a disposable projection, distinct from full history; separately versioned external context interventions can change model input without rewriting chat messages.
- Branch records with trade-offs; rejected output stays historical and is excluded from active context.
- Pivot-with-reset and chat-identity transition hydration.
- Failed-pattern circuit breaker counting explicit same-strategy rejection, not ordinary edits.
- Source-linked memory candidates, visible accept/edit/reject review, read-only references, separate keep/use decisions and append-only status history.
- Retention/use disposition separated from memory lifecycle and influence permission.
- Project/account scoping and explicit applicability tags.
- Checkpoint export to Markdown and JSON.
- Bounded context packing: protected user content stays verbatim; protected overflow fails closed; optional events are included or omitted whole with IDs for retrieval.
- Delta-first revision proposal, decision, reset/re-plan, and post-expansion textual conformance. New file-backed revisions use a shared workspace-rooted reader that hashes exact bytes and revalidates the pinned source during expansion and verification; existing caller-supplied APIs remain compatible.
- Strict provider-input allowlist plus optional loopback-only local Ollama adapter.

## Scope and context reuse

[AEL_SCOPE_AND_CONTEXT_REUSE.md](AEL_SCOPE_AND_CONTEXT_REUSE.md) records the accountability-first boundary: AEL provides accountability, optionality and thinking space; it does not manage end-to-end workflows or administer organisational permissions. It also describes controlled reuse of prior project knowledge without blanket context propagation or disclosure of project-sensitive material.

## Multi-user ledger format

The canonical ledger export is schema version 3. It contains a de-duplicated `participants` array and an event stream that references registered actors. Each participant can have multiple half-open participation periods, so joining, leaving, rejoining and role changes remain historically reconstructable. See [`MULTI_USER_LEDGER_FORMAT.md`](MULTI_USER_LEDGER_FORMAT.md) for the format, migration rules and current membership enforcement boundary. [`CONTEXT_INTERVENTIONS.md`](CONTEXT_INTERVENTIONS.md) explains how shared/context-file changes are recorded separately from visible chat messages.

The deterministic [multi-agent fixture](examples/multi-user-workflow/README.md) covers separate analysis, review, implementation and validation agents, agent disagreement, human decisions, and independent validation. A second, unrelated [evidence-reconciliation fixture](examples/evidence-reconciliation/README.md) tests source-grounded synthesis and non-comparable measurements. The [portable skill-log examples](examples/team-skill/README.md) include those two synthetic lessons plus a third candidate grounded in a real AEL fixture-runner correction. All three share the same 14 top-level fields. The third candidate has undergone a critical scope review (documented [here](examples/team-skill/REVIEW_ACTOR_PROVENANCE_SKILL.md)); independent human/team adoption review remains pending.

## Implementation history and handoff

See [`IMPLEMENTATION_LOG.md`](IMPLEMENTATION_LOG.md) for dated changes, rationale, merge commits, CI evidence and known limits. [`NEXT_STEPS.md`](NEXT_STEPS.md) is the current handoff; [`ROADMAP.md`](ROADMAP.md) tracks remaining implementation work.

## Tests

Run from this directory:

```bash
python -m unittest discover -s tests -v
```

**105 AEL tests** cover the runtime and mocked local bridge, including Phase 1 accountability, participation flags and context interventions. The shared Q-Batch logger, experiment harnesses, methodology tests and historical-analysis tests now live and run in the separate [Q-Batch repository](https://github.com/memoryprismv1/q-batch-of-evidence). AEL tests establish local invariants and adapter serialization behaviour; they do not establish that the actual Ollama application or a local model is installed or that every AEL mechanism is complete. See [`TEST_REPORT.md`](TEST_REPORT.md) for the per-version CI result.

## Quick start

Record an initial brief:

```bash
python runtime.py record --project memory-prism --chat experiment-001 --type initial_brief --provenance user --authority user_direct --inference-kind user_statement --content "Preserve the original brief and constraints."
```

Assemble a provider-neutral model-input file without calling a model:

```bash
python runtime.py model-input --project memory-prism --chat experiment-001 --current-user-message "Continue from the recovered state" --max-tokens 12000 --out handoff/model-input.json --audit-out handoff/runtime-audit.json
```

For interactive multi-turn local chat (only once Ollama is installed, running locally, and a model is available):

```bash
python ael_chat.py --project memory-prism
```

Or send a single turn from the CLI:

```bash
python runtime.py ollama-chat --project memory-prism --chat experiment-001 --current-user-message "Continue from the recovered state" --model YOUR_LOCAL_MODEL_NAME --out handoff/response.json --audit-out handoff/runtime-audit.json
```

For controlled memory promotion, see [`MEMORY_WORKFLOW.md`](MEMORY_WORKFLOW.md). For revisions and conformance, see [`DELTA_FIRST_DELIVERY.md`](DELTA_FIRST_DELIVERY.md).

## Token-counter limitation

Without a provider/local-model tokenizer, the CLI uses a rough UTF-8 estimate, not a guaranteed token limit for a particular model. The local adapter reserves room for its fixed prompt and the current user message using the same estimate. A model-specific token counter/context length should be added before treating the budget as exact.

## Q-Batch

[Q-Batch of Evidence](https://github.com/memoryprismv1/q-batch-of-evidence) is a separate project and the canonical home for experiment runners, testing logs, controlled conditions, historical analysis and test reports. AEL may produce its own ledger receipts during a Q-Batch run; those AEL ledger receipts and Q-Batch experiment receipts are distinct evidence streams.

## Verification records

- [AEL ledger verification, 5 November 2026](docs/verification/ael-ledger-verification-2026-11-05.md).
- [Synthetic checkpoint example](examples/synthetic-checkpoint/README.md).

## Source documents and implementation records

The original AEL writing remains the authoritative source and is linked, not recopied into this repository. See [`SOURCES.md`](SOURCES.md) for the author's reading order and the original public pages.

- [`DESIGN_ALIGNMENT.md`](DESIGN_ALIGNMENT.md) — mechanism-by-mechanism implementation status.
- [`EVIDENCE_RECONCILIATION.md`](EVIDENCE_RECONCILIATION.md) — how source evidence and engineering inferences are distinguished.
- [`SOURCE_INVENTORY.md`](SOURCE_INVENTORY.md) — provenance and redistribution boundary for material used during development.
- [`MODEL_INPUT_BOUNDARY.md`](MODEL_INPUT_BOUNDARY.md) and [`LOCAL_MODEL_BRIDGE.md`](LOCAL_MODEL_BRIDGE.md) — model-input controls and local adapter.
- [`OWNERSHIP_AND_LICENSE.md`](OWNERSHIP_AND_LICENSE.md) — authorship and licensing boundary.
- [`AUTHORS_NOTE.md`](AUTHORS_NOTE.md) — biological origin of AEL, implementation provenance, verification limits, and zero expectations of maintenance.
- [`EXECUTION_LOG_2026-11-05.md`](EXECUTION_LOG_2026-11-05.md) — dated clean-checkout verification and stabilisation closeout record.
- [`SECURITY.md`](SECURITY.md) — current data-handling boundaries, public experiment-artifact exposure, and limits before sensitive-data use.

## Explicit non-goals

No direct integration into ChatGPT or Claude websites; no paid/cloud API integration; no automatic materiality classifier; no automatic semantic-relevance classifier; no production concurrency service; no fully validated locale-tag service; no claim of automatic model-weight learning; no claim that all AEL mechanisms are complete. Locale Tags remain a documented hypothesis and are not overbuilt here.


## Modular runtime layout

The shared runtime is split into the `ael/` package: database and migrations, canonical AEL ledger, branches, memory, context assembly, provider transport, sessions, checkpoints and revisions. `runtime.py` remains the compatibility entry point for existing imports and CLI usage.

Q-Batch's testing logger and experiment packages are maintained in the separate [Q-Batch repository](https://github.com/memoryprismv1/q-batch-of-evidence). AEL owns only its runtime and canonical ledger. See [ARCHITECTURE_REFACTOR.md](ARCHITECTURE_REFACTOR.md).
