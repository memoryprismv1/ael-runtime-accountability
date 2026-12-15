"""Phase 1 accountability: bind decisions to accountable humans, record instead of refuse.

AI cannot anticipate real-world consequences or pay for them. AEL therefore binds
each consequential decision to a named human owner and preserves an inspectable
record. This module assesses every canonical event at append time and returns an
``accountability`` record that is stored with the event:

* whether the event is a *decision event*;
* the human owner of that decision, if one can be named;
* accountability flags (``unowned_decision``, ``outside_recorded_participation``,
  ``authority_evidence_missing``);
* host-supplied authority evidence, kept separate from the self-declared
  ``authority`` label;
* the *audience*: who was in the decision chain when the decision was made.

The guiding rule is *record, don't police*. An action that falls outside the
recorded participation history is kept and flagged, never silently dropped.
Whether such an action was permitted is the host's decision, not AEL's.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any

from .config import (
    UNKNOWN_USER_ACTOR_ID, UNKNOWN_EXTERNAL_ACTOR_ID, UNKNOWN_ACTOR_ID,
    ASSISTANT_ACTOR_ID, SYSTEM_ACTOR_ID,
)

ACCOUNTABILITY_SCHEMA_VERSION = 1

# Event types that commit the decision chain to a consequence. Any event whose
# inference_kind is 'decision' is also treated as a decision event.
DECISION_EVENT_TYPES = frozenset({
    'branch.selected', 'branch.rejected', 'branch.completed',
    'revision.accepted', 'revision.rejected',
    'materiality_gate.override',
    'context.intervened',
    'skill.adopted', 'skill.rejected', 'skill.retired',
})

# Compatibility identities. They keep older callers working but can never own
# a decision, because nobody can be held to them.
FALLBACK_ACTOR_IDS = frozenset({
    UNKNOWN_USER_ACTOR_ID, UNKNOWN_EXTERNAL_ACTOR_ID, UNKNOWN_ACTOR_ID,
    ASSISTANT_ACTOR_ID, SYSTEM_ACTOR_ID,
})

# Authority labels that claim a human granted or exercised authority.
HUMAN_AUTHORITY_CLAIMS = frozenset({
    'user_direct', 'user_ratified_recommendation', 'delegated_execution',
})

FLAG_UNOWNED_DECISION = 'unowned_decision'
FLAG_OUTSIDE_PARTICIPATION = 'outside_recorded_participation'
FLAG_AUTHORITY_EVIDENCE_MISSING = 'authority_evidence_missing'
FLAG_UNRATIFIED_ACTION = 'unratified_action'  # derived in reports, not stored

ALL_FLAGS = (
    FLAG_UNOWNED_DECISION, FLAG_OUTSIDE_PARTICIPATION,
    FLAG_AUTHORITY_EVIDENCE_MISSING, FLAG_UNRATIFIED_ACTION,
)

OUTSIDE_PARTICIPATION_PROJECTION_STATUS = 'outside_recorded_participation_retained_in_history'


def is_decision_event(event_type: str, inference_kind: str | None = None) -> bool:
    return event_type in DECISION_EVENT_TYPES or inference_kind == 'decision'


def _participant(con: sqlite3.Connection, account: str, participant_id: str | None) -> sqlite3.Row | None:
    if not participant_id:
        return None
    return con.execute(
        'SELECT participant_id,participant_type,identity_source FROM participants '
        'WHERE account_id=? AND participant_id=?',
        (account, participant_id),
    ).fetchone()


def _is_named_human(row: sqlite3.Row | None) -> bool:
    return bool(row and row['participant_type'] == 'human'
                and row['participant_id'] not in FALLBACK_ACTOR_IDS)


def _next_seq(con: sqlite3.Connection) -> int:
    return con.execute('SELECT COALESCE(MAX(seq),0)+1 FROM events').fetchone()[0]


def membership_status(
    con: sqlite3.Connection, *, account: str, project: str, chat: str,
    actor_id: str, event_type: str, metadata: dict | None = None,
    at_seq: int | None = None,
) -> str:
    """Return ``exempt``, ``active`` or ``outside`` for an actor at the next sequence.

    Reserved compatibility actors and system/service identities are exempt, as is
    a participant recording their own join. Everyone else is ``active`` only inside
    a recorded half-open participation period for this chat (or matching workflow).
    Unregistered actors raise: an identity typo cannot be attributed to anyone.
    """
    row = _participant(con, account, actor_id)
    if not row:
        raise ValueError(f'Actor is not registered: {actor_id}')
    if actor_id in FALLBACK_ACTOR_IDS:
        return 'exempt'
    if row['participant_type'] in {'system', 'service'} or row['identity_source'] == 'system':
        return 'exempt'
    metadata = metadata or {}
    if event_type == 'participant.joined' and metadata.get('participant_id') == actor_id:
        return 'exempt'
    seq = at_seq if at_seq is not None else _next_seq(con)
    active = con.execute(
        """SELECT 1 FROM participation_periods
           WHERE account_id=? AND project_id=? AND chat_id=?
             AND (workflow_id IS NULL OR workflow_id=?)
             AND participant_id=? AND effective_from_seq<=?
             AND (effective_until_seq IS NULL OR ?<effective_until_seq)
           LIMIT 1""",
        (account, project, chat, metadata.get('workflow_id'), actor_id, seq, seq),
    ).fetchone()
    return 'active' if active else 'outside'


def audience_at(
    con: sqlite3.Connection, *, account: str, project: str, chat: str,
    seq: int, workflow_id: str | None = None,
) -> list[dict[str, Any]]:
    """Participants in the decision chain at ``seq`` (presence only, not reading or consent)."""
    rows = con.execute(
        """SELECT pp.participant_id, p.participant_type, pp.role, pp.workflow_id
           FROM participation_periods pp
           JOIN participants p ON p.account_id=pp.account_id AND p.participant_id=pp.participant_id
           WHERE pp.account_id=? AND pp.project_id=? AND pp.chat_id=?
             AND (pp.workflow_id IS NULL OR pp.workflow_id=?)
             AND pp.effective_from_seq<=?
             AND (pp.effective_until_seq IS NULL OR ?<pp.effective_until_seq)
           ORDER BY pp.participant_id, pp.role""",
        (account, project, chat, workflow_id, seq, seq),
    ).fetchall()
    return [dict(r) for r in rows]


def _validate_authority_evidence(evidence: Any) -> dict | None:
    if evidence is None:
        return None
    if not isinstance(evidence, dict) or not evidence:
        raise ValueError('authority_evidence must be a non-empty dict supplied by the host')
    for key in ('source', 'reference'):
        value = evidence.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'authority_evidence requires a non-empty {key!r} string')
    json.dumps(evidence)  # must be serialisable
    return dict(evidence)


def assess_event(
    con: sqlite3.Connection, *, account: str, project: str, chat: str,
    event_type: str, inference_kind: str, authority: str,
    actor_id: str, on_behalf_of_id: str | None = None,
    metadata: dict | None = None, authority_evidence: dict | None = None,
) -> dict[str, Any]:
    """Build the accountability record for an event about to be appended."""
    metadata = metadata or {}
    evidence = _validate_authority_evidence(authority_evidence)
    seq = _next_seq(con)
    flags: list[str] = []
    record: dict[str, Any] = {
        'schema_version': ACCOUNTABILITY_SCHEMA_VERSION,
        'decision_event': is_decision_event(event_type, inference_kind),
        'membership': membership_status(
            con, account=account, project=project, chat=chat, actor_id=actor_id,
            event_type=event_type, metadata=metadata, at_seq=seq,
        ),
        'authority_claim': authority,
        'authority_evidence': evidence,
    }
    if record['membership'] == 'outside':
        flags.append(FLAG_OUTSIDE_PARTICIPATION)

    if record['decision_event']:
        actor_row = _participant(con, account, actor_id)
        behalf_row = _participant(con, account, on_behalf_of_id)
        if _is_named_human(actor_row):
            record['owner_id'], record['owner_via'] = actor_id, 'actor'
        elif _is_named_human(behalf_row):
            record['owner_id'], record['owner_via'] = on_behalf_of_id, 'on_behalf_of'
        else:
            record['owner_id'], record['owner_via'] = None, None
            if actor_id in FALLBACK_ACTOR_IDS:
                reason = 'fallback_identity'
            elif actor_row and actor_row['participant_type'] in {'system', 'service'}:
                reason = 'system_or_service_actor'
            elif actor_row and actor_row['participant_type'] == 'ai_agent':
                reason = 'ai_agent_without_human_principal'
            else:
                reason = 'no_named_human'
            record['unowned_reason'] = reason
            flags.append(FLAG_UNOWNED_DECISION)
        if authority in HUMAN_AUTHORITY_CLAIMS and evidence is None:
            flags.append(FLAG_AUTHORITY_EVIDENCE_MISSING)
        record['audience'] = audience_at(
            con, account=account, project=project, chat=chat, seq=seq,
            workflow_id=metadata.get('workflow_id'),
        )
    record['flags'] = flags
    return record


def event_accountability(event: dict) -> dict[str, Any]:
    """Parsed accountability record for an event row ({} for legacy rows)."""
    raw = event.get('accountability_json') if isinstance(event, dict) else None
    return json.loads(raw or '{}')


def event_flags(event: dict) -> list[str]:
    return list(event_accountability(event).get('flags', []))


def is_outside_participation(event: dict) -> bool:
    return FLAG_OUTSIDE_PARTICIPATION in event_flags(event)


def _unratified_actions(con: sqlite3.Connection, account: str, events: list[dict]) -> list[dict]:
    """Delegated executions by non-humans with no owned human decision behind them."""
    owned_acceptance_hashes = set()
    for e in events:
        if e['event_type'] == 'revision.accepted':
            acc = event_accountability(e)
            if acc.get('owner_id'):
                owned_acceptance_hashes.add(json.loads(e['metadata_json'] or '{}').get('proposal_hash'))
    result = []
    for e in events:
        if e['authority'] != 'delegated_execution':
            continue
        actor = _participant(con, account, e['actor_id'])
        if _is_named_human(actor):
            continue
        if _is_named_human(_participant(con, account, e.get('on_behalf_of_id'))):
            continue
        if e['event_type'] == 'revision.expanded':
            proposal_hash = json.loads(e['metadata_json'] or '{}').get('proposal_hash')
            if proposal_hash in owned_acceptance_hashes:
                continue
            reason = 'no_owned_acceptance_for_this_proposal'
        else:
            reason = 'no_named_human_principal'
        result.append({'seq': e['seq'], 'event_id': e['event_id'], 'event_type': e['event_type'],
                       'actor_id': e['actor_id'], 'flag': FLAG_UNRATIFIED_ACTION, 'reason': reason})
    return result


def accountability_report(con: sqlite3.Connection, *, account: str = 'default',
                          project: str, chat: str) -> dict[str, Any]:
    """Summarise who decided what in one scope, and list every accountability gap."""
    from .ledger import scope_events
    events = scope_events(con, account, project, chat)
    decisions, flagged = [], []
    legacy_unassessed = 0
    for e in events:
        acc = event_accountability(e)
        if not acc:
            legacy_unassessed += 1
            continue
        if acc.get('decision_event'):
            decisions.append({
                'seq': e['seq'], 'event_id': e['event_id'], 'event_type': e['event_type'],
                'actor_id': e['actor_id'], 'owner_id': acc.get('owner_id'),
                'owner_via': acc.get('owner_via'), 'authority_claim': acc.get('authority_claim'),
                'authority_evidence': acc.get('authority_evidence'),
                'audience': [a['participant_id'] for a in acc.get('audience', [])],
                'flags': acc.get('flags', []),
            })
        if acc.get('flags'):
            flagged.append({'seq': e['seq'], 'event_id': e['event_id'], 'event_type': e['event_type'],
                            'actor_id': e['actor_id'], 'flags': acc['flags'],
                            'unowned_reason': acc.get('unowned_reason')})
    unratified = _unratified_actions(con, account, events)
    counts = {flag: 0 for flag in ALL_FLAGS}
    for item in flagged:
        for flag in item['flags']:
            counts[flag] = counts.get(flag, 0) + 1
    counts[FLAG_UNRATIFIED_ACTION] = len(unratified)
    return {
        'account_id': account, 'project_id': project, 'chat_id': chat,
        'event_count': len(events),
        'decision_count': len(decisions),
        'owned_decision_count': sum(1 for d in decisions if d['owner_id']),
        'flag_counts': counts,
        'decisions': decisions,
        'flagged_events': flagged,
        'unratified_actions': unratified,
        'legacy_events_without_assessment': legacy_unassessed,
        'notes': [
            'Flags are evidence for review, not verdicts. AEL records; the host decides permission.',
            'Audience records presence in the decision chain, not reading, notification or consent.',
            'authority_claim is self-declared; authority_evidence is what the host supplied.',
            'Memory review decisions live in memory_events and are not yet assessed here (Phase 3).',
        ],
    }
