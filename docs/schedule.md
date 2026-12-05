# Schedules and delivery

The code is in `src/questionme/schedule/`; the records (`JobRun`, `Delivery`,
`ChangeProposal`) are in `schemas/schedule.py`.

## Install

`questionme setup` installs it. By hand:

```
questionme schedule install     # launchd agent on macOS, systemd user timer on Linux
questionme schedule status      # health line, each job's next and last run, misses
questionme schedule jobs        # every job, built in or from a plugin
questionme schedule run morning_digest
questionme digest               # the latest morning digest (--now builds one)
questionme schedule uninstall   # stored runs and digests are kept
```

`questionme pause` stops the scheduler's work without uninstalling it: no job runs and no
scheduled review starts until `questionme resume` (or the end of `--days N` / `--hours N`).
Pausing cancels scheduled reviews that have not started; `--stop-running` also stops the
ones running. Slots that pass while paused are skipped, not reported as missed. Costs and
every limit: [costs.md](costs.md).

The agent runs `python -m questionme.schedule tick` every 5 minutes, at login, and when the
computer wakes. Each tick takes a file lock, runs whatever is due, sends deliveries that are
ready, starts queued scheduled reviews in background workers (at most
`max_running_reviews` at a time), and records that it ran.

The agent's file holds no secret. It copies only `QUESTIONME_DATA_DIR`,
`QUESTIONME_ENGINE_FACTORY` and a fixed `PATH`. **Keys must be in the keychain**
(`questionme setup`); a key that is only in your shell's environment is not visible to
launchd, and scheduled reviews will fail with a notice saying so. `questionme doctor` warns
about such a key before it bites.

On Linux the timer is a systemd **user** unit: it needs a user session bus (`systemctl --user`
fails over plain SSH without one), and it stops when you log out unless lingering is on
(`loginctl enable-linger $USER`). If `schedule install` showed an error, `questionme schedule
status` will keep saying the scheduler has not run.

## Quiet by default

QuestionMe runs while you work on something else, so it interrupts only when it has
something worth your attention:

- **Pop-ups** are for a critical, evidence-backed question (at once, even in quiet hours),
  a high or critical, evidence-backed data problem (as soon as it is found, outside quiet
  hours),
  follow-ups with new questions, a morning digest that has questions or a health
  problem, and a learning report with proposals. A digest with nothing new, or a learning
  report with nothing to propose, is written to its file and shown by `questionme digest`,
  but does not pop up.
- **A failure is told once a day per cause.** If the same thing keeps failing (a model key
  that is missing, a source that is down), the first failed run raises a notice and the
  rest only show in the health line and `schedule status` until a day has passed or the
  cause changes.
- **Not set up is not a failure.** A job that reads a source you have not connected is
  skipped quietly, and never reported as failed.
- **A fresh install does not backfill.** The first tick runs only a slot that passed in the
  last 30 minutes; earlier slots that day are not run and not reported as missed.
- **A click opens your questions.** With `terminal-notifier` installed (setup offers to
  install it with Homebrew), clicking a notification runs `questionme open`, the local page
  with the tap buttons.

For click-to-open notifications on macOS, install `terminal-notifier`
(`brew install terminal-notifier`). Without it, notifications use `osascript` and open
nothing when clicked; the full text is always in the delivery file.

## Catch-up after sleep

Every job has slots from its cadence (in New York time, on NYSE trading days unless it
says otherwise; holidays and early closes are in `schedule/calendar.py`, and
`extra_closures` adds more). When the computer wakes, each slot missed while it slept:

- runs late if it is still within the job's catch-up window (6 hours unless the job says
  otherwise); the run is marked `catch_up`;
- is recorded as **missed** with a notice if it is older than that, so nothing fails
  silently;
- is recorded as **skipped** ("covered by the run for …") when a later slot of the same
  job also missed, because only the latest one needs to run.

Each slot is claimed once by its stable id, so two ticks never run it twice. A run that is
waiting (its source has not published yet) is retried until its `retry_until`, then failed. A
run left `running` for 30 minutes (the computer slept mid-run) is failed as interrupted.

## Built-in jobs

