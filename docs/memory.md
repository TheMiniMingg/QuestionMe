# Memory and responses

Roadmap v3 step 4. Code: `src/questionme/memory/`, hooked into the review loop
(`review/loop.py`), the review service (`review/service.py`), the MCP server and the CLI.

## Your responses

| You tap | Question status | What else happens |
| --- | --- | --- |
| thumbs up | addressed, no action | A note becomes context for the next review. |
| thumbs down | addressed, needs work | Opens one follow-up question ("What is the fix for "<the question>", and what will show that it worked?"), linked by `follow_up_of`. A note becomes context. |
| ! | unchanged | Quality signal: good question. |
| Dismiss (optional reason) | dismissed | The reason feeds the learning report and how later questions are written. A critical, evidence-backed question is never silenced: it can come back if the target changes materially. |
| defer | deferred | Carried, not asked again. |
| answer (a note) | unchanged; a clarifying question becomes addressed, no action | Becomes a claim you confirmed; a revised answer supersedes it. Your answer to "what is this target for" is kept as your declared intent, so the next review starts instead of asking again. |

Only your own taps count. Claude, through the MCP server, can only propose a response; you
accept it in the app's confirmation form, on the page (`questionme open`), or with `questionme respond --accept <response id>`. **No tap ever touches evidence**:
evidence becomes supported or contradicted only through a verification by QuestionMe's own
checks. Tag a response with `--tag changed_my_decision` to count it as a hit.

## Across reviews

Every review snapshots its target. When the next review runs:

1. **Stale propagation.** Evidence citing an item whose hash changed (or computed from the
   target without citing one) becomes `stale`; claims read from it too (never your own
   answers); questions resting on them get `stale_since`. Nothing reopens at this point.
   An item missing from the new snapshot is not a change.
2. **Resume.** A review interrupted by a stopped process is marked failed and a new review
   picks up its hypotheses, evidence and findings (once; see `memory/resume.py`). Resume
   runs after stale propagation: a hypothesis whose evidence went stale comes back open
   and is investigated again, and its old finding is not carried.
3. **Context.** Your answers and stated intent from earlier reviews join the map, so a
   restart keeps context and answers. They are listed first, so a large map never cuts them
   off. What your answers and taps say about how you want questions written goes to the
   steps that write them (see "How you answered before shapes the questions" in
   [review.md](review.md)).
4. **Dedup.** Each screened question is matched to earlier questions about the target, by
   fingerprint (`chk:<check id>` for pack checks) or by word overlap of the question and its
   hypothesis (no model involved). Then (`memory/reopen.py`):
   - earlier one still open or deferred: **carried** (fresh numbers, not asked again);
   - answered, same version of the target: **never asked again**;
   - answered, target changed: **reopened only if material**. A pack check's reopen
     thresholds decide when both reviews established its facts (compared with the facts
     at the time you answered, so slow drift adds up); otherwise only if what it rests on
     changed and the concern got worse in a way verified evidence shows (newly backed by
     verified evidence, or a higher severity that verified evidence backs);
   - dismissed: reopened only if critical and evidence-backed;
   - needs work: its open follow-up is carried;
   - **a new trade on the same stock** (scheduled reviews name what they are about, such
     as `trade:<id>`, and the stock's target is reused): a pack check's question is asked
     again only if the check's answer changed, that is, a number its finding or question
     shows moved (by more than about half a percent), even when the move stays inside the
     reopen threshold. The same answer is carried or dropped as above. A question you
     dismissed stays dismissed for later trades, and a question asking you for a missing
     fact is not asked again per trade. Reviews of the same trade follow the rules above.

Two questions from different pack checks never match; otherwise the same words always
do. If two new questions resemble the same earlier one, the closer one is matched and the
other is asked. A reopened question counts against the review's attention budget like a
new one; one the budget holds stays resolved and is weighed again next review. A review's
question list (`list_questions` with a review id) includes what it carried and reopened.

Each reopen is recorded on the question (`reopens`: when, from which status, why, which
review). The review lists `carried_question_ids` and `reopened_question_ids`, and its
transparency log (`review-logs/<review id>.json`) has a `memory` section with every
decision.

## Problems

When something goes wrong, log it. QuestionMe suggests earlier questions that may have
named it; you decide.

```
questionme problem log "Fills came in far below the model price" --target tgt_... --when 2026-12-01
questionme problem link prb_... qst_...      # this question named it first
questionme problem link prb_... --none       # nothing named it
questionme problem accept prb_...            # accept the link Claude proposed
questionme problem list
questionme stats                             # caught before, lead time, time to act, hit rate, burden
```

From Claude, the `log_problem` MCP tool records the problem and can propose a link; it
counts once you accept it. `list_problems` lists them. A question asked after the problem
surfaced cannot be linked: it did not come first.
