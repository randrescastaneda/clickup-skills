"""Simulated-response tests for the shared ClickUp usage guide (skills/clickup-usage).

They compare the workflow before the guide with the workflow it describes, on
identical invented data. No ClickUp or GitHub request is made.
"""

import json
import unittest

import usage_sim as sim

WRITES = {"update_task": "get_task", "create_comment": "get_comments"}


def total(server, agent=None):
    return sum(server.by_op(agent).values())


def check_verification(test, server, agent):
    """Every write is preceded by a read of the same object taken after our last
    write to it, and is followed by a read-back or a reconciling read."""
    calls = [c for c in server.calls if c[0] == agent]
    for index, (_, op, target, outcome) in enumerate(calls):
        if op not in WRITES or outcome != "ok":
            continue
        read = WRITES[op]
        earlier = [i for i, c in enumerate(calls[:index]) if c[2] == target and c[3] == "ok"]
        reads = [i for i in earlier if calls[i][1] == read]
        writes = [i for i in earlier if calls[i][1] == op]
        test.assertTrue(reads, f"{op} {target} had no pre-write read")
        test.assertTrue(not writes or reads[-1] > writes[-1], f"{op} {target} reused a read older than our write")
        later = [c for c in calls[index + 1:] if c[2] == target and c[1] == read and c[3] == "ok"]
        test.assertTrue(later, f"{op} {target} was never read back")


def one_note_each(test, server, task_ids, marker_part="host-op"):
    for task_id in task_ids:
        notes = [n for n in server.agent_comments(task_id) if marker_part in n]
        markers = [n.split("[host-op:")[-1] for n in notes]
        test.assertEqual(len(markers), len(set(markers)), f"duplicate comment on {task_id}")
        test.assertTrue(notes, f"update lost on {task_id}")


class OrdinaryUpdate(unittest.TestCase):
    def test_no_new_overhead(self):
        before, _ = sim.ordinary("before")
        after, _ = sim.ordinary("after")
        self.assertLessEqual(total(after), total(before))
        # The protocol minimum: read task and comments, check ancestry (2), write, read back.
        self.assertEqual(total(after), 6)
        check_verification(self, after, "after")
        one_note_each(self, after, ["t0"])


class RepeatHeavyBatch(unittest.TestCase):
    def test_fewer_redundant_calls_same_result(self):
        before, _ = sim.repeat_heavy("before")
        after, _ = sim.repeat_heavy("after")
        self.assertLess(total(after), total(before))
        self.assertLess(after.by_op()["get_task"], before.by_op()["get_task"])
        for i in range(10):
            self.assertEqual(before.tasks[f"t{i}"]["fields"], after.tasks[f"t{i}"]["fields"])
            self.assertEqual(after.tasks[f"t{i}"]["fields"]["status"], "review")
            text = "\n".join(after.agent_comments(f"t{i}"))
            self.assertIn("Checks passed", text)
            self.assertIn("PR linked", text)
        check_verification(self, before, "before")
        check_verification(self, after, "after")
        one_note_each(self, after, [f"t{i}" for i in range(10)])

    def test_ancestry_checked_once_per_batch(self):
        after, _ = sim.repeat_heavy("after", n=25)
        self.assertEqual(after.by_op()["get_task"] - 25 * 2, 3 * 2)  # 3 batches x (epic, root)


class MultiPageList(unittest.TestCase):
    def test_reads_every_page_of_the_filtered_list(self):
        after, agent, items = sim.multipage("after")
        self.assertEqual(after.by_op()["list_tasks"], 2)  # 30 changed rows, page size 25
        before, _, before_items = sim.multipage("before")
        self.assertEqual({i.task_id for i in items}, {i.task_id for i in before_items})
        self.assertIn("t59", {i.task_id for i in items})  # caught by the clock-skew margin
        one_note_each(self, after, [i.task_id for i in items])
        self.assertLess(total(after), total(before))
        check_verification(self, after, "after")

    def test_comments_are_not_assumed_from_update_time(self):
        after, _, items = sim.multipage("after", comments_matter=True)
        self.assertEqual(after.by_op()["list_tasks"], 3)  # no date filter: all pages
        self.assertIn("t2", {i.task_id for i in items})
        one_note_each(self, after, ["t2"])


