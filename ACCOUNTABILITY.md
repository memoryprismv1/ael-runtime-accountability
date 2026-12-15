# Accountability — Phase 1: Bind

**Status:** Implemented in V2.9.0 and covered by `tests/test_accountability.py`. This is an implementation of the author's scope decisions of 26 November and 7 December 2026. It does not redefine AEL.

## Why this exists

AI cannot anticipate real-world consequences, and it cannot pay for them. AEL shifts consequences back to people: every consequential decision is bound to a named human who cannot later escape it.

The deterrent works **at decision time**. A person who knows a decision is permanently theirs weighs it first, much as a social animal weighs the group's response before acting. Consequences arrive later and sit outside AEL. AEL's job is to make the binding inescapable and the record inspectable.

Phase 1 follows four rules:

- **Record, don't police.** AEL keeps evidence. It does not refuse to record an action because of who attempted it.
- **AI informs, humans decide.** An AI agent cannot own a decision unless it acts for a named human.
- **No added friction.** No "are you sure?" prompts. The binding is the enforcement.
- **The host authenticates.** AEL stores the authority evidence the host supplies; it does not issue it.

## What is recorded

Every canonical event gets an `accountability_json` record when it is appended. The record is part of the append-only row and cannot be updated or deleted.

| Field | Meaning |
| --- | --- |
| `decision_event` | Whether this event commits the chain to a consequence |
| `membership` | `active`, `outside` or `exempt` (system/service and compatibility identities) |
| `owner_id`, `owner_via` | Decision events only: the named human owner, as `actor` or `on_behalf_of` |
| `unowned_reason` | Why no owner could be named (see below) |
| `authority_claim` | The self-declared `authority` label, e.g. `user_direct` |
| `authority_evidence` | Host-supplied proof, e.g. `{"source": "sso", "reference": "session:..."}`; `null` if none |
| `audience` | Decision events only: who was in the decision chain at that moment, with roles |
| `flags` | Accountability gaps found at write time |

### Decision events

These event types are decision events: `branch.selected`, `branch.rejected`, `branch.completed`, `revision.accepted`, `revision.rejected`, `materiality_gate.override`, `context.intervened`, `skill.adopted`, `skill.rejected` and `skill.retired`. Any event with `inference_kind="decision"` also counts.

### Who owns a decision

1. The actor, if the actor is a named human.
2. Otherwise, `on_behalf_of_id`, if that is a named human (for example, an agent acting for a person).
3. Otherwise, nobody. The decision is recorded and flagged `unowned_decision` with a reason:
   - `fallback_identity`: a compatibility identity such as `ael:actor:unknown-user`, the generic assistant or the runtime;
   - `ai_agent_without_human_principal`: an AI agent decided alone;
   - `system_or_service_actor`: a registered system or service decided;
   - `no_named_human`: any other unnamed case.

Compatibility identities can never own a decision, because nobody can be held to them.

### Flags

| Flag | When | Effect |
| --- | --- | --- |
| `unowned_decision` | A decision event has no named human owner | Recorded and shown in every audit. Not blocked (decided 7 Dec 2026). |
| `outside_recorded_participation` | An identified human or agent acts outside a recorded participation period | Recorded and shown in audits. Kept out of the model's active context. |
| `authority_evidence_missing` | A decision claims human authority but the host supplied no evidence | Informational. The claim remains a claim. |
| `unratified_action` | Derived in reports: a delegated execution by a non-human with no owned human decision behind it | Shown in the report. |

## The membership gate (PR #32) is replaced

Before Phase 1, an identified actor outside a participation period was refused before anything was written, so the attempt left no trace. Now the attempt is written, attributed and flagged `outside_recorded_participation`.

Retention is not use. Flagged out-of-period events stay in history but are excluded from the active context, with `projection_status = outside_recorded_participation_retained_in_history`. An out-of-period context intervention does not become the active version and does not advance that resource's version chain.

Two refusals remain, because they protect identity integrity rather than police membership:

- an **unregistered** actor ID is still rejected, since a typo cannot be attributed to anyone;
- malformed `authority_evidence` is rejected before writing.

Hosts that truly want refusal can still call `ael.ledger._assert_actor_is_active` themselves.

## The audience

For each decision event, AEL snapshots who was in the decision chain at that sequence, including passive participants who never acted. That is the social layer: a decider who knows peers are in the chain weighs the decision differently. The audience records **presence only**. It does not prove that anyone read, was notified of, or agreed to the decision.

## Using it

Python:

```python
runtime.decide_branch(
    con, account="acct", project="p", chat="c", branch_id="b1", status="selected",
    actor_id="org:example:dana",
    authority_evidence={"source": "host-sso", "reference": "session:abc123"},
)
report = runtime.accountability_report(con, account="acct", project="p", chat="c")
```

CLI:

```bash
python runtime.py --account acct decide --project p --chat c --id b1 --status selected \
  --actor org:example:dana --authority-evidence '{"source":"host-sso","reference":"session:abc123"}'
python runtime.py --account acct accountability --project p --chat c
```

`record`, `decide` and `revision decide` accept `--actor`, `--on-behalf-of` and `--authority-evidence`.

## Legacy databases

The `accountability_json` column is added with default `'{}'`. Older rows are **not** assessed retroactively; AEL does not guess who owned a past decision. Reports count them as `legacy_events_without_assessment`.

## Not yet covered

- Memory review and disposition decisions are stored in `memory_events`, not the canonical ledger, so they are not yet assessed. Phase 3 completes receipts for supporting operations.
- Decision briefs, presented-information receipts and peer objections belong to Phase 2.
- Hash chaining and an external anchor belong to Phase 3.
- The host still has to supply trustworthy actor IDs and authority evidence. AEL validates their shape, not their truth.
