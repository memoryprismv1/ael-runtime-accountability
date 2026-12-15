"""Phase 1 accountability: decisions are bound to named humans; nothing is silently dropped."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import runtime

EVIDENCE = {"source": "host-sso", "reference": "session:abc123", "issued_at": "2026-12-07T09:00:00Z"}


class AccountabilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.con = runtime.connect(self.root / "accountability.sqlite3")
        self.account, self.project, self.chat = "acct-acc", "project-acc", "chat-acc"
        self.decider = self.human("decider-1", "Dana")
        self.observer = self.human("observer-1", "Omar")
        self.agent = runtime.register_participant(
            self.con, account=self.account, participant_id="agent:analysis",
            participant_type="ai_agent", identity_source="provider", display_name="Analysis agent",
        )["participant_id"]
        for pid, role in ((self.decider, "decision-maker"), (self.observer, "manager"), (self.agent, "analyst")):
            self.join(pid, role)

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def human(self, external_id, name):
        return runtime.register_participant(
            self.con, account=self.account, issuer="acc-org", external_id=external_id,
            identity_source="organisation", participant_type="human", display_name=name,
        )["participant_id"]

    def join(self, pid, role):
        runtime.join_participant(self.con, account=self.account, project=self.project, chat=self.chat,
                                 participant_id=pid, role=role, actor_id=runtime.SYSTEM_ACTOR_ID)

    def branch(self, branch_id, actor=None):
        runtime.propose_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                               branch_id=branch_id, label=f"Option {branch_id}", tradeoff="Faster but riskier",
                               strategy_key=f"s-{branch_id}", actor_id=actor or self.agent)

    def last(self, event_type):
        return [e for e in runtime.scope_events(self.con, self.account, self.project, self.chat)
                if e["event_type"] == event_type][-1]

    def test_named_human_decision_has_owner_audience_and_evidence(self):
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected", actor_id=self.decider,
                              authority_evidence=EVIDENCE)
        acc = runtime.event_accountability(self.last("branch.selected"))
        self.assertTrue(acc["decision_event"])
        self.assertEqual(acc["owner_id"], self.decider)
        self.assertEqual(acc["owner_via"], "actor")
        self.assertEqual(acc["authority_claim"], "user_direct")
        self.assertEqual(acc["authority_evidence"], EVIDENCE)
        self.assertEqual(acc["flags"], [])
        audience = {a["participant_id"]: a["role"] for a in acc["audience"]}
        # The passive manager is in the audience even though they never acted.
        self.assertEqual(audience, {self.decider: "decision-maker", self.observer: "manager",
                                    self.agent: "analyst"})

    def test_missing_host_evidence_is_recorded_as_missing(self):
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected", actor_id=self.decider)
        acc = runtime.event_accountability(self.last("branch.selected"))
        self.assertEqual(acc["owner_id"], self.decider)
        self.assertIsNone(acc["authority_evidence"])
        self.assertEqual(acc["flags"], [runtime.FLAG_AUTHORITY_EVIDENCE_MISSING])

    def test_fallback_identity_decision_is_recorded_and_flagged_unowned(self):
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected")
        event = self.last("branch.selected")
        acc = runtime.event_accountability(event)
        self.assertEqual(event["actor_id"], runtime.UNKNOWN_USER_ACTOR_ID)
        self.assertIsNone(acc["owner_id"])
        self.assertEqual(acc["unowned_reason"], "fallback_identity")
        self.assertIn(runtime.FLAG_UNOWNED_DECISION, acc["flags"])
        # Record, don't police: the branch is still selected and visible in the projection.
        self.assertEqual(runtime.branch_statuses(self.con, self.account, self.project, self.chat)["b1"], "selected")

    def test_ai_agent_cannot_own_a_decision_unless_acting_for_a_named_human(self):
        self.branch("b1")
        self.branch("b2")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="rejected", note="Agent rejected alone", actor_id=self.agent)
        alone = runtime.event_accountability(self.last("branch.rejected"))
        self.assertIsNone(alone["owner_id"])
        self.assertEqual(alone["unowned_reason"], "ai_agent_without_human_principal")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b2", status="rejected", note="Agent rejected for Dana",
                              actor_id=self.agent, on_behalf_of_id=self.decider, authority_evidence=EVIDENCE)
        delegated = runtime.event_accountability(self.last("branch.rejected"))
        self.assertEqual(delegated["owner_id"], self.decider)
        self.assertEqual(delegated["owner_via"], "on_behalf_of")
        self.assertNotIn(runtime.FLAG_UNOWNED_DECISION, delegated["flags"])

    def test_system_path_decision_is_flagged_unowned(self):
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected", decision_path="system")
        acc = runtime.event_accountability(self.last("branch.selected"))
        self.assertEqual(acc["unowned_reason"], "fallback_identity")
        self.assertIn(runtime.FLAG_UNOWNED_DECISION, acc["flags"])
        self.assertNotIn(runtime.FLAG_AUTHORITY_EVIDENCE_MISSING, acc["flags"])  # system_process claims no human authority

    def test_out_of_period_decider_is_flagged_and_left_out_of_audience(self):
        late = self.human("late-1", "Lee")
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected", actor_id=late, authority_evidence=EVIDENCE)
        acc = runtime.event_accountability(self.last("branch.selected"))
        self.assertEqual(acc["owner_id"], late)  # still the person who must answer for it
        self.assertEqual(acc["membership"], "outside")
        self.assertIn(runtime.FLAG_OUTSIDE_PARTICIPATION, acc["flags"])
        self.assertNotIn(late, [a["participant_id"] for a in acc["audience"]])

    def test_audience_excludes_participants_who_left(self):
        runtime.leave_participant(self.con, account=self.account, project=self.project, chat=self.chat,
                                  participant_id=self.observer, actor_id=runtime.SYSTEM_ACTOR_ID)
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected", actor_id=self.decider)
        audience = [a["participant_id"] for a in runtime.event_accountability(self.last("branch.selected"))["audience"]]
        self.assertNotIn(self.observer, audience)
        self.assertIn(self.decider, audience)

    def test_non_decision_events_are_assessed_but_carry_no_owner(self):
        event = runtime.append_event(self.con, account=self.account, project=self.project, chat=self.chat,
                                     event_type="user_message", provenance="user", content="Hello",
                                     actor_id=self.decider)
        acc = runtime.event_accountability(event)
        self.assertFalse(acc["decision_event"])
        self.assertNotIn("owner_id", acc)
        self.assertNotIn("audience", acc)
        self.assertEqual(acc["flags"], [])

    def test_inference_kind_decision_counts_as_a_decision_event(self):
        event = runtime.append_event(self.con, account=self.account, project=self.project, chat=self.chat,
                                     event_type="custom.go_live", provenance="user", content="Go live Monday",
                                     inference_kind="decision", authority="user_direct", actor_id=self.decider,
                                     authority_evidence=EVIDENCE)
        acc = runtime.event_accountability(event)
        self.assertTrue(acc["decision_event"])
        self.assertEqual(acc["owner_id"], self.decider)

    def test_malformed_authority_evidence_is_rejected_before_writing(self):
        before = len(runtime.scope_events(self.con, self.account, self.project, self.chat))
        for bad in ({}, {"source": "sso"}, {"source": "", "reference": "x"}, "token"):
            with self.assertRaisesRegex(ValueError, "authority_evidence"):
                runtime.append_event(self.con, account=self.account, project=self.project, chat=self.chat,
                                     event_type="branch.selected", provenance="user", content="x",
                                     authority="user_direct", actor_id=self.decider, authority_evidence=bad)
        self.assertEqual(len(runtime.scope_events(self.con, self.account, self.project, self.chat)), before)

    def test_unregistered_actor_is_still_refused(self):
        # Identity integrity, not membership policing: a typo cannot be attributed to anyone.
        with self.assertRaisesRegex(ValueError, "must be registered"):
            runtime.append_event(self.con, account=self.account, project=self.project, chat=self.chat,
                                 event_type="branch.selected", provenance="user", content="x",
                                 actor_id="org:acc-org:typo")

    def test_accountability_is_part_of_the_append_only_record(self):
        event = runtime.append_event(self.con, account=self.account, project=self.project, chat=self.chat,
                                     event_type="user_message", provenance="user", content="x",
                                     actor_id=self.decider)
        with self.assertRaises(sqlite3.DatabaseError):
            self.con.execute("UPDATE events SET accountability_json='{}' WHERE seq=?", (event["seq"],))

    def _revision(self, proposal_id):
        return runtime.propose_revision(
            self.con, account=self.account, project=self.project, chat=self.chat, proposal_id=proposal_id,
            artifact_id="report", base_version="v1", original_request="Tighten the summary",
            delta_summary="Shorten summary", impact_summary="Summary only", changed_sections=["heading:Summary"],
            actor_id=self.agent,
        )

    def test_out_of_period_branch_decision_does_not_change_projected_status(self):
        self.branch("b-outside-decision")
        outsider = self.human("outsider-branch", "Lee")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b-outside-decision", status="rejected", actor_id=outsider,
                              authority_evidence=EVIDENCE)
        self.assertNotIn("b-outside-decision", runtime.branch_statuses(
            self.con, self.account, self.project, self.chat))
        self.assertNotIn("b-outside-decision", runtime.branch_usage_statuses(
            self.con, self.account, self.project, self.chat))
        payload = runtime.hydrate_payload(self.con, account=self.account, project=self.project, chat=self.chat)
        self.assertEqual(payload["branch_statuses"].get("b-outside-decision"), None)
        self.assertIn("b-outside-decision", [b["branch_id"] for b in payload["branches"]])

    def test_out_of_period_revision_decision_is_recorded_but_not_applied(self):
        self._revision("rev-outside")
        outsider = self.human("outsider-revision", "Lee")
        result = runtime.decide_revision(self.con, "rev-outside", "accept", actor_id=outsider,
                                         authority_evidence=EVIDENCE)
        self.assertFalse(result["decision_applied"])
        self.assertEqual(result["reason"], "outside_recorded_participation")
        history = runtime.revision_history(self.con, "rev-outside")
        self.assertEqual(history[-1]["event_type"], "revision.decision_attempted")
        self.assertEqual(history[-1]["to_state"], "proposed")
        event = [e for e in runtime.scope_events(self.con, self.account, self.project, self.chat)
                 if e["event_type"] == "revision.accepted"][-1]
        self.assertIn(runtime.FLAG_OUTSIDE_PARTICIPATION, runtime.event_flags(event))
        with self.assertRaisesRegex(ValueError, "accepted"):
            runtime.expand_revision(self.con, "rev-outside", artifact_version="v2", content="# Summary\\nNope")

    def test_malformed_revision_authority_evidence_does_not_commit_a_decision(self):
        self._revision("rev-bad-evidence")
        before_events = len(runtime.scope_events(self.con, self.account, self.project, self.chat))
        with self.assertRaisesRegex(ValueError, "authority_evidence"):
            runtime.decide_revision(self.con, "rev-bad-evidence", "accept", actor_id=self.decider,
                                    authority_evidence={"source": "host-sso"})
        history = runtime.revision_history(self.con, "rev-bad-evidence")
        self.assertEqual(history[-1]["to_state"], "proposed")
        self.assertEqual(len(runtime.scope_events(self.con, self.account, self.project, self.chat)), before_events)

    def test_report_lists_decisions_flags_and_unratified_actions(self):
        self._revision("rev-owned")
        runtime.decide_revision(self.con, "rev-owned", "accept", actor_id=self.decider, authority_evidence=EVIDENCE)
        runtime.expand_revision(self.con, "rev-owned", artifact_version="v2", content="# Summary\nShort.")
        self._revision("rev-unowned")
        runtime.decide_revision(self.con, "rev-unowned", "accept")  # fallback identity
        runtime.expand_revision(self.con, "rev-unowned", artifact_version="v2b", content="# Summary\nShorter.")

        report = runtime.accountability_report(self.con, account=self.account, project=self.project, chat=self.chat)
        self.assertEqual(report["decision_count"], 2)
        self.assertEqual(report["owned_decision_count"], 1)
        self.assertEqual(report["flag_counts"][runtime.FLAG_UNOWNED_DECISION], 1)
        self.assertEqual(report["flag_counts"][runtime.FLAG_AUTHORITY_EVIDENCE_MISSING], 1)
        self.assertEqual(report["flag_counts"][runtime.FLAG_UNRATIFIED_ACTION], 1)
        unratified = report["unratified_actions"][0]
        self.assertEqual(unratified["event_type"], "revision.expanded")
        self.assertEqual(unratified["reason"], "no_owned_acceptance_for_this_proposal")
        owned = next(d for d in report["decisions"] if d["owner_id"])
        self.assertEqual(owned["owner_id"], self.decider)
        self.assertIn(self.observer, owned["audience"])
        self.assertEqual(report["legacy_events_without_assessment"], 0)

    def test_report_is_json_serialisable_and_cli_prints_it(self):
        self.branch("b1")
        runtime.decide_branch(self.con, account=self.account, project=self.project, chat=self.chat,
                              branch_id="b1", status="selected")
        report = runtime.accountability_report(self.con, account=self.account, project=self.project, chat=self.chat)
        json.dumps(report)
        self.con.close()
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = runtime.main(["--db", str(self.root / "accountability.sqlite3"), "--account", self.account,
                                 "accountability", "--project", self.project, "--chat", self.chat])
        self.con = runtime.connect(self.root / "accountability.sqlite3")
        self.assertIn(code, (0, None))
        printed = json.loads(buf.getvalue())
        self.assertEqual(printed["flag_counts"][runtime.FLAG_UNOWNED_DECISION], 1)


class LegacyAccountabilityMigrationTests(unittest.TestCase):
    def test_legacy_rows_are_not_assessed_retroactively(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "legacy.sqlite3"
            raw = sqlite3.connect(db)
            raw.execute("""CREATE TABLE events (
              seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL,
              account_id TEXT NOT NULL, project_id TEXT NOT NULL, chat_id TEXT NOT NULL, event_type TEXT NOT NULL,
              provenance TEXT NOT NULL, authority TEXT NOT NULL DEFAULT 'none',
              inference_kind TEXT NOT NULL DEFAULT 'unspecified', truth_status TEXT NOT NULL DEFAULT 'unverified',
              source_ref TEXT, content TEXT NOT NULL, branch_id TEXT, strategy_key TEXT,
              metadata_json TEXT NOT NULL DEFAULT '{}')""")
            raw.execute("""INSERT INTO events(event_id,created_at,account_id,project_id,chat_id,event_type,provenance,
                           authority,inference_kind,content) VALUES('EV-old','2026-01-01T00:00:00+00:00','default','p','c',
                           'branch.selected','user','user_direct','decision','Old decision')""")
            raw.commit()
            raw.close()
            con = runtime.connect(db)
            try:
                old = runtime.scope_events(con, "default", "p", "c")[0]
                self.assertEqual(runtime.event_accountability(old), {})
                runtime.append_event(con, project="p", chat="c", event_type="branch.selected", provenance="user",
                                     authority="user_direct", inference_kind="decision", content="New decision")
                report = runtime.accountability_report(con, project="p", chat="c")
                self.assertEqual(report["legacy_events_without_assessment"], 1)
                self.assertEqual(report["decision_count"], 1)
                self.assertEqual(report["flag_counts"][runtime.FLAG_UNOWNED_DECISION], 1)
            finally:
                con.close()


if __name__ == "__main__":
    unittest.main()