class OverlappingAgents(unittest.TestCase):
    def test_one_coordinator_no_duplicates(self):
        before, _ = sim.overlapping("before")
        after, _ = sim.overlapping("after")
        tasks = [f"t{i}" for i in range(12)]
        for server in (before, after):
            for t in tasks:
                self.assertEqual(len(server.agent_comments(t)), 1, t)
        self.assertEqual({c[0] for c in after.calls}, {"after-lead"})
        self.assertLess(total(after), total(before))
        check_verification(self, after, "after-lead")


class HumanEditBetweenReads(unittest.TestCase):
    def test_human_edit_is_kept_and_flagged(self):
        for policy in ("before", "after"):
            server, agent = sim.human_edit(policy)
            self.assertEqual(server.tasks["t1"]["fields"]["due"], "2027-01-15", policy)
            self.assertIn("t1", [i.task_id for i in agent.ledger["conflicts"]], policy)
            self.assertIn("t1", agent.ledger["noticed"], policy)
            self.assertEqual(server.agent_comments("t1"), [], policy)
            for t in ("t0", "t2"):
                self.assertEqual(server.tasks[t]["fields"]["due"], "2026-12-20")
        after, _ = sim.human_edit("after")
        reads = [c for c in after.calls if c[1] == "get_task" and c[2] == "t1"]
        self.assertEqual(len(reads), 2, "the wait for the user must force a fresh read")


class DailyRefusalMidBatch(unittest.TestCase):
    def test_stop_record_and_resume_without_duplicates(self):
        server, agent, refused = sim.daily_refusal("after")
        self.assertEqual(sum(refused.values()), 1, "no new calls after the first daily refusal")
        self.assertEqual(agent.calls_before_resume[-1][3], "refused")
        self.assertEqual(agent.retry_after, 20 * 3600)
        stop = agent.at_stop
        self.assertEqual(len(stop["uncertain"]), 1)  # the refused write
        self.assertEqual(len(stop["verified"]) + len(stop["uncertain"]) + len(stop["pending"]), 12)
        self.assertFalse(set(stop["verified"]) & set(stop["pending"]))
        first_after_resume = server.calls[len(agent.calls_before_resume)]
        self.assertEqual(first_after_resume[2], stop["uncertain"][0], "reconcile the uncertain write first")
        self.assertIn(first_after_resume[1], {"get_task", "get_comments"})
        tasks = [f"t{i}" for i in range(12)]
        for t in tasks:
            self.assertEqual(len(server.agent_comments(t)), 1, t)
        check_verification(self, server, "after")

    def test_before_kept_calling_after_refusal(self):
        server, _, refused = sim.daily_refusal("before")
        self.assertGreater(sum(refused.values()), 1)
        for t in (f"t{i}" for i in range(12)):
            self.assertEqual(len(server.agent_comments(t)), 1, t)


class TemporaryLimit(unittest.TestCase):
    def test_bounded_retry_and_checked_write(self):
        server, agent = sim.temporary_limit("after")
        self.assertEqual(server.by_op(outcome="throttled")["get_comments"], 1)
        self.assertEqual(len(server.agent_comments("t1")), 1, "a throttled write is checked, not resent blindly")
        self.assertEqual(len(server.agent_comments("t0")), 1)
        throttled_write = [i for i, c in enumerate(server.calls) if c[1] == "create_comment" and c[3] == "throttled"][0]
        self.assertEqual(server.calls[throttled_write + 1][1:3], ("get_task", "t1"))

    def test_persistent_throttle_stops(self):
        server, agent = sim.temporary_limit("after", persistent=True)
        attempts = [c for c in server.calls if c[1] == "get_task" and c[2] == "t0"]
        self.assertEqual(len(attempts), 1 + agent.read_retries)
        self.assertTrue(agent.stopped)
        self.assertEqual({i.task_id for i in agent.ledger["pending"]}, {"t0", "t1"})
        self.assertEqual(server.by_op()["create_comment"], 0)


