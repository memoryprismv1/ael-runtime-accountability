# AEL Runtime Test Report — V2.9.0 Phase 1 accountability

**V2.9.0 local validation (7 December 2026):** **105 tests passed** on Python 3.13 in the development environment (90 existing, two of them rewritten for record-and-flag, plus 15 new accountability tests). The multi-agent fixture ran end to end, and the `accountability` CLI reported 4 owned decisions, 0 unowned and 0 out-of-period. GitHub CI has not yet run on V2.9.0; the history below covers earlier versions.

## Phase 1 accountability coverage (`tests/test_accountability.py`)

- A named human's decision records the owner, the claimed authority, host authority evidence, and an audience that includes a passive participant.
- A decision with no host evidence is recorded with `authority_evidence: null` and flagged `authority_evidence_missing`.
- A decision by a fallback identity, an AI agent acting alone, or the system path is recorded and flagged `unowned_decision` with a reason, and still takes effect (record, don't police).
- An AI agent acting `on_behalf_of` a named human makes that human the owner.
- An out-of-period decider is still the owner, is flagged `outside_recorded_participation`, and is absent from the audience; participants who left are absent too.
- Non-decision events are assessed but carry no owner or audience; `inference_kind="decision"` counts as a decision.
- Malformed authority evidence and unregistered actors are refused before anything is written.
- `accountability_json` is covered by the append-only triggers.
- The report counts decisions, owners and flags, and lists a `revision.expanded` whose acceptance had no owner as `unratified_action`.
- The `accountability` CLI prints the report as JSON.
- Legacy databases gain the column; old rows stay unassessed (`{}`) and are counted, not guessed.

## Changed behaviour: participation (rewritten tests)

- Actions by an identified actor before joining and after leaving are **recorded and flagged** `outside_recorded_participation`, not rejected. They stay in history and are excluded from active context with `outside_recorded_participation_retained_in_history`.
- A pre-join branch proposal is recorded and flagged.
- A context intervention from an unjoined actor is recorded and flagged, does not reach the model input, and does not advance the version chain. A stale expected previous hash is still rejected.
- The strict `_assert_actor_is_active` helper still raises for hosts that want refusal.


**Latest merged-feature CI:** PR [#37](https://github.com/memoryprismv1/ael-runtime-accountability/pull/37), run [#478](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42469697312), passed **90 tests on Python 3.11, 3.12 and 3.13**.  
**Critical skill-review CI:** PR [#39](https://github.com/memoryprismv1/ael-runtime-accountability/pull/39), run [#488](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42472677789), passed **90 tests on each of Python 3.11, 3.12 and 3.13**. This run includes the narrowed candidate, explicit scope review and stronger assertions. The candidate remains pending independent human/team adoption review.

**Prior merged baseline:** PR [#31](https://github.com/memoryprismv1/ael-runtime-accountability/pull/31), workflow run [#442](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42375531422), passed 82 tests on Python 3.11/3.12/3.13. PR [#30](https://github.com/memoryprismv1/ael-runtime-accountability/pull/30) introduced the schema-v3 participant registry and actor attribution. The 3 shared-logger tests and experiment/method/historical-analysis tests are in the separate [Q-Batch repository](https://github.com/memoryprismv1/q-batch-of-evidence), not this AEL suite.

## Participant enforcement coverage (V2.8.1, superseded by V2.9.0)

- *Historical:* the identified human/AI actor was rejected before joining, accepted within an active period, and rejected after leaving. V2.9.0 records and flags instead.
- *Historical:* a rejected pre-join branch proposal left no branch row behind. V2.9.0 records and flags the proposal.
- Existing half-open join/leave and re-entry semantics remain covered.
- Membership remains distinct from approval permission; no role/capability authorization matrix is implemented yet.

## New external context intervention coverage

- A context intervention changes the provider-facing working context and its SHA-256 audit hash while the user/assistant message transcript remains unchanged.
- Only the latest intervention for each resource ID is injected; prior versions remain in immutable history.
- An unjoined actor cannot change the active context. V2.9.0 records the attempt and flags it.
- A stale expected previous hash is rejected.
- The intervention content and resource/version/source/actor metadata remain separate from the sidecar data sent to the model.


## Multi-agent accountability and portable skill example

- The deterministic fixture now has four humans and four separately identified agents: analysis, review, implementation and validation.
- Agent messages are attributed to their registered speaker with assistant provenance and no human decision authority. Human messages and human decisions remain separately attributed.
- The scenario preserves a reviewer challenge, an initial approach rejected after a validation finding, a revised approach, independent validation, a passive manager's participation, and requester re-entry.
- `examples/team-skill/portable-skill-log.json` is a manually curated, anonymised candidate distilled from synthetic fixture evidence. It retains applicability, limitations, validation status and source step references while excluding participant identity, scope identifiers and raw dialogue.
- The skill is validated only within this synthetic fixture. No automatic extraction or outside applicability is claimed.


## Second portable-skill scenario: source reconciliation

- A separate clean SQLite database runs an unrelated synthetic evidence-synthesis scenario with a human requester/decision-maker and four distinct agents.
- Two synthetic sources report opposite movements but use different measures, coverage and comparison periods. An initial combined causal interpretation is challenged and rejected; a source-separated, qualified brief is selected, checked and completed.
- The portable candidate `examples/team-skill/source-grounded-claim-reconciliation.json` preserves source-comparability checks, uncertainty and causal limits.
- The test compares its top-level fields with the first chunk-boundary skill record and verifies exclusion of participant identities, scope identifiers, and the scenario's source-specific figures.
- Both candidates use the same 14 top-level fields but different problem patterns, methods, applicability and limitations. This supports outer-format reuse across these two synthetic cases; it does not prove completeness of a universal schema.
- CI [run #468](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42468770147) passed 89 tests on all three Python versions.


## Repository-derived portable skill: actor, provenance and authority

- The third candidate `examples/team-skill/actor-provenance-authority-separation.json` is grounded in the real AEL PR #35 correction. Before the fix, the shared fixture message path applied user provenance, direct-user authority and user-statement classification to all speakers.
- The correction derives attribution from the registered speaker. The skill generalises this into a review method for adding actor types to shared event-writing paths.
- Provenance points to the public repository, merged PR, commit, source files and tests. The portable file excludes participant names/IDs, account/project/chat identifiers and raw conversation text.
- The test verifies that this record uses the same 14 top-level fields as both synthetic skills, that its source references are correct, and that its review status remains pending before adoption.
- CI [run #478](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42469697312) passed 90 tests on all three Python versions.
- This is a real repository engineering correction, not a production incident. No live hosted multi-agent platform was tested. The extraction itself remains a candidate pending independent human/team review.


## Critical scope review of the repository-derived skill

- Reviewed the skill against the actual PR #35 diff and fixture integration test.
- Narrowed the source claim to the deterministic CSV fixture runner; no production adapter or core ledger append change is implied.
- Made clear that the fixture's human `user_direct` value is a scenario convention, not authentication or permission evidence.
- Removed unsupported generalisation about represented-principal and recorder fields. Recorded that service/system/unknown branches in the mapping are not all independently exercised by the PR #35 scenario.
- Added `examples/team-skill/REVIEW_ACTOR_PROVENANCE_SKILL.md` and tests for the corrected source scope, authority warning, and coverage limitation.
- The candidate's critical scope review is complete; independent human/team adoption review remains pending. CI does not approve skill adoption.

## Prior coverage retained

- Declared section changes pass; out-of-scope edits, vague locators, stale bases and no-op changes fail closed.
- Model input allowlist contains only bounded working context and current user message.
- Append-only history, rejected-branch isolation, pivot reset, circuit-breaker behavior, provenance/authority/truth/inference separation, source-linked memory review/promotion, separate retention/use disposition, applicability-tag matching, checkpoint recovery, bounded context and protected overflow.
- Repeated checkpoint exports retain their own files and continue to match the snapshot hashes recorded in SQLite; path-like project/chat identifiers are encoded so exported files remain under the requested output directory.
- Delta approval, base-hash pinning, post-expansion scope conformance and release-readiness checks.
- Mocked Ollama request/response serialization, response parsing, persistence, token-free local connection and separate audit sidecar.
- SQLite failure-injection coverage: a rejected event insert leaves no phantom event, the connection accepts a later valid append, and the persisted event set remains correct after closing and reopening the database.

## Real-model status

Ollama was **not installed in the development environment**. No real inference, answer-quality, latency, hardware performance or true model-tokenizer/context-window test was performed. Mock-server and fixture tests verify runtime invariants and request/response integration, not actual hosted ChatGPT behaviour or live shared-project context delivery.

## Remaining limits

The canonical event append path records and flags out-of-period actions for explicitly identified human/AI actors; direct supporting-table paths such as memory lifecycle events and checkpoint creation are not yet assessed (Phase 3). Membership is not approval authority. External context intervention support is currently chat-scoped and requires a host adapter to supply trusted actor identity and source references. The conformance checker verifies structural scope, not semantic intent. The offline context counter is approximate. This is not the complete AEL runtime.
