# Source check audits

The user asked on 2026-12-05 for a check at the start of every review that finds the sources
the review needs that are unreadable, stale, blocked or mis-keyed, and raises each one as the
review's first question ("I couldn't read X, so Y went unchecked"), with the fix. It makes no
model call and costs nothing. It shows in the Mac app, on the web page and on the command
line, in English and 简体中文. Then 3 audits of it while it was built.

The check is `src/questionme/review/sources.py` (with `review/source_marks.py`), the error
classes in `src/questionme/connectors/health.py`, and `ReviewLoop._check_sources` /
`_late_sources` in `src/questionme/review/loop.py`. Trade sources go through
`brokers/job.py` (`_source_questions`) and `brokers/service.py` (`read_ok_at`). Guide:
[docs/review.md](../review.md#the-source-check-before-any-model).

The rules each round checked: no model is asked anything before the check, and nothing is
paid when the target itself cannot be read; a source problem is only what the source said
about itself (never a wrong locator the model planned, a safety refusal or the user's own
scope); each problem is asked once and carried while it is open; each fix is something the
user can do, in words they can follow; every word has Chinese in the house terms; source
questions come first everywhere.

## Round 1

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A website target was never read before the model was paid: the check only listed it, and a site's listing is the site itself, so a 404 or a dead host went unnoticed until the model's reads failed. | High | The check lists the target, then fetches it when the listing is only the target itself or failed. A whole-target failure now stops the review before any model call. |
| 2 | A listing failure was raised as its own problem even when fetching the target explained it (a single file, a page), so one missing file gave two questions. | Medium | The listing failure is skipped when the fetch fails for the same reason or reads fine. |
| 3 | One site down marked every website down for the rest of the review, and a site's 403 was called a key or sign-in problem (websites take no key). | High | Websites are marked down per host (`web:<host>`, `down_key`). A site that refuses the read is "Source not allowed: it refused the read"; a 403 on a read the model planned is not a source problem. |
| 4 | GitHub and website network errors ("request failed: ConnectError", "ReadTimeout") were not recognised, and a timeout was called "could not be reached". | Medium | Both shapes are recognised; timeouts are checked first and say "it did not answer in time". |
| 5 | Asking again ignored the kind of problem: a source that read fine after a key problem could still have an old "stale" question answered, and the other way round. | Medium | A source counts as read fine since an answer only when that review did not find the same kind of problem with it. |
| 6 | A GitHub 404 said "check the address", but GitHub answers 404 for a private repository the token cannot see. | Medium | The fix names the token first (`questionme connect github`), then the address. |
| 7 | Optional sources the user had left unset (filings, economic data keys) were raised on every target the model tried them for. | Medium | Reads of sources the user never set up are not source problems; only sources the review needs are. |
| 8 | `FileNotFoundError` from the file reader was classed as "could not be read" instead of "missing", so its fix did not say the file was moved or deleted. | Low | Counted as missing. |
| 9 | What was read fine was keyed by connector while problems were keyed by host for websites, so a site that recovered was never marked as possibly settled. | Low | Both are keyed by `source_of()` (`web:<host>` for websites). |

Also fixed while running the round: `tests/schedule/test_watch.py::test_weekly_deep_review`
depended on today's date (it fails on main on a Sunday); it now sets the review's time.

Checked and fine: the loop runs the check before framing, keeps its questions first in
`question_ids` through a finished, cancelled or failed review, and a check that breaks is
logged and the review goes on as before; the check builds no model client and records no
cost; probing a single file, a folder and a site with a mock transport (missing file, 404,
403, timeout, one host down) gave one question each, with the right fix.

## Round 2

Each surface was rendered from real reviews (a source that times out halfway, a target whose
sign-in expired, a Webull key refused) in English and 简体中文: the command line (`questionme
reviews <id>`, `questionme questions`), the web page's question list, question and review
pages (also what the Mac app's Questions shows), and the digest and notification text.

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A problem met halfway through the review was labelled "From the source check, before any model was asked", and its question said "QuestionMe tried it itself before reviewing": both false for a source that went down after the model had read from it. | Medium | Labels say "source check (no model)", which holds for both; *why it asks you* says when it was met: before the review, in the reads this review made, or when the trade check read new trades. |
| 2 | "Already checked" gave a read that was never tried the first read's error ("Read inputs.json: ReadTimeout"), because reads and their errors were kept in two lists de-duplicated separately; two reads with different errors could also swap them. | Medium | Each read keeps its own outcome; a read skipped because the source had already failed says "not tried, since the source had already failed in this review". |
| 3 | A page a website refused (403) got the fix "Let QuestionMe read it in Settings", which cannot help: the fix for a refused page sat under the wrong kind of problem. | Medium | It says the site refused to show the page (a login or a block on automated readers) and to review a public page or leave it out. |
| 4 | An empty folder, or one with only hidden, ignored or secret-looking files, was raised as "it is not there (moved or deleted?)" and the fix said to stop watching it. | Medium | "There is nothing in it QuestionMe can read", with a fix that says which files are never read. |
| 5 | On a Mac, a folder such as Documents that the program running QuestionMe has no access to listed as empty (the folder walk skipped the refusal), so the review would report an empty folder, or nothing. | High | The file reader reports a folder it cannot open; "Operation not permitted" and "Permission denied" are "this computer did not let QuestionMe read it", with the fix (System Settings › Privacy & Security › Full Disk Access, naming the program). Also a Help entry, in both languages. |
| 6 | When the listing and the read of a target both failed, the read's "not there" always won, even when the listing had said why (refused by the computer or the source). | Low | The error that says more is kept. |
| 7 | A trade source's question said "The rest of this review's questions rest only on what it could read", but the trade check is not a review; "I couldn't read trade source webull" read awkwardly. | Low | Its own *why it matters* (new trades are not compared with their plans until it reads); "the trade source webull". |
| 8 | When a run found both a source that could not be read and trades off their plans, the notification was titled only "Trades that differ from their plans", though the source question comes first. | Low | A title naming both. |
| 9 | Connection refused, DNS failures, "Too many requests" (IBKR's 1018) and file permission errors in broker messages were "it failed the read". | Low | Named as could not be reached, limiting requests, or refused by the computer. |
| 10 | QuestionMe's own words about a read ("the tool … is not on the allowed list", "a source policy in settings …", how old the data was) were English inside Chinese questions. | Low | Written in the question language. |
| 11 | In Chinese, the sources block on the review page and the command line ended sentences with ". " after Chinese text, and named the source in the question language while the reason was in the display language. | Low | One translated sentence ("{what}。未检查：{unchecked}。"); the source's name follows the display language like its reason. |

Chinese wording also corrected: a pick is 推荐 (as elsewhere), not 精选; the book is
持仓组合, not 账本.

Checked and fine: source questions come first in every list, the digest and notifications;
the whole-target note reads correctly in both languages; command lines inside backticks are
unchanged in Chinese; `--json` stays English.

## Round 3

This round checked cost and safety, scheduled reviews, asking once over many runs and many
targets, the pull-request check, and the Mac app's Watching rows.

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | A problem with the source itself (a sign-in that expired, a server that is down, data that stopped updating, a source not set up) was asked once per target: with ten watched targets on one server, one expired sign-in made ten identical questions. | High | Such a problem is asked once: a later review of any target that meets it carries the open question instead of asking again, and "read fine since the answer" counts reviews of any target. A problem with one target (a missing file, a refused page) is still asked per target. |
| 2 | When a problem's question had been answered and was not asked again (the source had not read fine since), the review's note still said "The first question says how to fix it", though it asked none. | Medium | The note says the question was answered before and is not asked again until the source reads fine; the sources block on the web page and the command line says the same. |
| 3 | The pull-request check ran the source check too. It has nothing to find there (the diff comes with the run), but anything it raised would point at local settings in a pull-request comment. | Low | Turned off for the pull-request check, as for replays. |
| 4 | Notes read "…asked anything: the fakestreet MCP server: its sign-in expired" (two colons in a row). | Low | Written as the question writes it: "the fakestreet MCP server (its sign-in expired)", "MCP 服务器 fakestreet（登录已过期）". |

Checked and fine: a review whose target cannot be read makes no model call and records no
cost (the tests assert both); replays and the pull-request check skip the check; a check
that breaks is logged and the review goes on as it would have; the check's reads go through
the review's read cache, so the framer does not read them again; a scheduled review that
stops at the check is reported like any failed review (at most once per scheduled review,
and its question is carried, not asked again); the Mac app's Watching row shows the note in
full (under 300 characters).

Known limit: an open question about the source itself is marked "possibly settled" when a
review of the target it was first asked on reads the source fine; reviews of other targets
that read it fine do not mark it.