class InterruptedWrite(unittest.TestCase):
    def test_limit_during_confirmation_keeps_sent_and_unsent_separate(self):
        for kind in ("comment", "field"):
            with self.subTest(kind=kind):
                # Four initial reads and one successful change, then the limit.
                server = sim.FakeClickUp(sim.tree(2), daily_limit=5)
                sent = (sim.Item("t0", notes=["Draft ready"]) if kind == "comment"
                        else sim.Item("t0", fields={"status": "review"}))
                unsent = sim.Item("t1", notes=["Checks passed"])
                state = sim.Agent(server, "after").run([sent, unsent])
                self.assertEqual(state["uncertain"], [sent])
                self.assertEqual(state["pending"], [unsent])
                self.assertEqual(state["verified"], [])
                self.assertEqual(server.calls[-1][3], "refused")

                server.new_day()
                state = sim.Agent(server, "after", name="next").resume(state)
                self.assertEqual(state["verified"], [sent, unsent])
                self.assertFalse(state["pending"] or state["uncertain"])
                changes = [(op, t) for who, op, t, _ in server.calls if who == "next" and op in WRITES]
                self.assertEqual(changes, [("create_comment", "t1")])

    def test_blocked_again_on_resume_preserves_both_lists(self):
        server = sim.FakeClickUp(sim.tree(2), daily_limit=5)
        sent = sim.Item("t0", notes=["Draft ready"])
        unsent = sim.Item("t1", notes=["Checks passed"])
        state = sim.Agent(server, "after").run([sent, unsent])
        self.assertEqual(state["uncertain"], [sent])
        server.new_day(limit=1)
        state = sim.Agent(server, "after", name="paused").resume(state)
        self.assertEqual(state["uncertain"], [sent])
        self.assertEqual(state["pending"], [unsent])
        self.assertEqual([t for who, _, t, _ in server.calls if who == "paused"], ["t0", "t0"])
        server.new_day()
        state = sim.Agent(server, "after", name="last").resume(state)
        self.assertEqual(state["verified"], [sent, unsent])
        self.assertEqual(server.by_op()["create_comment"], 2)

    def test_lost_response_is_reconciled_not_repeated(self):
        for policy in ("before", "after"):
            server, agent = sim.interrupted(policy)
            self.assertEqual(len(server.agent_comments("t0")), 1, policy)  # marker found on a later page
            self.assertEqual(server.by_op()["update_task"], 1, policy)
            self.assertEqual(server.tasks["t1"]["fields"]["status"], "review")
            self.assertEqual({i.task_id for i in agent.ledger["verified"]}, {"t0", "t1"}, policy)