| Job | When (ET) | What |
| --- | --- | --- |
| `morning_digest` | 08:45 | 3 to 5 new or changed questions, the health line, sweep results and notices. |
| `learning_report` | 1st of the month, 18:00 | Proposed changes from last month's feedback. Nothing changes until you approve. |
| `trade_check` | 12:45, 16:45 | Reads new trades from the broker sources you turned on and asks about trades that differ from their plans ([docs/brokers.md](brokers.md)). Skipped, touching nothing, until you turn trade reading on. Uses no model. |

Two more built-in jobs, a decision-source sweep and a picks follow-up, run only when their
source is connected; the private add-on for that source documents them. Everywhere else they
are skipped quietly.

A plugin adds a job through the `questionme.jobs` entry-point group (a `Job`, or a function
returning a list of them), or `register_job()` at import. A job gets a `JobContext` with
read-only fetches (`ctx.fetch(locator)`), job state (`ctx.state_get/state_set`),
`ctx.queue_review(...)`, `ctx.deliver_when_done(...)` and `ctx.notice(...)`.

## Deliveries

Every delivery is written to `deliveries/<date>/<kind>-<id>.md` in the data folder (mode
0600, never inside a git repository). The desktop notification is a short pointer to it.

- **Digest.** Only questions asked or reopened since the last digest that no digest showed.
  Ordered: what is most urgent from a connected decision source (events ahead on names you
  hold, newly failing checks), then its trades, calls, rule changes and data health, then
  postmortems, then the rest; within a group critical and evidence-backed first. A critical, evidence-backed question always makes the list.
- **Notification.** Waits for its reviews to finish (or until its due time), drops
  questions already sent, and sends the top few. Nothing new means nothing is sent.
- **Critical items.** A new critical, evidence-backed question is sent to the desktop at
  once, even in quiet hours (22:00 to 07:00 by default).
- **Data problems.** Bad data feeds every decision made on it, so a high or critical,
  evidence-backed question about data (the data and systems integrity domain, or a
  data-integrity question) is sent as soon as a review finds it. One found in quiet hours
  goes out at the first tick after them, and none is sent twice. Turn this off with
  `"data_problems_at_once": false` under `notifications`. Everything else waits for the
  digest, which still lists the questions that were pushed.
- **Notices.** Failures, misses and source errors. Urgent ones go to the desktop once; all
  of them appear in the next digest.

## Health line

At the top of every digest and in `schedule status`, computed from stored records:
scheduled runs ok out of total, missed and failed runs, failed scheduled reviews, reviews
running and queued, spend this month against the cap, how fresh a connected decision
source's data was at its last sweep and how many data problems it reports, failed desktop
notifications, and when the scheduler last ran. Any miss, failure or a scheduler silent for
20 minutes turns it from `OK` to `Attention`.

## Postmortems

When a connected decision source closes a trade or marks a call wrong, the sweep gives it
a postmortem: the outcome is recorded as a decision, the questions asked earlier on
the same name are counted, a problem is logged for a loss past `log_problem_loss_pct` or a
wrong call (you confirm or reject the link to an earlier question; the scheduler never does),
and a short review asks what the outcome shows about what was assumed. The review is the
only part that costs money; the switches under `postmortem` turn it down, and the outcome
is still recorded and logged without it.

## Learning report

Monthly, from your own feedback only (the assistant's and the scheduler's never count):

- a check whose questions you dismissed 80% of the time, with no problem caught: switch off;
- 60%: rank lower (weight 0.5);
- a check whose questions you marked good or that named a problem 40% of the time: rank
  higher (weight 1.5);
- the same at the domain level with twice the minimum sample (0.7 or 1.3);
- a switched-off check whose domain had problems no question named: switch back on.

```
questionme learning list
questionme learning approve prp_... [--note ...]
questionme learning apply      # applies approved ones whose exams pass on your model
questionme learning revert prp_...
```

An approved change applies only when each of its domains has a passing exam on your
configured model, on the current version of the exam (the rule reviews use; a pass does not
expire); otherwise it is `blocked` with a note naming the exams to run. Applied changes live in `learning/overrides.json` in the data folder and
affect ranking in reviews and digests. A critical, evidence-backed question is never held
back or pushed down by them.

## Settings

