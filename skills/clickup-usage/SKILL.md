---
name: clickup-usage
description: Shared guide for using the ClickUp MCP sparingly and recovering safely from its limits. Use before any large ClickUp read or update, when planning batches or parallel agents, when ClickUp refuses or throttles a call, when resuming after a limit, for usage questions, or to choose how often a project contacts ClickUp.
license: MIT
compatibility: Works from project instructions and the current conversation without a live ClickUp connection, local history, helper or particular operating system. Saving a preference requires access to the chosen project file.
---

# Use ClickUp calls sparingly

A call is one request to a ClickUp MCP tool. The other ClickUp skills follow this guide whenever they call ClickUp. Its purpose is to protect a limited, shared allowance **without dropping any required check**: scope and ancestry, duplicate checks, pre-write reads, read-back, complete history and cross-system links stay exactly as the other skills require.

For an ordinary request (one or a few tasks), apply it silently: no estimate, no usage talk, no extra call. Its rules matter for large operations, parallel agents and limits.

## What is known about the limits

- **Daily allowance.** [ClickUp's server guide](https://developer.clickup.com/docs/connect-an-ai-assistant-to-clickups-mcp-server) says each tool call counts as one, the allowance is per person, and every connected app shares it (Claude, Codex, Cursor and others). It is a rolling 24 hours that starts with the first request. A new chat, project, model or reconnection does not create a new allowance, and **switching between Claude and Codex (or any other client) draws on the same one**. Plan sizes differ by plan generation and add-on; see [ClickUp's plan tables](https://help.clickup.com/hc/en-us/articles/20686299081879-ClickUp-AI-feature-availability-and-limits). Some plans have no daily cap.
- **Short-term limits.** ClickUp's per-minute API limits also apply and are shared with the public API. They clear in seconds or minutes.
- **Not published:** the remaining balance, whether refused or failed calls count, and the unit of `retryAfter`. ClickUp's own count can exceed what any one app sees. Treat an unknown balance as unknown: never subtract your count from a plan size to claim what is left.

## Large operations: estimate first

An operation is large when it touches more than a handful of tasks or would take more than about 20 calls (an adjustable example). Before the first call:

1. Estimate from what you already know: the binding, earlier reads in this session, the user's request. Make **no discovery call just to estimate**.
2. Count per item: task read 1; comment read 1 per page; field update 1 plus read-back 1; comment 1 plus read-back 1; parent-chain checks once per batch; extra list pages; confirmations the user must give. Give a range when page counts are unknown.
3. Show the estimate, labelled as an estimate, with the balance stated as unknown unless ClickUp reported it. Propose batches (example: 10 items) and a warning point (example: 600 calls in the user's 24 hours). The user may change both; use their numbers when given.
4. Report progress at the end of each batch, not per call. Reassess the estimate there.

Example: "About 70–90 ClickUp calls (estimate) for 10 tasks, in one batch. I can't see your remaining allowance or other apps' use. Start?"

## Reuse reads safely

A read may be reused only within the same account, Workspace, scope and permissions. Note when each read was made.

| Use | Reuse a session read? |
| --- | --- |
| Planning, estimating, reporting, briefing helpers | Yes. Say how old it is when that matters. |
| Pre-write check before changing status, fields or creating a comment or child | Yes, if it is the latest read of that object, taken after your own last write to it, within the reuse window (example: 5 minutes), and nothing intervened: no wait for the user, helper hand-back, limit pause or new session. Otherwise read again. |
| Replacing whole text (a task description, an issue or PR body) | No. Read immediately before. |
| Read-back after a write | No. Always read back. The read-back can then serve as the next pre-write check for that object. |
| Uncertain write, resume after a limit, another writer may be active | No. Read again. |

- Check the parent chain to the bound root once per batch. Check it again if a fresh read shows a different parent or List.
- Duplicate checks still read every page of the children or comments they search.
- If a fresh read shows a person changed something you planned to change, do not overwrite it. Read the discussion, flag the conflict and leave that item pending.

## Fetch less, write less

- Ask only for the relevant tasks. When a verified time of the last sync exists, ask only for items changed since then, minus a margin for clock differences. A task's update time does not prove that no comment was added: read comments, or use a bulk signal such as comment counts if the connected server offers one (discover its schema first).
- Read every page of what you ask for. A partial page set never proves absence.
- Combine compatible field changes into one update, and related progress notes into one comment. Use a bulk operation the server offers when each item can still be read back.
- Give each distinct progress update its own stable key. Keep it for retries across sessions. A later milestone gets a new key even if the wording repeats. Count an update as delivered only when one comment matches both the key and the intended update on the correct task. Flag conflicting or multiple matches for review.
- Do not re-read only to report: use the read-backs.

## Several agents

- By default one coordinator talks to ClickUp. It reads, gives each helper only the IDs, facts and acceptance criteria it needs, with the time of the read, and does all writes and read-backs itself.
- If helpers must call ClickUp, give each an explicit task and non-overlapping items, one agreed writer per task, and a share of the estimate. Stagger large batches across projects.
- Agents on other machines or in other apps cannot see your count or your reads. Do not promise coordination you cannot observe; tell the user to stagger that work.

## Count your own calls

Keep a running tally of the ClickUp calls you make in this session, by kind: reads, extra pages, writes, read-backs, refused. Count each call once, even if a log or tool shows it twice. Label it an estimate that excludes other apps, other sessions and anything ClickUp counts differently. No local history, helper or operating system is needed. Warn once at each threshold the user set, or at the batch warning point.

## When ClickUp refuses a call

| Signal | Treat as | Do |
| --- | --- | --- |
| `retryAfter` of seconds or minutes, or a per-minute message | Short-term limit | For a read: wait the stated time, then retry at most twice (adjustable). For a write: treat its outcome as uncertain and read before any retry. If it persists, stop and report. |
| A daily-limit message, or `retryAfter` of hours | Daily allowance used | **Stop all new ClickUp calls** in this session, including reads and checks. Record the reported retry time exactly as given. |
| A limit error without detail | Unknown | Treat it once as short-term. If it repeats, treat it as daily. |

After a daily refusal, finish independent local work. Do not poll, schedule an automatic retry or start a background job unless the user asks. Never switch client, provider, account or backend to get around a limit: the allowance is shared, and the selection rules forbid it.

Track each change separately in the [handoff](../clickup-handoff/SKILL.md). Record the key and any returned ID, without task text, along with the retry time.

- **Pending** means the change has yet to be sent.
- **Uncertain** starts when sending begins. Keep it here if the request failed or if ClickUp acknowledged it but the follow-up check was blocked or incomplete.
- **Verified** requires reading back the intended result.

After the retry time, check uncertain changes first. If interrupted again, preserve all unresolved entries and stop. Only a complete check showing the change is absent permits a new attempt under the original approval. Refresh pending items before continuing. Skip verified items unless the work touches them again.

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

> Use clickup-usage for this project. Estimate ClickUp calls before large updates, batch them in groups of 10, and stop new ClickUp calls after a daily refusal. Keep all required checks.

Explain that the file affects future sessions and may be shared. Recommend session-only if ownership or privacy is unclear. Wait for explicit approval; never put a personal preference in shared or global instructions. Preserve unrelated text, skip an equivalent rule, save no account details, usage history or task data, and verify the edit.