class ProgressUpdates(unittest.TestCase):
    def test_same_wording_for_two_separate_milestones(self):
        server = sim.FakeClickUp(sim.tree(1))
        for milestone in ("draft", "draft", "final", "final"):
            item = sim.Item("t0", notes=["Checks passed"], progress_id=milestone)
            sim.Agent(server, "after").run([item])
        self.assertEqual(len(server.agent_comments("t0")), 2)
        one_note_each(self, server, ["t0"])

    def test_edited_note_cannot_verify_delivery_on_resume(self):
        server = sim.FakeClickUp(sim.tree(1), daily_limit=5)
        sent = sim.Item("t0", notes=["Draft ready"])
        state = sim.Agent(server, "after").run([sent])
        note = server.tasks["t0"]["comments"][-1]
        note["text"] = note["text"].replace("Draft ready", "Draft withdrawn")
        server.new_day()
        state = sim.Agent(server, "after").resume(state)
        self.assertEqual(state["conflicts"], [sent])
        self.assertEqual(state["verified"], [])
        self.assertEqual(server.by_op()["create_comment"], 1)

    def test_identical_retries_and_distinct_updates_across_sessions(self):
        server = sim.FakeClickUp(sim.tree(1), comment_page=2)
        for step, text in enumerate(("Draft ready", "Draft ready", "Review done", "Review done")):
            item = sim.Item("t0", notes=[text])
            state = sim.Agent(server, "after", name=str(step)).run([item])
            self.assertEqual(state["verified"], [item])
            self.assertEqual(server.by_op(str(step))["create_comment"], int(step in (0, 2)))
        self.assertEqual([n.splitlines()[0] for n in server.agent_comments("t0")],
                         ["Draft ready", "Review done"])
        one_note_each(self, server, ["t0"])

    def test_old_note_cannot_confirm_a_new_refused_update(self):
        server = sim.FakeClickUp(sim.tree(1))
        sim.Agent(server, "after").run([sim.Item("t0", notes=["Draft ready"])])
        server.new_day(limit=4)
        new = sim.Item("t0", notes=["Review done"])
        state = sim.Agent(server, "after").run([new])
        self.assertEqual(state["uncertain"], [new])
        server.new_day()
        state = sim.Agent(server, "after").resume(state)
        self.assertEqual(state["verified"], [new])
        self.assertEqual([n.splitlines()[0] for n in server.agent_comments("t0")],
                         ["Draft ready", "Review done"])


class HandoffToAnotherSession(unittest.TestCase):
    def test_new_session_settles_uncertain_and_skips_verified(self):
        server, first, second = sim.handoff("after")
        tasks = [f"t{i}" for i in range(12)]
        for t in tasks:
            self.assertEqual(len(server.agent_comments(t)), 1, t)
        verified_first = {i.task_id for i in first.ledger["verified"]}
        touched = {c[2] for c in server.calls if c[0] == "after-2"}
        self.assertFalse(verified_first & touched, "verified work is not re-read or redone")
        before, _, _ = sim.handoff("before")
        self.assertLess(total(server, "after-2"), total(before, "before-2"))
        check_verification(self, server, "after-2")


class UnknownUsageNoHelper(unittest.TestCase):
    def test_estimate_costs_nothing_and_is_labelled(self):
        server, agent, estimate, calls_after_estimate = sim.unknown_usage("after")
        self.assertEqual(calls_after_estimate, 0)
        self.assertEqual(estimate["label"], "estimate")
        self.assertEqual(estimate["balance"], "unknown")
        self.assertLessEqual(estimate["low"], total(server))
        self.assertLessEqual(total(server), estimate["high"])
        self.assertEqual(sum(agent.tally.values()), total(server, "after"), "each call counted once")
        before, _, _, _ = sim.unknown_usage("before")
        self.assertLessEqual(total(server), total(before))


