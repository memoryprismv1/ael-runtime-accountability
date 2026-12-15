# AEL implementation log

This is the chronological engineering record for changes to the AEL Runtime repository. It records implementation, rationale, verification, and remaining work. It is not a replacement for the author's AEL framework, source essays, or specifications.

## 7 December 2026 — V2.9.0, Phase 1: bind decisions to accountable humans

**Why:** The author's framing: AI cannot anticipate real-world consequences or pay for them, so AEL binds each consequential decision to a named human who cannot escape the future consequences clause. The deterrent works at decision time. AEL records and exposes; it does not police. The author settled the open design questions on 7 December 2026: record-and-flag for unowned decisions, receipts for every decision, any named participant may adopt a skill, pluggable signed-file anchor, and peer objections both shown before deciding and kept afterwards.

**Changed:**

- New `ael/accountability.py`. Every canonical event is assessed at append time. Decision events name a human owner (actor, or `on_behalf_of` human) and store an audience snapshot. Flags: `unowned_decision`, `outside_recorded_participation`, `authority_evidence_missing`. `accountability_report()` also derives `unratified_action`.
- New append-only `events.accountability_json` column, migrated additively. Legacy rows stay `{}` and are not assessed retroactively.
- The PR #32 membership gate is replaced by record-and-flag. Out-of-period events are excluded from active context. Out-of-period context interventions do not become active and do not advance the version chain. `branches.propose_branch` no longer pre-checks membership. Unregistered actors are still refused.
- `append_event`, `decide_branch`, `reject_branch`, `decide_revision` and `record_context_intervention` accept `authority_evidence` (and `on_behalf_of_id` where it was missing).
- CLI: new `accountability` command; `record`, `decide` and `revision decide` accept `--actor`, `--on-behalf-of` and `--authority-evidence`. `main()` accepts an argv list.
- Docs: new `ACCOUNTABILITY.md`; README now opens with why AEL exists; scope, ledger-format, context-intervention, security, roadmap, design-alignment, version and test-report docs updated. Stale counts (57/90) corrected.

**Verification:** 105 tests passed locally on Python 3.13 (two participation tests rewritten for the new behaviour, 15 new). The multi-agent fixture ran end to end; its accountability report shows 4 owned decisions by the named approver, a passive manager in every audience, and `authority_evidence_missing` on each decision because the fixture supplies no host evidence. GitHub CI has not run on this version.

**Boundary:** Flags are evidence, not verdicts. The audience records presence, not reading or consent. Authority evidence is validated for shape, not truth; the host is responsible for it. Memory-review decisions in `memory_events` are not yet assessed (Phase 3). Decision briefs, presented-information receipts and peer objections are Phase 2.

## 7 November 2026 — Multi-user accountability and context intervention

### PR [#30](https://github.com/memoryprismv1/ael-runtime-accountability/pull/30): schema-v3 participant ledger

**Merged commit:** `1eb82061768f2b9a84a1e6f066bc3d64c3792406`

**Why:** An action log alone cannot show who was part of the decision chain but did not act. Actor attribution needed stable identities; passive participants and re-entry needed to remain historically reconstructable.

**Changed:** Added account-scoped participant identities; actor, represented-principal and recorder references; repeated participation periods with half-open event-sequence boundaries; schema-v3 export; additive migration that does not invent legacy identities; APIs for register/join/leave/reconstruct.

**Verification:** PR CI passed 79 tests across Python 3.11, 3.12 and 3.13.

**Boundary:** Membership records presence in the chain; it does not prove that a person read a message, was notified, understood it, or had authority to approve.

### PR [#31](https://github.com/memoryprismv1/ael-runtime-accountability/pull/31): CSV multi-user workflow fixture

**Merged commit:** `292fc42bcd7e0f4c930391fe69da17e910072c67`

**Why:** The host platform's participant list and multi-user transport were not available as a source to test against. A deterministic fixture was needed to exercise the ledger without inventing a new chat UI.

