"""Simulated ClickUp MCP for comparing how many calls the skill workflows make.

Everything here is invented data and runs offline. Two agent models follow the
same scenario: "before" applies the skills as committed before the shared usage
guide, plus the repeat reads seen in practice (a planning read, a pre-write read,
a read-back per field and a report read). "after" applies
skills/clickup-usage/SKILL.md. The counts measure these models, not real agents.
Run this file directly to print the before/after table.
"""

from collections import Counter
import copy
import hashlib

READS = {"get_task", "get_comments", "list_tasks"}


class DailyLimit(Exception):
    def __init__(self, retry_after):
        super().__init__("RATE_LIMIT_EXCEEDED: daily MCP limit reached")
        self.retry_after = retry_after


class Throttled(Exception):
    def __init__(self, retry_after):
        super().__init__("RATE_LIMIT_EXCEEDED")
        self.retry_after = retry_after


class LostResponse(Exception):
    """The write reached ClickUp but its answer never came back."""


class Stop(Exception):
    """The agent stops all new ClickUp calls."""


class Uncertain(Exception):
    """A write was sent and its outcome is unknown."""


def make_task(task_id, parent=None, updated=0, comments=0, fields=None):
    notes = [{"id": f"{task_id}-h{i}", "text": f"Earlier note {i}", "author": "person"} for i in range(comments)]
    return {"id": task_id, "parent": parent, "list": "L1", "updated": updated,
            "fields": dict(fields or {"status": "open", "due": "2026-12-01"}), "comments": notes}


class FakeClickUp:
    """One person's ClickUp as seen by the MCP: paginated reads, limits and failures."""

    def __init__(self, tasks, page_size=25, comment_page=10, daily_limit=None, throttle=(),
                 lose=(), refusal_applies=False):
        self.tasks = {t["id"]: t for t in tasks}
        self.page_size, self.comment_page = page_size, comment_page
        self.daily_limit, self.throttle, self.lose = daily_limit, set(throttle), set(lose)
        self.refusal_applies = refusal_applies
        self.clock, self.used, self.calls, self.on_pause = 0, 0, [], {}

    # -- service side -------------------------------------------------------
    def _enter(self, op, target, agent):
        number = len(self.calls) + 1
        self.clock += 1
        if self.daily_limit is not None and self.used >= self.daily_limit:
            self.calls.append((agent, op, target, "refused"))
            raise DailyLimit(retry_after=20 * 3600)
        if (op, target) in self.throttle:
            self.throttle.discard((op, target))
            self.calls.append((agent, op, target, "throttled"))
            raise Throttled(retry_after=30)
        self.used += 1
        self.calls.append((agent, op, target, "ok"))
        return number

    def call(self, agent, op, target, **args):
        self._enter(op, target, agent)
        return getattr(self, "_" + op)(target, **args)

    def _get_task(self, task_id):
        task = self.tasks[task_id]
        return {"id": task_id, "parent": task["parent"], "list": task["list"],
                "updated": task["updated"], "fields": dict(task["fields"])}

    def _get_comments(self, task_id, page=0):
        notes = self.tasks[task_id]["comments"]
        size = self.comment_page
        return copy.deepcopy(notes[page * size:(page + 1) * size])

    def _list_tasks(self, list_id, page=0, updated_since=None):
        rows = [t for t in self.tasks.values() if t["list"] == list_id and t["parent"] is not None]
        if updated_since is not None:
            rows = [t for t in rows if t["updated"] > updated_since]
        rows = rows[page * self.page_size:(page + 1) * self.page_size]
        return [{"id": t["id"], "updated": t["updated"]} for t in rows]

    def _update_task(self, task_id, fields):
        self.tasks[task_id]["fields"].update(fields)
        self.tasks[task_id]["updated"] = self.clock
        if ("update_task", task_id) in self.lose:
            self.lose.discard(("update_task", task_id))
            raise LostResponse()
        return {"id": task_id}

    def _create_comment(self, task_id, text):
        note = {"id": f"{task_id}-c{len(self.tasks[task_id]['comments'])}", "text": text, "author": "agent"}
        self.tasks[task_id]["comments"].append(note)  # comments do not change "updated"
        if ("create_comment", task_id) in self.lose:
            self.lose.discard(("create_comment", task_id))
            raise LostResponse()
        return note

    # -- world events --------------------------------------------------------
    def pause(self, task_id, seconds=600):
        """The agent waits for the user; a person may edit the task meanwhile."""
        self.clock += seconds
        if task_id in self.on_pause:
            self.on_pause.pop(task_id)(self)

    def new_day(self, limit=200):
        """The rolling window has passed; both models get the same allowance to finish."""
        self.clock += 24 * 3600
        self.used, self.daily_limit = 0, limit

    # -- checks ----------------------------------------------------------------
    def by_op(self, agent=None, outcome=None):
        return Counter(op for who, op, _, result in self.calls
                       if (agent is None or who == agent) and (outcome is None or result == outcome))

    def agent_comments(self, task_id):
        return [n["text"] for n in self.tasks[task_id]["comments"] if n["author"] == "agent"]