class PlanningReads(unittest.TestCase):
    def test_three_identical_requests_share_only_a_complete_list(self):
        before, _, old_plans = sim.repeated_planning("before")
        after, lead, plans = sim.repeated_planning("after")
        self.assertEqual(old_plans, plans)
        self.assertTrue(all(len(rows) == 61 for rows in plans))  # parent and 60 children
        self.assertEqual(before.by_op(), {"list_tasks": 9})
        self.assertEqual(after.by_op(), {"list_tasks": 3})
        self.assertEqual(lead.tally, after.by_op())

    def test_no_reuse_across_identity_scope_permissions_filter_or_window(self):
        server = sim.FakeClickUp(sim.tree(2))
        lead = sim.Agent(server, "after", window=2)
        lead.plan_list("L1")
        lead.plan_list("L1")
        self.assertEqual(total(server), 1)
        for index in range(len(lead.context)):
            context = list(lead.context)
            context[index] = "changed"
            lead.context = tuple(context)
            lead.plan_list("L1")
            self.assertEqual(total(server), index + 2)
        self.assertEqual(lead.plan_list("L1", since=1), [])
        self.assertEqual(lead.plan_list("L2"), [])
        server.clock += 3
        lead.plan_list("L1")
        self.assertEqual(total(server), 8)
        lead.run([sim.Item("t0", fields={"status": "review"})])
        self.assertEqual([r["id"] for r in lead.plan_list("L1", since=1)], ["t0"])

    def test_partial_list_never_becomes_a_plan(self):
        server = sim.FakeClickUp(sim.tree(30), daily_limit=1)
        agent = sim.Agent(server, "after")
        with self.assertRaises(sim.Stop):
            agent.plan_list("L1")
        self.assertFalse(agent.cache)
        self.assertEqual(agent.tally, {"list_tasks": 2})

    def test_even_recent_planning_reads_cannot_hide_human_edits(self):
        server = sim.FakeClickUp(sim.tree(1))
        agent = sim.Agent(server, "after", window=3600)
        plan = agent.read_task("t0")
        agent.read_comments("t0")
        server.tasks["t0"]["fields"]["status"] = "closed"
        item = sim.Item("t0", fields={"status": "review"}, expect=plan["fields"])
        state = agent.run([item])
        self.assertEqual(state["conflicts"], [item])
        self.assertEqual(server.tasks["t0"]["fields"]["status"], "closed")
        self.assertEqual(server.by_op()["update_task"], 0)

    def test_ancestor_moved_while_waiting(self):
        server = sim.FakeClickUp(sim.tree(1))
        server.on_pause["t0"] = lambda s: s.tasks["epic"].update(parent=None)
        item = sim.Item("t0", notes=["Ready"], pause=True)
        state = sim.Agent(server, "after").run([item])
        self.assertEqual(state["pending"], [item])
        self.assertEqual(server.by_op()["create_comment"], 0)

    def test_batch_size_and_mixed_change_estimate(self):
        server = sim.FakeClickUp(sim.tree(3))
        agent = sim.Agent(server, "after", batch_size=2)
        items = [sim.Item(f"t{i}", fields={"status": "review"}, notes=["Ready"]) for i in range(3)]
        cost = agent.estimate(items, extra_comment_pages=(0, 0))
        self.assertEqual(total(server), 0)
        self.assertEqual(cost["batches"], 2)
        agent.run(items)
        self.assertEqual(cost["low"], total(server))
        self.assertEqual(cost["high"], total(server))
        check_verification(self, server, "after")


