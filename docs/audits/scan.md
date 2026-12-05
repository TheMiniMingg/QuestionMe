# Scan audits

The user asked on 2026-12-05 for a way to "manually scan, get a list of what QuestionMe
sees, and then select the things we can have it watch based on what it sees", then for 3
audits of it while it was built. Scan is `questionme scan` (`src/questionme/schedule/scan.py`,
`src/questionme/interfaces/cli/commands/scan.py`), **Scan…** in the Mac app's Watching
(`macos/Sources/QuestionMe/ScanView.swift`, `macos/Sources/QuestionMeCore/Scan.swift`) and
**Scan** on the local web page (`src/questionme/interfaces/web.py`). Guide:
[docs/schedule.md](../schedule.md#picking-what-to-watch-questionme-scan) and
[docs/mac-app.md](../mac-app.md).

The rules each round checked: scanning makes no model call and changes nothing; nothing is
watched until picked; picking allows only what it shows; a public install never names the
private add-on; every word has Chinese; costs are honest about the limits that hold them.

Found while writing the tests, before the first audit: the "last review cost" was the most
recently *created* review rather than the most recently finished one; it is now ordered by
when each review finished.

## Round 1

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | The Saturday review of more watched targets than `max_reviews_per_day` (20 by default) skips the rest that week ("Daily cap ... was not reviewed"), and nothing told someone ticking 30 folders. | Medium | The picked line warns when the watched-for-Saturday count would pass the daily limit, and says where to change it (`questionme caps set reviews-per-day`, the app's Settings › Spending). The report carries `reviews_per_day` and `watched_weekly`. |
| 2 | Nothing warned when a month of the picks' Saturday reviews would pass what is left of the monthly limit (which stops every review). | Low | A second warning on the picked line. |
| 3 | The web form watched whatever locators it was sent, so it could add any folder or site to the allowlist, not only rows the page showed (the session cookie and form token are still needed). | Medium | The page scans again and watches only rows that scan can pick; anything else is refused with "it is not in the scan's list any more". |
| 4 | An allowed website the web reader refuses (an IP address) was listed as allowed; picking it watched a target that can never be read. | Medium | A website gets a row only when the web reader can read it. |
| 5 | The command line said $4.34 a month where the app said $4.33 for the same pick: Python multiplied by 52/12, the app by the 4.33 in the JSON. | Low | Both use 4.33. |
| 6 | Targets reviewed before were listed without a cap (up to 500 rows of single files and pages). | Low | At most 40 per group, then "…and N more not shown". |
| 7 | A folder reviewed before but outside every allowed folder showed as a file, with its full path instead of `~/…`. | Low | Its kind and place are worked out as for listed folders. |
| 8 | The GitHub token's list counted archived repositories toward its 60, so fewer showed, and never said when more were left out. | Low | It reads up to 200, shows 60 that can be picked, and says how many more. |
| 9 | On the command line and web page, every trade source row repeated "every new trade is checked…", and the group title said it again. | Low | Group title "Trades" with one note under it, as in the app. |
| 10 | A scan that failed on the web page (unreadable settings, a locked store) sent no page at all. | Low | The page says "The scan did not finish: …". |
| 11 | In the app, a click on a row's tick box could also reach the row's own tap and untick it again. | Low | Only the row's words take the tap; the box handles its own clicks. |

Checked and fine: no model client is built anywhere in the scan or the pick (tests assert no
cost records, targets, reviews or settings change); the token list asks GitHub only for
names, privacy, archived and pushed date, and refuses a token that can write; folder walks
never follow links and skip hidden, ignored and secret-looking folders; `--json` stays
English; the add-on's groups, titles and reads appear only where `mingstreet.offered()`, and
a target left from an earlier install is not shown in a public one; locators are spelled
one way (`normalize_locator`) so a folder reviewed as `git:` is known as `file:` and the
other way round.
