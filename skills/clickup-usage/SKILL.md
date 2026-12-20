---
name: clickup-usage
description: Shared guide for using the ClickUp MCP sparingly and recovering safely from its limits. Use before any large ClickUp read or update, when planning batches or parallel agents, when ClickUp refuses or throttles a call, when resuming after a limit, for usage questions, or to choose how often a project contacts ClickUp.
license: MIT
compatibility: Works from project instructions and the current conversation without a live ClickUp connection, local history, helper or particular operating system. Saving a preference requires access to the chosen project file.
---

# Use ClickUp calls sparingly

A call is one request to a ClickUp MCP tool. The other ClickUp skills follow this guide whenever they call ClickUp. Its purpose is to protect a limited, shared allowance **without dropping any required check**: scope and ancestry, duplicate checks, pre-write reads, read-back, complete history and cross-system links stay exactly as the other skills require.

For an ordinary request (one or a few tasks), apply it silently: no advance estimate, usage discussion or extra call unless a limit or warning applies. Its rules matter for large operations, parallel agents and limits.

## What is known about the limits

- [ClickUp's server guide](https://developer.clickup.com/docs/connect-an-ai-assistant-to-clickups-mcp-server) counts one unit per tool call, excluding `initialize` and `tools/list`. Where a daily cap applies, the 24 hours start with the first request. **Switching between Claude and Codex never gives a new ClickUp allowance.** All connected apps share it per person, across chats, projects and models.
- [ClickUp's plan tables](https://help.clickup.com/hc/en-us/articles/20686299081879-ClickUp-AI-feature-availability-and-limits) distinguish existing and new plans. Per-minute limits shared with the public API apply even without a daily cap.
- These guides don't specify how to interpret a bare `retryAfter` number, how failures or hidden retries are counted, or how to see a live balance. Leave the balance unknown unless ClickUp reports it.

## Count and plan

Count each observed ClickUp MCP attempt once in this session by operation, including every page, retry and read-back. Mark failures and refusals on those attempts without adding them again. Keep planned calls separate. Label the tally an estimate. It misses other sessions, apps and unseen attempts. Never infer a balance from it. No logs, local helper or particular operating system are needed.

For large work (many items or expensive histories), before calling:

1. Use the request, binding and available reads. Never call just to estimate. Allow for scope and parent checks, task reads, list and discussion pages including replies, changes and their read-backs. Include required refreshes and duplicate checks. Give a range and assumptions for unknowns. List user approvals separately.
2. For example, ten single-comment updates with one task read, one comment page, one post and one confirmation page each, plus two shared parent reads, cost about 42 calls after setup. More pages or checks cost more.
3. Agree on a suitable batch size and warning point when needed. **10 items, 600 estimated session calls and a 5-minute planning window are adjustable examples.** Use the user's choices. At milestones report verified progress and revise the estimate. If attempts plus the next batch reach the warning point, warn before starting it and reassess size or timing. A warning grants no permission or capacity.

## Reuse reads safely

- Group identical planning requests before sending them. One coordinator can fetch a complete list once for several helpers. Match the same session, account, Workspace, scope, permissions, tool, target, filters, requested fields and pages. Keep the read time. Use recent results for planning or reporting only while they remain relevant.
- A time window alone never proves freshness. Discard affected reads after changes, possible concurrent edits, waits, hand-backs, limits or a new session. Recheck the parent chain per batch and after interruptions or a move. Stop if scope is uncertain.
- Make the current task and discussion reads part of the required pre-write check. An uninterrupted check can serve both purposes. Never substitute an earlier planning snapshot. Read whole text immediately before replacing it. Check all required pages for duplicates and always read back each change. Only a still-current read-back can double as the next immediate check of that object.
- Compare affected fields and discussion with the approved plan. On a human edit that conflicts, preserve it, flag it and leave the change pending. If another writer may intervene, coordinate before writing. A read cannot prevent a race.

## Fetch less, write less

- Read only relevant tasks. When safe, filter changes from the last verified sync with a margin for clock differences. Advance that point only after complete verification. Task timestamps and unchanged comment counts can miss edits or replies. When discussion matters, read complete histories including required replies. Where possible, check each discussion just before deciding on that item so a separate planning scan is unnecessary.
- Combine compatible field changes and related progress notes within their approved scope. Use bulk operations only if each item's checks, outcome and read-back remain available. Report from verified results.
- Give each distinct progress update its own stable key. Keep it for retries across sessions. A later milestone gets a new key even if the wording repeats. Require exactly one matching key and intended update on the correct task. Flag conflicting or multiple matches for review.

## Several agents

One coordinator normally handles all ClickUp reads and writes. Give helpers only the relevant IDs, facts, acceptance criteria and read time. If calls must be delegated, assign explicit, non-overlapping tasks, one writer per item and a share of the estimate. Stagger known batches across projects. Share stop signals where possible. Never promise coordination across apps or machines that cannot share state.

## When ClickUp refuses a call

Use the explicit reason first. A daily window can have only seconds left. Neither the wait length nor `RATE_LIMIT_EXCEEDED` alone proves which limit fired.

| Signal | Action |
| --- | --- |
| Daily refusal, even with a short wait | **Stop all new ClickUp calls**, including checks and queued work. Notify participating agents. Finish safe local work only. |
| Explicit temporary or per-minute limit | Respect the stated wait. Retry only eligible reads, at most twice by default. If the wait is unclear, retries run out or the signal changes, stop and reassess. A sent write needs reconciliation after the wait, never an automatic resend. |
| Ambiguous limit or unclear retry time | Pause, preserve the response's timing information and report the uncertainty. Do not probe or guess units. |

Record the reported retry time or delay exactly, with the observation time and time zone. Mark missing timing unknown. Carry the pause into the next session. Never change client, provider, account or backend to evade a limit. Do not poll, schedule retries or start background jobs without explicit permission.

Keep a [private handoff](../clickup-handoff/SKILL.md) in an approved private location or give the user a short note to paste into the next session. A new chat may not see the old one. Include the approved scope, last check, pause and timing, and each change by service, target, stable key, returned ID if any, evidence of any explicit rejection before execution and a reference to the approved intent. Omit task text and credentials.

- **Pending** means unsent. Flag conflicts for review.
- **Uncertain** starts at send, including lost replies and blocked or incomplete confirmations.
- **Verified** requires reading back the intended result.

When resuming interrupted work without a complete record, ask for the handoff or missing facts before calling ClickUp. Do not guess keys or reconstruct approvals. Resume only after the reported wait, or if timing is unknown, when the user or ClickUp confirms restored access without a probe. Recheck identity, permissions and scope. Reconcile uncertain changes first with fresh complete reads. If interrupted again, retain all unresolved entries. Skip verified changes, refresh pending work and do only what is still authorized.

Retry only with positive evidence that the change never took effect, such as explicit rejection before execution, **and** a complete fresh check. A limit message alone, a missing comment or a field back at its old value cannot prove this. A person may have undone a change even when the original reply was lost. Flag missing or conflicting evidence for review and never create a replacement.

## Recommend a working pattern

When asked how often to contact ClickUp, or after a limit, offer these and recommend one. Ask only for facts that change the choice. During routine work apply the existing choice quietly.

| Choice | Best fit | What the agent does |
| --- | --- | --- |
| On request | Solo work, scarce calls or repeated limits | Work from available material. Contact ClickUp only on explicit request. Flag anything that needs fresh evidence. |
| Milestones | Personal projects with occasional collaboration | Read the relevant task at the start of work. Combine authorized updates at a decision, blocker or handoff. |
| Active collaboration | Fast-moving shared work with room for more calls | Refresh the affected tasks when decisions depend on current changes. Send authorized updates as they matter. Avoid idle polling. |

These choices adjust optional activity only. No preference grants permission to write or skip a required check.

## Keep the task and project aligned

- **Start or resume.** Compare the current task and relevant discussion with the last verified handoff and project evidence. ClickUp defines the objective and acceptance criteria; project files, tests and GitHub show what actually happened.
- **Before a decision or update.** Refresh what may have changed, under the reuse rules above. If requirements conflict or a task was reassigned, moved or closed, pause the affected work and flag it. Never let the newest timestamp alone decide.
- **At milestones and handoff.** Send only missing, approved progress, combined. Verify it. State what was last checked and when, what is pending and what is uncertain.
- **When access is limited.** Mark ClickUp state unverified and continue only independent work. Never close a task on stale evidence.

## Offer a project preference

When setting up a personal project or after a limit, offer once: this session only, a rule saved in the named personal project, or no change. Check which project instructions the agent actually reads. Common choices are `AGENTS.md` for Codex and `CLAUDE.md` for Claude Code. For another agent, use its documented equivalent. If the agents share an instruction file, keep one rule there. Preview the exact path and text before saving.

> Use clickup-usage for this project. Estimate ClickUp calls before large updates, use agreed batch sizes, and stop new ClickUp calls after a daily refusal. Keep all required checks.

Explain that the file affects future sessions and may be shared. Recommend session-only if ownership or privacy is unclear. Wait for explicit approval; never put a personal preference in shared or global instructions. Preserve unrelated text, skip an equivalent rule, save no account details, usage history or task data, and verify the edit.