class RecoveryBoundaries(unittest.TestCase):
    def test_missing_incomplete_or_mismatched_handoff_cannot_start_remote_work(self):
        server = sim.FakeClickUp(sim.tree(1), daily_limit=5)
        item = sim.Item("t0", fields={"status": "review"})
        state = sim.Agent(server, "after").run([item])
        server.tasks["t0"]["fields"]["status"] = "open"
        server.new_day()
        next_agent = sim.Agent(server, "after", name="next")
        for record in (None, {k: v for k, v in state.items() if k != "uncertain"},
                       {**state, "context": ("different",)}):
            with self.assertRaises(sim.Stop):
                next_agent.resume(record)
            self.assertEqual(total(server, "next"), 0)
        next_agent.resume(state)
        self.assertEqual(state["conflicts"], [item])
        self.assertEqual(server.tasks["t0"]["fields"]["status"], "open")
        self.assertEqual(server.by_op()["update_task"], 1)

    def test_rebuilt_uncertain_entry_needs_evidence_for_each_change(self):
        for op in WRITES:
            with self.subTest(op=op):
                server = sim.FakeClickUp(sim.tree(1), daily_limit=5, lose={(op, "t0")})
                intent = ({"fields": {"status": "review"}, "expect": {"status": "open"}}
                          if op == "update_task" else {"notes": ["Ready"]})
                sent = sim.Item("t0", progress_id="draft", **intent)
                state = sim.Agent(server, "after").run([sent])
                self.assertEqual(state["uncertain"], [sent])
                if op == "create_comment":
                    server.tasks["t0"]["comments"].pop()
                else:
                    server.tasks["t0"]["fields"]["status"] = "open"
                server.new_day()

                # Only the note and approved intent reach the new session.
                note = json.loads(json.dumps({"task_id": "t0", "progress_id": "draft",
                                              "parent": "epic", "resume_at": state["resume_at"]}))
                rebuilt = sim.Item(note["task_id"], progress_id=note["progress_id"], **intent)
                rebuilt.parent = note["parent"]
                second = sim.Agent(server, "after", name="next")
                record = {**second.ledger, "resume_at": note["resume_at"], "uncertain": [rebuilt]}
                for incomplete in (None, "unknown", next(other for other in WRITES if other != op)):
                    rebuilt.awaiting_evidence = incomplete
                    with self.assertRaises(sim.Stop):
                        second.resume(record)
                    self.assertEqual(total(server, "next"), 0)

                # Knowing the operation enables inspection, never automatic replay.
                rebuilt.awaiting_evidence = op
                second.resume(record)
                self.assertEqual(record["conflicts"], [rebuilt])
                self.assertEqual(server.by_op()[op], 1)
                self.assertEqual(server.agent_comments("t0"), [])
                self.assertEqual(server.tasks["t0"]["fields"]["status"], "open")

    def test_rebuilt_explicit_rejection_allows_only_checked_retry(self):
        for op in WRITES:
            with self.subTest(op=op):
                server = sim.FakeClickUp(sim.tree(1), daily_limit=4)
                intent = ({"fields": {"status": "review"}, "expect": {"status": "open"}}
                          if op == "update_task" else {"notes": ["Ready"]})
                sent = sim.Item("t0", progress_id="draft", **intent)
                state = sim.Agent(server, "after").run([sent])
                self.assertEqual(state["uncertain"], [sent])
                note = json.loads(json.dumps({
                    "task_id": sent.task_id, "progress_id": sent.progress_id, "parent": sent.parent,
                    "op": sent.awaiting_evidence, "rejected": sent.rejected_before_execution,
                    "resume_at": state["resume_at"],
                }))
                self.assertIs(note["rejected"], True)
                server.new_day()
                rebuilt = sim.Item(note["task_id"], progress_id=note["progress_id"], **intent)
                rebuilt.parent = note["parent"]
                rebuilt.awaiting_evidence = note["op"]
                rebuilt.rejected_before_execution = note["rejected"]
                second = sim.Agent(server, "after", name="next")
                record = {**second.ledger, "resume_at": note["resume_at"], "uncertain": [rebuilt]}
                second.resume(record)
                self.assertEqual(record["verified"], [rebuilt])
                self.assertEqual(server.by_op(outcome="ok")[op], 1)
                check_verification(self, server, "next")

    def test_external_confirmation_can_resolve_an_unknown_wait(self):
        server = sim.FakeClickUp(sim.tree(1), daily_limit=0, daily_wait=None)
        item = sim.Item("t0", notes=["Ready"])
        state = sim.Agent(server, "after").run([item])
        server.new_day()
        second = sim.Agent(server, "after", name="next")
        second.resume(state)
        self.assertEqual(total(server, "next"), 0)
        second.resume(state, access_confirmed=True)
        self.assertEqual(state["verified"], [item])

    def test_daily_reason_wins_even_with_seconds_left_or_no_time(self):
        for delay in (15, None):
            with self.subTest(delay=delay):
                server = sim.FakeClickUp(sim.tree(2), daily_limit=4, daily_wait=delay)
                first = sim.Agent(server, "after")
                items = [sim.Item(f"t{i}", notes=["Ready"]) for i in range(2)]
                state = first.run(items)
                self.assertEqual(first.retry_after, delay)
                self.assertEqual(first.tally, server.by_op())
                self.assertEqual(total(server), 5)
                second = sim.Agent(server, "after", name="next")
                second.resume(state)
                self.assertEqual(total(server, "next"), 0)
                self.assertEqual(state["uncertain"], items[:1])
                self.assertEqual(state["pending"], items[1:])

    def test_ambiguous_limit_does_not_trigger_a_probe(self):
        class Unclear(sim.FakeClickUp):
            def _enter(self, op, target, agent):
                self.calls.append((agent, op, target, "unknown"))
                raise sim.UnknownLimit()

        server = Unclear(sim.tree(1))
        item = sim.Item("t0", notes=["Ready"])
        state = sim.Agent(server, "after").run([item])
        sim.Agent(server, "after", name="next").resume(state)
        self.assertEqual(state["pending"], [item])
        self.assertEqual(total(server), 1)

    def test_do_not_replace_acknowledged_but_removed_or_reverted_work(self):
        for kind in ("comment", "field"):
            with self.subTest(kind=kind):
                server = sim.FakeClickUp(sim.tree(1), daily_limit=5)
                item = (sim.Item("t0", notes=["Ready"]) if kind == "comment" else
                        sim.Item("t0", fields={"status": "review"}))
                state = sim.Agent(server, "after").run([item])
                self.assertEqual(state["uncertain"], [item])
                if kind == "comment":
                    server.tasks["t0"]["comments"].pop()
                else:
                    server.tasks["t0"]["fields"]["status"] = "open"
                server.new_day()
                sim.Agent(server, "after", name="next").resume(state)
                self.assertEqual(state["conflicts"], [item])
                self.assertEqual(sum(server.by_op()[op] for op in WRITES), 1)

    def test_generic_daily_message_on_a_write_does_not_prove_rejection(self):
        class NoEvidence(sim.FakeClickUp):
            def _enter(self, op, target, agent):
                if op == "create_comment":
                    self.calls.append((agent, op, target, "refused"))
                    raise sim.DailyLimit(retry_after=20)
                return super()._enter(op, target, agent)

        server = NoEvidence(sim.tree(1))
        item = sim.Item("t0", notes=["Ready"])
        state = sim.Agent(server, "after").run([item])
        server.new_day()
        sim.Agent(server, "after", name="next").resume(state)
        self.assertEqual(server.by_op()["create_comment"], 1)
        self.assertEqual(state["conflicts"], [item])

    def test_lost_reply_then_human_reversal_never_proves_non_application(self):
        for op in WRITES:
            with self.subTest(op=op):
                server = sim.FakeClickUp(sim.tree(1), daily_limit=5, lose={(op, "t0")})
                item = (sim.Item("t0", notes=["Ready"]) if op == "create_comment" else
                        sim.Item("t0", fields={"status": "review"}))
                state = sim.Agent(server, "after").run([item])
                self.assertEqual(state["uncertain"], [item])
                if op == "create_comment":
                    server.tasks["t0"]["comments"].pop()
                else:
                    server.tasks["t0"]["fields"]["status"] = "open"
                server.new_day()
                sim.Agent(server, "after", name="next").resume(state)
                self.assertEqual(server.by_op()[op], 1)
                self.assertEqual(state["conflicts"], [item])
                self.assertEqual(server.agent_comments("t0"), [])
                self.assertEqual(server.tasks["t0"]["fields"]["status"], "open")

    def test_temporary_wait_before_reconciliation_and_exact_attempt_count(self):
        server, agent = sim.temporary_limit("after")
        self.assertEqual(server.clock, total(server) + 2 * 30)
        self.assertEqual(agent.tally, server.by_op())
        check_verification(self, server, "after")

    def test_verified_field_is_preserved_when_comment_confirmation_stops(self):
        server = sim.FakeClickUp(sim.tree(1), daily_limit=8)
        item = sim.Item("t0", fields={"status": "review"}, notes=["Ready"])
        state = sim.Agent(server, "after").run([item])
        self.assertEqual(state["uncertain"], [item])
        self.assertEqual(item.acknowledged_fields, {"status": "review"})
        server.new_day()
        sim.Agent(server, "after", name="next").resume(state)
        self.assertEqual(state["verified"], [item])
        for op in WRITES:
            self.assertEqual(server.by_op()[op], 1)


if __name__ == "__main__":
    unittest.main()