class Item:
    def __init__(self, task_id, fields=None, notes=(), expect=None, pause=False, progress_id=None):
        self.task_id, self.fields, self.notes = task_id, dict(fields or {}), list(notes)
        self.expect = dict(expect or {})  # field values the plan was based on
        self.pause = pause
        # Reconstruct the same ID on retry. Separate milestones can share wording.
        self.progress_id = progress_id or hashlib.sha256("\n".join(self.notes).encode()).hexdigest()

    def markers(self, policy):
        if policy == "after":
            return [f"[host-op:{self.task_id}:progress:{self.progress_id}]"] if self.notes else []
        return [f"[host-op:{self.task_id}:note{i}]" for i in range(len(self.notes))]

    def bodies(self, policy):
        if policy == "after":
            return ["\n".join(self.notes) + "\n" + self.markers(policy)[0]] if self.notes else []
        return [n + " " + m for n, m in zip(self.notes, self.markers(policy))]

    def progress_state(self, policy, comments):
        state = "done"
        for body, marker in zip(self.bodies(policy), self.markers(policy)):
            matches = [n for n in comments if marker in n["text"]]
            if not matches:
                state = "missing"
            elif len(matches) != 1 or matches[0]["text"] != body:
                return "conflict"
        return state


class Agent:
    """A model of an agent following the skills. policy is "before" or "after"."""

    def __init__(self, server, policy, name=None, window=300, read_retries=2, batch_size=10):
        self.s, self.policy, self.name = server, policy, name or policy
        self.window, self.read_retries, self.batch_size = window, read_retries, batch_size
        self.cache, self.epoch, self.tally = {}, 0, Counter()
        self.ledger = {"verified": [], "pending": [], "uncertain": [], "conflicts": [], "noticed": []}
        self.retry_after = None
        self.stopped = self.unconfirmed = False

    # -- one call, with the limit rules ---------------------------------------
    def call(self, op, target, **args):
        if self.stopped:
            raise Stop()
        attempts = 0
        while True:
            self.tally[op] += 1
            try:
                return self.s.call(self.name, op, target, **args)
            except DailyLimit as error:
                if self.policy == "after":
                    self.stopped, self.retry_after = True, error.retry_after
                    raise Stop() from error
                raise  # before: the item fails and the batch moves on
            except Throttled as error:
                if op not in READS:
                    raise Uncertain() from error
                attempts += 1
                limit = self.read_retries if self.policy == "after" else 20  # before: no stated bound
                if attempts > limit:
                    self.stopped = self.policy == "after"
                    raise Stop() from error
                self.s.clock += error.retry_after
            except LostResponse as error:
                raise Uncertain() from error

    # -- reads, with the reuse rule from the usage guide -------------------------
    def fresh(self, key):
        hit = self.cache.get(key)
        return (self.policy == "after" and hit is not None and hit["epoch"] == self.epoch
                and self.s.clock - hit["at"] <= self.window)

    def read_task(self, task_id, reuse=True):
        if reuse and self.fresh(("task", task_id)):
            return self.cache[("task", task_id)]["data"]
        data = self.call("get_task", task_id)
        self.cache[("task", task_id)] = {"data": data, "at": self.s.clock, "epoch": self.epoch}
        return data

    def read_comments(self, task_id, reuse=True):
        if reuse and self.fresh(("comments", task_id)):
            return self.cache[("comments", task_id)]["data"]
        notes, page = [], 0
        while True:  # every page: a partial history is not proof of absence
            batch = self.call("get_comments", task_id, page=page)
            notes += batch
            if any(n["author"] == "person" and "Changed" in n["text"] for n in batch):
                if task_id not in self.ledger["noticed"]:
                    self.ledger["noticed"].append(task_id)
            if len(batch) < self.s.comment_page:
                break
            page += 1
        self.cache[("comments", task_id)] = {"data": notes, "at": self.s.clock, "epoch": self.epoch}
        return notes

    def forget(self, task_id):
        self.cache.pop(("task", task_id), None)
        self.cache.pop(("comments", task_id), None)

    def ancestry(self, task_id, checked):
        parent = self.s.tasks[task_id]["parent"]
        while parent is not None:
            if parent not in checked:
                self.read_task(parent, reuse=False)
                if self.policy == "after":
                    checked.add(parent)  # once per batch
            parent = self.s.tasks[parent]["parent"]

    # -- one item -----------------------------------------------------------
    def process(self, item, checked):
        x = item.task_id
        self.unconfirmed = False
        try:
            self.read_task(x, reuse=self.policy == "after")
            self.read_comments(x, reuse=self.policy == "after")
            self.ancestry(x, checked)
            if item.pause:
                self.s.pause(x)
                self.epoch += 1  # anything read before the wait is stale
            write = self.after_writes if self.policy == "after" else self.before_writes
            try:
                stage = write(item)
            except Uncertain:
                stage = self.inspect(item)
                if stage == "missing":
                    self.unconfirmed = False
                    stage = write(item)
            if self.policy == "before":
                self.read_task(x, reuse=False)  # report read
        except Uncertain:
            # A second ambiguous attempt needs a later inspection.
            self.ledger["uncertain"].append(item)
            raise Stop()
        except (Stop, DailyLimit) as error:
            self.ledger["uncertain" if self.unconfirmed else "pending"].append(item)
            if isinstance(error, Stop):
                raise
            return
        if stage == "done":
            self.ledger["verified"].append(item)
        elif stage == "conflict":
            self.ledger["conflicts"].append(item)

    def conflicts(self, item, task):
        return [f for f in item.fields if f in item.expect and task["fields"].get(f) != item.expect[f]
                and task["fields"].get(f) != item.fields[f]]

    def write_fields(self, task_id, fields):
        self.unconfirmed = True
        self.call("update_task", task_id, fields=fields)
        self.forget(task_id)
        actual = self.read_task(task_id, reuse=False)["fields"]
        if any(actual.get(k) != v for k, v in fields.items()):
            raise Stop()
        self.unconfirmed = False

    def write_comment(self, task_id, body):
        self.unconfirmed = True
        sent = self.call("create_comment", task_id, text=body)
        notes = self.read_comments(task_id, reuse=False)
        if not any(n["id"] == sent["id"] and n["text"] == body for n in notes):
            raise Stop()
        self.unconfirmed = False

    def before_writes(self, item):
        x = item.task_id
        for field, value in item.fields.items():
            task = self.read_task(x, reuse=False)
            if self.conflicts(item, task):
                self.read_comments(x, reuse=False)  # look for the person's reason
                return "conflict"  # a person changed what we planned to change
            if task["fields"].get(field) != value:
                self.write_fields(x, {field: value})
        for body, marker in zip(item.bodies("before"), item.markers("before")):
            if any(marker in n["text"] for n in self.read_comments(x, reuse=False)):
                continue
            self.write_comment(x, body)
        return "done"

    def after_writes(self, item):
        x = item.task_id
        if item.fields:
            task = self.read_task(x)  # the planning read counts if still fresh
            if self.conflicts(item, task):
                self.read_comments(x)  # look for the person's reason
                return "conflict"  # a person changed what we planned to change
            change = {f: v for f, v in item.fields.items() if task["fields"].get(f) != v}
            if change:
                self.write_fields(x, change)
        if item.notes:
            state = item.progress_state("after", self.read_comments(x))
            if state != "missing":
                return state
            self.write_comment(x, item.bodies("after")[0])
        return "done"

    def inspect(self, item):
        """Check an uncertain outcome without writing or changing the handoff."""
        x = item.task_id
        self.forget(x)
        task = self.read_task(x)
        notes = self.read_comments(x)
        if self.conflicts(item, task):
            return "conflict"
        fields_ok = all(task["fields"].get(f) == v for f, v in item.fields.items())
        state = item.progress_state(self.policy, notes)
        if state != "done":
            return state
        return "done" if fields_ok else "missing"

    # -- batches ---------------------------------------------------------------
    def estimate(self, items, ancestry=2, extra_comment_pages=(0, 1)):
        """Calls needed, from what is already known; makes no ClickUp call."""
        batches = -(-len(items) // self.batch_size)
        low = high = ancestry * batches
        for item in items:
            base = 2 + (2 if item.fields else 0) + (2 if item.notes else 0)
            low += base + extra_comment_pages[0] * (1 + bool(item.notes))
            high += base + extra_comment_pages[1] * (1 + bool(item.notes))
        return {"low": low, "high": high, "label": "estimate", "balance": "unknown", "batches": batches}

    def run(self, items):
        size = self.batch_size if self.policy == "after" else len(items) or 1
        for start in range(0, len(items), size):
            checked = set()
            for index, item in enumerate(items[start:start + size]):
                try:
                    self.process(item, checked)
                except Stop:
                    rest = items[start + index + 1:]
                    self.ledger["pending"] += rest
                    return self.ledger
        return self.ledger

    def resume(self, ledger):
        """after: settle uncertain writes first, then send only what is pending."""
        self.stopped, self.epoch, self.ledger = False, self.epoch + 1, ledger
        for index, item in enumerate(ledger["uncertain"]):
            try:
                result = self.inspect(item)
            except Stop:
                ledger["uncertain"] = ledger["uncertain"][index:]
                return ledger
            bucket = {"done": "verified", "conflict": "conflicts", "missing": "pending"}[result]
            ledger[bucket].append(item)
        ledger["uncertain"] = []
        todo, ledger["pending"] = ledger["pending"], []
        return self.run(todo)


# -- scenarios ------------------------------------------------------------------
def tree(n, comments=3):
    tasks = [make_task("root"), make_task("epic", "root")]
    tasks += [make_task(f"t{i}", "epic", comments=comments) for i in range(n)]
    return tasks


def ordinary(policy):
    s = FakeClickUp(tree(1))
    a = Agent(s, policy)
    a.run([Item("t0", notes=["Tests pass"])])
    return s, a


def repeat_heavy(policy, n=10):
    s = FakeClickUp(tree(n))
    a = Agent(s, policy)
    items = [Item(f"t{i}", fields={"status": "review", "due": "2026-12-20"},
                  notes=["Checks passed", "PR linked"], expect={"status": "open", "due": "2026-12-01"})
             for i in range(n)]
    a.run(items)
    return s, a


def multipage(policy, comments_matter=False):
    tasks = [make_task("root"), make_task("epic", "root")]
    for i in range(60):
        tasks.append(make_task(f"t{i}", "epic", updated=(5000 if i % 2 else 100), comments=2))
    tasks[-1]["updated"] = 990  # just before the last sync time: clock skew margin must catch it
    tasks[4]["comments"].append({"id": "t2-new", "text": "Changed scope", "author": "person"})  # t2: not updated
    s = FakeClickUp(tasks, page_size=25)
    a = Agent(s, policy)
    last_sync, margin = 1000, 60
    since = None if (policy == "before" or comments_matter) else last_sync - margin
    rows, page = [], 0
    while True:
        batch = a.call("list_tasks", "L1", page=page, updated_since=since)
        rows += batch
        if len(batch) < s.page_size:
            break
        page += 1
    wanted = [r["id"] for r in rows if r["updated"] > last_sync - margin]
    if comments_matter:  # a task's update time does not show new comments
        for r in rows:
            if any(n["author"] == "person" and "Changed" in n["text"] for n in a.read_comments(r["id"])):
                wanted.append(r["id"])
    items = [Item(x, notes=["Weekly sync"]) for x in dict.fromkeys(wanted)]
    a.run(items)
    return s, a, items


def overlapping(policy):
    s = FakeClickUp(tree(12))
    helpers = {"A": range(0, 6), "B": range(4, 10), "C": range(8, 12)}
    owner = {}
    for name, ids in helpers.items():
        for i in ids:
            owner.setdefault(f"t{i}", name)
    if policy == "before":  # each helper reads its own share; the agreed writer writes
        agents = {name: Agent(s, "before", name=f"before-{name}") for name in helpers}
        for name, ids in helpers.items():
            for i in ids:
                agents[name].read_task(f"t{i}", reuse=False)
                agents[name].read_comments(f"t{i}", reuse=False)
        for name, agent in agents.items():
            agent.run([Item(t, notes=["Analysis done"]) for t, who in owner.items() if who == name])
        return s, agents
    lead = Agent(s, "after", name="after-lead")  # one coordinator talks to ClickUp
    for t in owner:
        lead.read_task(t)
        lead.read_comments(t)
    s.clock += 600  # helpers work on local copies only
    lead.run([Item(t, notes=["Analysis done"]) for t in owner])
    return s, {"lead": lead}


def human_edit(policy):
    s = FakeClickUp(tree(3))

    def person(server):
        server.tasks["t1"]["fields"]["due"] = "2027-01-15"
        server.tasks["t1"]["comments"].append({"id": "t1-p", "text": "Changed: keep January", "author": "person"})
    s.on_pause["t1"] = person
    a = Agent(s, policy)
    items = [Item(f"t{i}", fields={"due": "2026-12-20"}, notes=["Dates moved"],
                  expect={"due": "2026-12-01"}, pause=(i == 1)) for i in range(3)]
    a.run(items)
    return s, a


def daily_refusal(policy, limit=40):
    s = FakeClickUp(tree(12), daily_limit=limit)
    a = Agent(s, policy)
    items = [Item(f"t{i}", notes=["Synced"]) for i in range(12)]
    ledger = a.run(items)
    refused_before_resume = s.by_op(a.name, "refused")
    a.at_stop = {k: [i.task_id for i in v] for k, v in ledger.items()}
    a.calls_before_resume = list(s.calls)
    s.new_day()
    if policy == "after":
        a.resume(ledger)
    else:  # no ledger: run the whole batch again, relying on duplicate checks
        a.ledger = {k: [] for k in a.ledger}
        a.run(items)
    return s, a, refused_before_resume


def temporary_limit(policy, persistent=False):
    throttle = [("get_comments", "t0"), ("create_comment", "t1")]
    s = FakeClickUp(tree(2), throttle=throttle)
    if persistent:
        s.throttle = set()
        original = s._enter

        def always(op, target, agent):
            if op == "get_task" and target == "t0":
                s.calls.append((agent, op, target, "throttled"))
                raise Throttled(retry_after=30)
            return original(op, target, agent)
        s._enter = always
    a = Agent(s, policy)
    a.run([Item("t0", notes=["Done"]), Item("t1", notes=["Done"])])
    return s, a


def interrupted(policy):
    s = FakeClickUp(tree(2, comments=19), lose=[("create_comment", "t0"), ("update_task", "t1")])
    a = Agent(s, policy)
    a.run([Item("t0", notes=["Built"]), Item("t1", fields={"status": "review"}, expect={"status": "open"})])
    return s, a


def handoff(policy):
    s = FakeClickUp(tree(12), daily_limit=45)
    first = Agent(s, policy, name=policy + "-1")
    items = [Item(f"t{i}", notes=["Synced"]) for i in range(12)]
    ledger = first.run(items)
    s.new_day()
    second = Agent(s, policy, name=policy + "-2")  # a new session: no cache
    if policy == "after":
        second.resume({k: list(v) for k, v in ledger.items()})
    else:
        for item in items:  # resume reads the actual tasks, then redoes the batch
            second.read_task(item.task_id, reuse=False)
            second.read_comments(item.task_id, reuse=False)
        second.run(items)
    return s, first, second


def unknown_usage(policy):
    s = FakeClickUp(tree(30))
    a = Agent(s, policy)
    items = [Item(f"t{i}", notes=["Synced"]) for i in range(30)]
    estimate = a.estimate(items) if policy == "after" else None
    calls_after_estimate = len(s.calls)
    a.run(items)
    return s, a, estimate, calls_after_estimate


def table():
    rows = []
    cases = {
        "ordinary update": lambda p: ordinary(p)[0],
        "repeat-heavy batch (10 tasks)": lambda p: repeat_heavy(p)[0],
        "multi-page list, fields changed": lambda p: multipage(p)[0],
        "multi-page list, comments matter": lambda p: multipage(p, comments_matter=True)[0],
        "overlapping agents": lambda p: overlapping(p)[0],
        "human edit between reads": lambda p: human_edit(p)[0],
        "daily refusal mid-batch": lambda p: daily_refusal(p)[0],
        "temporary limit": lambda p: temporary_limit(p)[0],
        "interrupted write": lambda p: interrupted(p)[0],
        "handoff to a new session": lambda p: handoff(p)[0],
        "unknown usage, no helper": lambda p: unknown_usage(p)[0],
    }
    for name, run in cases.items():
        before, after = run("before"), run("after")
        rows.append((name, before.by_op(), after.by_op(), before.by_op(outcome="refused"),
                     after.by_op(outcome="refused")))
    return rows


if __name__ == "__main__":
    ops = ["list_tasks", "get_task", "get_comments", "update_task", "create_comment"]
    print("| Case | " + " | ".join(ops) + " | Total | Refused |")
    print("|---" * (len(ops) + 3) + "|")
    for name, before, after, rb, ra in table():
        cells = [f"{before[o]} → {after[o]}" for o in ops]
        print(f"| {name} | " + " | ".join(cells) +
              f" | {sum(before.values())} → {sum(after.values())} | {sum(rb.values())} → {sum(ra.values())} |")
