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