`schedule.json` in the data folder (no secrets; it refuses anything that looks like one):

```json
{
  "digest": {"at": "08:45", "max_questions": 5, "copy_to": null},
  "notifications": {"desktop": true, "quiet_start": "22:00", "quiet_end": "07:00"},
  "learning": {"day": 1, "at": "18:00", "min_questions": 5},
  "enabled": {"learning_report": true},
  "max_reviews_per_day": 20, "max_running_reviews": 2, "review_cost_usd": 1.0
}
```

`top_picks`, `sweep` and `postmortem` hold the switches for a decision source connected
through a private add-on, which documents them; any name they do not know is refused when
the file is read, rather than quietly reading nothing. A job name under `enabled` that no
job has (`questionme schedule jobs` lists them) changes nothing, so `schedule jobs`,
`schedule status` and `questionme doctor` name it, with the closest real name.

## Watched targets

```
questionme watch <target> [--no-changes] [--no-weekly] [--min-hours 4]
questionme watch                # list what is watched
questionme unwatch <target>
```

Two built-in jobs act only on targets you watch (code in `schedule/watch.py`):

| Job | When | What |
| --- | --- | --- |
| `change_triggers` | every 15 minutes | Re-reads each item of the target's latest snapshot and compares content hashes. A change must hold still for one check, so a file being edited is not reviewed half-written. Then it queues a quick review (at most 3 questions) whose angle names the changed items, and sends a notification when it finishes. |
| `weekly_deep_review` | Saturdays 09:00 ET | A deep review of every target watched weekly, unless one ran in the last six days, sent as one report when they finish. |

The change trigger needs the target to have been reviewed once, because it measures change
against that review's snapshot. The same change is never reviewed twice. Change-triggered
reviews of one target are at least `--min-hours` apart (4 by default). Items that cannot be
read count as unknown, not as changed. New files in a watched folder are picked up by the
next full review, not by the 15-minute check. Both jobs count toward
`max_reviews_per_day`. The watch settings are stored on the target (`attributes.watch`),
so exports carry them.

### Picking what to watch: `questionme scan`

```
questionme scan                      # a numbered list; on a terminal it asks which to watch
questionme scan --offline            # ask no website or service
questionme scan --watch <item>       # watch without asking (repeat for more)
questionme scan --json               # the list, for scripts (English)
```

The scan (code in `schedule/scan.py`; **Scan…** in the Mac app's Watching and **Scan** on the
local web page do the same) lists everything QuestionMe may read: each allowed folder and the
project folders inside it (two levels down at most, 40 per folder, skipping hidden, ignored
and secret-looking folders), the git and GitHub repositories you allowed and, with a stored
GitHub token, up to 60 others it can read (most recently pushed first, archived ones left
out, not allowed yet), allowed websites (a wildcard names no single page, so it gets no
row), connected tool servers, targets reviewed or watched before, and trade sources (for
information only: the trade check already covers every new trade).

Each row says whether it is watched, was reviewed before, or is new, and about what one
review costs: its own finished reviews when it has some, else your last finished reviews
(three or more), else a quick review's typical use at your model's price, clamped to
`review_cost_usd` (a watched target's reviews are scheduled ones). A month of Saturday
reviews is that times 4.33 (52 weeks / 12). The picked line warns when the picks would
make more Saturday reviews than `max_reviews_per_day` (the rest are skipped that week), or
a month of them would pass what is left of the monthly limit.

Scanning makes no model call and changes nothing. Online, it reads only GitHub's list of the
token's repositories (names, private, archived, pushed date; never their content) and,
where the private add-on is installed, its lists. The add-on's items are watched for the
Saturday review only: their numbers change with every build, and the add-on's own sweeps
already review each new item (the row's Options… changes that). A tool server that allows no
tools is listed but cannot be picked, since a review of it would read nothing. Before
`questionme setup` picks a model, costs show as not known. Picking (`--watch`, the app's **Watch**,
the web page's **Watch the ticked ones**) adds the item to the allowlist when QuestionMe
could not read it yet, as `questionme allow` does, then watches it with the usual options. A
target watched already keeps its options. Picking starts no review: change reviews start
after the first one (the Saturday review, or `questionme review <item>` now).