**Changed:** Added an idempotent roster importer, CSV workflow runner, six example identities and a 16-step simulated workflow. It demonstrates a manager joining late, being present through proposal/approval without acting, separate assistant proposer and human approver, and a requester leaving and rejoining.

**Verification:** PR CI [#442](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42375531422) passed 82 tests across Python 3.11, 3.12 and 3.13.

**Boundary:** This is a deterministic AEL integration fixture, not a live ChatGPT or hosted multi-user adapter.

### PR [#32](https://github.com/memoryprismv1/ael-runtime-accountability/pull/32): active membership and external context interventions

**Merged commit:** `301fb4bec68829460509851d83d2e225a859faad`

**Why:** The participant registry initially recorded membership but did not stop an explicitly identified person from acting before joining or after leaving. Separately, changes to shared instructions/context can alter what a model receives without changing the visible message transcript.

**Changed:**

- Added active-membership checks at the canonical event append boundary for explicitly identified human/AI actors, using the existing half-open participation intervals.
- Preserved explicit exceptions for reserved compatibility actors and system/service identities.
- Added a pre-write actor membership check to branch proposals, so a rejected action does not leave a branch row behind.
- Added `record_context_intervention`, which appends a versioned `context.intervened` event with resource ID/type, actor, authority, source reference, previous/current content hashes, and exact context text.
- Hydration injects only the latest version per resource; earlier versions remain in canonical history.
- Context intervention content is protected during packing; its metadata is included in the audit sidecar, not as separate sidecar material in provider input.
- Updated the README, multi-user format, context intervention guide, test report, roadmap and handoff.

**Verification:** PR CI [#445](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42377856668) passed 85 tests on each of Python 3.11, 3.12 and 3.13. The passing run was on the PR head immediately before merge; the merged commit contains the same tested code plus the final documentation.

**Boundary:** The experiment demonstrates that AEL can represent a context intervention which changes hydrated model input while leaving the user/assistant message transcript untouched. It does not reproduce live ChatGPT shared-project behaviour or prove that an external platform delivered the context to a real model request.

## Current limits carried forward

1. **Supporting action paths:** Active-membership enforcement is at the canonical event append boundary and before branch-proposal writes. Direct supporting-table operations—especially memory lifecycle rows and checkpoint creation—still need review so they cannot bypass the same boundary.
2. **Approval permission:** Membership is not permission. A separate capability/delegation policy is not implemented. In particular, a role string such as `approver` must not itself be treated as proof of authority.
3. **Context scope:** Intervention tracking is currently scoped to one account/project/chat. Cross-chat propagation of project instructions or context files is not implemented.
4. **Host integration:** A future adapter needs authenticated participant identities, reliable join/leave events, trusted resource identity/source, and correlation between the AEL event and the actual model-input hash.
5. **Live model/platform evidence:** Current tests establish deterministic ledger and model-input construction properties. They do not establish real-model quality or hosted ChatGPT behaviour.

## Repository boundaries preserved

- AEL runtime events and context-intervention records belong in this repository.
- Q-Batch owns experiment execution, shared experiment logging and cross-run evidence.
- The Differential was not modified by PRs #30–#32. It remains reference material unless a separate write is justified and explicitly approved.


## 7 November 2026 — Accountability-first scope and controlled context reuse

**Reason for clarification:** AEL was drifting in implementation discussion toward managing workflows and distributing context between chats. The author clarified that AEL is primarily an **accountability mechanism**, with additional benefits of providing the user more optionality and thinking space. AEL may help examine workflows; it does not own or manage them.

**Design correction:**

- Recast participant identity, actor attribution and authority as separate accountability facts. Do not assume membership or a role label grants permission.
- Put PR #32's active-membership rejection gate under design review. An attempted action outside the recorded participation period can itself be evidence; rejecting it before creating an accountability record may conceal it. No code rollback or change was made as part of this documentation update.
- Reframe supporting-operation work as complete attribution and provenance receipts for AEL's own actions, not as a mandate to enforce external workflow policy.
- Reframe cross-chat context propagation as **controlled context reuse**: a new similar project can selectively reuse an applicable method or lesson from prior work, with source, version/hash, applicability conditions, sensitivity boundary and user selection recorded.
- Prefer selective retrieval of reusable knowledge over importing whole prior conversations. Keep project-sensitive information within the host/organisation's authorised scope. Organisation ownership does not imply universal project access.
- Inspect the existing memory candidate/review/use pipeline before proposing a new context-sharing subsystem.

**Document:** [AEL_SCOPE_AND_CONTEXT_REUSE.md](AEL_SCOPE_AND_CONTEXT_REUSE.md). This is an implementation-design clarification, not a new AEL framework specification. No runtime code, Q-Batch files or Differential files were changed by this clarification.


## 7 November 2026 — PR #33: accountability-first scope clarification

**Merge commit:** `95cec7e2f7236d66a65d7e0851a3528a980fb37f`

**Changed:** Added [AEL_SCOPE_AND_CONTEXT_REUSE.md](AEL_SCOPE_AND_CONTEXT_REUSE.md) and aligned the README, roadmap, handoff, participant-ledger notes and context-intervention guide.

**Recorded boundary:** AEL provides accountability, optionality and thinking space; it does not manage end-to-end workflows or administer organisational permissions. PR #32's active-membership rejection gate is under design review because an out-of-period action attempt may itself be evidence worth preserving. Cross-project work is framed as controlled, selective reuse of applicable knowledge with provenance and sensitivity boundaries, not blanket context propagation.

**Verification:** Documentation-only PR [#33](https://github.com/memoryprismv1/ael-runtime-accountability/pull/33), workflow run [#455](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42394886609), passed the existing 85-test suite on Python 3.11, 3.12 and 3.13. No runtime code changed.


## 8 November 2026 — PR #34: simple human/agent participant roster type

**PR:** [#34](https://github.com/memoryprismv1/ael-runtime-accountability/pull/34)

**Why:** The example participant roster required the internal `participant_type` vocabulary, even though the roster only needs to distinguish humans from agents. This made the list unnecessarily cumbersome and exposed runtime-specific categories to fixture authors.

**Changed:** Added an optional `type` column accepting only `human` or `agent`. Blank values and an omitted column default to `human`; agents must be explicitly marked `agent`. The importer maps `agent` to the existing internal `ai_agent` value so the database's system/service/unknown distinctions remain intact. Legacy `participant_type` CSVs remain accepted; specifying both columns is rejected as ambiguous. Updated the example roster and fixture documentation.

**Verification:** PR CI [run #459](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42466162643) passed 87 tests on Python 3.11, 3.12 and 3.13. Tests cover blank/default human, omitted column, explicit agent mapping, invalid values rejected before any identity is written, and the mixed participant example.

**Boundary:** This changes roster representation and fixture import only. It does not change identity authentication, membership, authority, action attribution or workflow behavior.


## 8 November 2026 — PR #35: multi-agent accountability scenario and portable skill example

**PR:** [#35](https://github.com/memoryprismv1/ael-runtime-accountability/pull/35)

**Why:** The existing multi-user fixture had one agent and recorded every message as a user statement. That could not demonstrate a team with distinct agent contributions, disagreement and review, or produce a useful example of generalised knowledge that could travel without the project transcript.

**Changed:**

- Expanded the deterministic roster to four humans and four explicitly typed agents: analysis, review, implementation and validation.
- Made fixture message attribution speaker-aware. Human messages retain user provenance and direct-user authority; agent messages retain assistant provenance and no human decision authority. Each agent has its own participant identity.
- Expanded the scenario to 27 steps. A reviewer challenges the initial analysis; two agent-authored alternatives are recorded; a human selects a prototype for evaluation; independent validation finds a boundary defect; the human rejects that approach; a revised proposal is selected, implemented and independently validated; the human records completion.
- Kept a passive manager who joins after the initial problem statement, remains present during the decision chain, and never acts. The requester leaves and rejoins under the same participant identity.
- Added [the portable skill-log example](examples/team-skill/portable-skill-log.json). It distils a boundary-checking lesson from the synthetic ledger scenario, retaining applicability, method, limitations, validation status and source fixture step references while omitting participant names/IDs, account/project/chat identifiers and raw conversation text.
- Added documentation and tests for separate agent attribution, human decisions, disagreement, validation, passive presence, re-entry and identity-free skill output.

**Verification:** PR CI [run #462](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42467690594) passed 88 tests on Python 3.11, 3.12 and 3.13.

**Boundary:** The scenario is deterministic and synthetic; it does not simulate independent model cognition or a live multi-agent host. The skill file is manually curated, not automatically extracted, and is validated only within this fixture. It is a candidate for reuse, not a universal rule. No workflow permission system or organisation ACL was added.


## 8 November 2026 — PR #36: second portable-skill scenario

**PR:** [#36](https://github.com/memoryprismv1/ael-runtime-accountability/pull/36)

**Why:** A single example could overfit the portable skill record to one engineering/process lesson. A materially different scenario was needed to test whether the same record structure could carry a different class of team learning without flattening its meaning.

**Changed:**

- Added a separate clean-database fixture for source-grounded evidence synthesis, with one human requester, one human decision-maker and four distinct agents for research, counterevidence, synthesis and verification.
- Used two synthetic source statements with different measures, coverage and comparison periods. The agents identify that apparent disagreement does not establish a directly comparable trend or cause.
- Recorded a proposed combined causal narrative, the human's rejection of that interpretation, a source-separated alternative, independent wording verification, and human completion.
- Added [a second portable skill candidate](examples/team-skill/source-grounded-claim-reconciliation.json). It uses the same 14 top-level fields as the chunk-boundary candidate but contains a different problem pattern, method, applicability and limitations.
- The portable record omits participant names/IDs, account/project/chat identifiers and the scenario's source-specific percentages. Source file and step references are retained for traceability to the synthetic evidence.
- Added tests for isolated database execution, speaker attribution, agent/human provenance, human decisions, identity/scope/number exclusion and top-level record compatibility. Updated the skill examples README and repository documentation.

**Verification:** PR CI [run #468](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42468770147) passed 89 tests on Python 3.11, 3.12 and 3.13.

**What this establishes:** The same outer record fields can express two different lessons from two synthetic scenarios. It is a compatibility signal for the current examples, not proof of a complete or universal skill schema.

**Boundary:** Both source scenarios are synthetic and each skill is validated only within its own fixture. The extraction remains manual. No automatic extractor, organisation-wide distribution service, permission system or real-world evidence-quality claim was added.


## 8 November 2026 — PR #37: portable skill from real actor-attribution correction

**PR:** [#37](https://github.com/memoryprismv1/ael-runtime-accountability/pull/37)  
**Merge commit:** `b0984e4231d41ccd08db2ce933fda7a52c69dfd4`

**Why:** After two synthetic examples, a third lesson was needed from an actual engineering change to test the portable format against real repository provenance and test evidence.

**Source experience:** Before PR #35, the shared fixture `message` path applied human-only defaults—user provenance, direct-user authority and user-statement classification—to every speaker. Adding agents made that mapping incorrect. PR #35 corrected the path to resolve the registered speaker and map the event fields appropriately.

**Changed:**

- Added [`actor-provenance-authority-separation.json`](examples/team-skill/actor-provenance-authority-separation.json), a portable candidate advising teams to trace actor identity, provenance and authority through shared event-writing paths when adding actor types.
- Preserved public source provenance: repository, PR #35, merged commit, source files and test names. Excluded participant names/IDs, account/project/chat identifiers and raw conversation text.
- Explicitly marked the skill as `tested_in_originating_repository_pending_skill_review` with `pending_independent_human_review_before_adoption`. Passing code tests is not approval of the extracted lesson.
- Added tests that compare the new record's 14 top-level fields with both existing skill examples, validate its source references and exclusions, and check its pending-review status.
- Updated the portable-skill guide, repository README and handoff.

**Verification:** PR CI [run #478](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42469697312) passed 90 tests on Python 3.11, 3.12 and 3.13.

**Boundary:** This is a real AEL repository engineering correction and code/test evidence, not a production incident or live hosted-platform integration. The extraction is pending independent human/team review. It does not add an automatic extractor, permission system or organisation-wide distribution mechanism.


## 8 November 2026 — Critical scope review of repository-derived actor attribution skill

**Work branch:** `review-refine-actor-attribution-skill` (PR pending)

**Why:** The first skill extraction was faithful to the existence of the PR #35 correction, but its method extended beyond the demonstrated source. In particular, it blurred a fixture runner with a production event path, treated a fixture's human `user_direct` convention too much like authority evidence, and discussed represented principals/recorders as if the change exercised them.

**Review and corrections:**

- Narrowed the source scope to `ael/multiuser_fixtures.py`'s deterministic CSV fixture runner. It does not demonstrate that the core ledger append boundary or a live host adapter performs the same mapping.
- Clarified that the fixture maps a human participant to `user_direct` as a scenario convention. That is not authentication, permission or authorisation evidence and must not be copied as a production default.
- Made the receiving system inspect its own fields and transport evidence instead of assuming that participant type alone proves event source/provenance.
- Removed implied evidence for represented-principal and recorder fields; an on-behalf-of relationship is now conditional on an actual supported field and explicit evidence.
- Recorded that the PR #35 integration scenario asserts human and agent cases, but does not independently exercise every service/system/unknown mapping present in the code.
- Added [`REVIEW_ACTOR_PROVENANCE_SKILL.md`](examples/team-skill/REVIEW_ACTOR_PROVENANCE_SKILL.md), an explicit critical review with findings, corrections, refined practice and limits.
- Updated the portable record validation status to `originating_fixture_reviewed_human_adoption_pending`. Critical scope review is complete; independent human/team adoption remains pending.
- Strengthened the existing skill test to check the narrowed source scope, the authority caveat and the untested-branch limitation.

**Boundary:** This review does not implement new authentication, permission handling, recorder attribution or on-behalf-of fields. It only improves the fidelity and portability of the extracted candidate. AEL CI validates the fixture/test behaviour, not adoption or utility at another organisation.


## 8 November 2026 — PR #39: critical scope review of actor attribution skill

**PR:** [#39](https://github.com/memoryprismv1/ael-runtime-accountability/pull/39)  
**Merge commit:** `c0fe725b8982165bb5d48d8835b7efad9e52af1b`

**Why:** The initial extraction from PR #35 was directionally useful but broader than the source evidence. It blurred the fixture runner with production infrastructure and associated a human fixture default too closely with real authority.

**Review:** Added [`REVIEW_ACTOR_PROVENANCE_SKILL.md`](examples/team-skill/REVIEW_ACTOR_PROVENANCE_SKILL.md). Narrowed the skill to speaker-aware classification in a shared message/event path; named the deterministic fixture runner as the actual source; warned that fixture `user_direct` is not authentication or permission evidence; removed implied evidence for recorder/represented-principal fields; and recorded the service/system/unknown branch coverage gap in the PR #35 scenario.

**Validation status:** The skill now says `originating_fixture_reviewed_human_adoption_pending`. Critical scope review is complete; independent human/team adoption remains pending. The strengthened test checks the exact evidence boundary and authority warning.

**Verification:** PR #39 final CI [run #488](https://github.com/memoryprismv1/ael-runtime-accountability/actions/runs/42472677789) passed 90 tests on Python 3.11, 3.12 and 3.13.

**Boundary:** No runtime code, authentication, permissions, recorder model or delegated-principal implementation changed. This work improves the extracted candidate's accuracy and portability; it does not certify independent adoption or general effectiveness.
