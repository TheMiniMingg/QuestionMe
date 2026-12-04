# Audit: does QuestionMe understand before it asks (2026-12-04)

One of six parallel audit threads MiniMe asked for once the Chinese work was done, five
rounds each. This one checks that QuestionMe understands the data, the logic and the topic
before it puts a question to the user: the review loop, fact extraction, the calculation
registry, connectors (fresh data, not stale), the knowledge packs and their exams, and the
rule that it never asks what it could answer itself. Only the mock model and scripted
providers were used, and Mingstreet only through its recorded, point-in-time replay
(private repo); no live keys.

The yardstick is the user's success test (a question surfaces the problem before the user
hits it, and is quick to act on) and MiniMe's rules for a good question: name the models,
trades and numbers, say what it could cause, ask data problems early, value intent
questions.

## Round 1: what a full review actually sees

Baseline: main at `d9fffc6`. A full replay of eval case MS-EVAL-010 (the downside engine's
JPM put on 2026-11-23, as of 2026-11-24) was run with a person standing in for the model at
every step (73 model calls: frame, select checks, hypothesize, investigate, evaluate,
extract facts, ask, self-answer, sharpen), so every prompt could be read as the model sees
it. The review finished with 5 specific questions, but it understood less than it read.
Severity is the impact on a user before the fix.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **Wide records were cut, not summarised.** Evidence keeps 1,500 characters of a read, cut in the middle of the JSON. In MS-EVAL-010 the trade's own expected gain (`ev` -0.9%, `evUsd` -13) and the reason "bounces come fast" sat after the cut, so the evaluator never saw them. The review's most important concern (the engine bought a trade its own model scored negative) stayed unresolved and was asked as "*if* the expected-gain block was negative, why did it buy?" instead of showing -0.9% and -$13. The planner had no way to ask for a part of a record. | A record too wide for its window is folded deepest first, each fold naming what it hides (`{12 keys: ev, evUsd, pop, ...}`, `[40 items]`), and the smallest folds reopened while room is left. The planner sees a key outline of every read (`data.items[*].eg.evUsd`) and can fetch with up to 6 focus paths; the evidence then keeps exactly those parts (up to 3,000 characters) and names a path that is not there. |
| 2 | High | **Calculations ran on typed numbers.** To run a tested calculation on a price series, the planner had to type the series from an excerpt it saw cut. Tested code on hand-typed or truncated input is not "code computes every number". | A calculation input may be a data reference, `{"from": <read or evidence id>, "path": "data.results.bars[*].c", "as": "returns"}`. Code reads the values from the full fetched item (or an earlier calculation's result), can turn prices into values, returns, log returns or differences, and notes what it read in the evidence. A reference to something not read yet is refused ("fetch it first"). The prompt says never to type a series or a value not seen in the evidence. |
| 3 | High | **Count facts could almost never be established.** Of the 549 pack facts the model reads from evidence, about 170 are counts of things in the target (alternatives considered, stages that check their inputs, places with no schema validation, key assumptions with a source). A model-read number had to appear in its quote, and sources rarely write such counts down, so those facts stayed unknown, their checks could not fire, and the domain could look clear when it was not. | A count may list what it counts: every item must be quoted from the evidence, and the value is the number of distinct items. A count of zero, like a yes or no, rests on a quote of what was looked at. Any other number must still be in its quote. |
| 4 | Medium | **Numbers in compact JSON were not numbers.** In `{"ev":-0.9,"evUsd":-13,"pop":0.44}` only 0.9 and 13 were found: the signs were lost and 0.44 was not read at all. A model quoting a negative or such a value from a JSON read had the fact refused, and a question showing it from a cited excerpt was dropped by the numbers gate. | Numbers right after a JSON key's colon are recognised. |
| 5 | High | **The review's own established problems were never asked.** A supported hypothesis became a finding only; only a triggered pack check also got its judgement question. So the better the review understood its target, the fewer of its biggest problems reached the user as a question: with finding 1 fixed, "the engine trades against its own expected gain" would become a finding and drop out of the questions. | A supported contradiction, failure mode, hidden assumption or blind spot at medium stake or more is a finding **and** gets one judgement question (intended or not, acceptable or not, what changes), with the finding listed first under what was checked; whether it is true is never asked. Low-stake ones, refuted ones and settled unknowns stay findings only. The ask prompt says so. |
| 6 | Low | **Evidence was repeated inside one prompt.** The same read was shown again for each hypothesis that cited it, crowding out other evidence in the evaluate, extract and ask steps. | Shown once per prompt; later mentions say "same content as shown above". Evidence windows are 3,000 characters for investigate, evaluate and extract facts, and 2,000 per question for ask and sharpen. |

Own audit of the fix: a record with hundreds of top-level fields (a filing's tags) was
still cut, since folding never touched the top level; it now shows the first fields that
fit and the names of the rest. Reopening folds re-measured the whole record for every
candidate (about a second for a large nested record); it now adds up each part's growth
(about a tenth of that).

`PROMPT_VERSION` is `w6.5`. Tests: `tests/review/test_understanding_audit_r1.py` (the
MS-EVAL-010 pattern end to end with a scripted model: a focused read settles the check, the
count is established from quoted items, the finding gets its judgement question) and two
loop tests for which supported problems are asked.

Left for later rounds: what the hypothesis step is shown of the packs (the first 40 checks
by load order, never the knowledge docs), the claim map in the investigate prompt, domain
names that are near misses, connector freshness, exams and the self-answer gate, and a
re-run of the eval cases end to end.

## Round 2: what each step is shown about the target and the topic

Baseline: round 1 (PR #90). Read every prompt of the MS-EVAL-010 replay for what the model
was shown about the target's design and the topic, rather than the data.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **The packs' knowledge never reached a review.** The 122 cited knowledge notes (about 215,000 characters) were used only to build exams. The steps that judge and ask about a concern never saw what the packs know about its topic, so, for example, a question about a put's chance of profit could not draw on the note that risk-neutral probabilities price claims but do not forecast real-world odds. | Judging and asking are shown up to 3 cited bullets on the concern's topic: a pack check's own notes, or, for the model's own concerns, its domains' notes sharing enough rare words with it (shown once per prompt; marked as general knowledge whose numbers may not be copied). |
| 2 | High | **A domain name written a little differently was dropped silently.** "probability" or "execution" matched no domain, so every check of that domain was never offered and the domain could not be inspected. | Exact names, known short names ("options", "execution", "risk") and words that fit exactly one domain are accepted; ambiguous names are dropped and logged. |
| 3 | Medium | **The known failure modes were the first 40 checks in load order.** With all packs on, core reasoning, derivatives, portfolio risk and own process filled the list; regimes, models and execution never appeared. | Each switched-on domain takes turns, most severe first; checks already proposed or judged not to apply are left out; the list says how many more there are. |
| 4 | Medium | **Planning and judging never saw the map of the target.** The framer's claims (what the target does and where it says so) reached only select-checks and hypothesize, so the planner re-read sources to find where a behaviour lives, and the evaluator judged evidence without the design it belongs to. | Up to 8 claims that share the most words with the concern, each with its source, in investigate and evaluate. |
| 5 | Medium | **Every planning call listed all 147 calculations with summaries** (about 27,000 characters, most unrelated), on top of 12 schemas: 29 investigate calls carried 1.3 million of the replay's 1.9 million prompt characters. The self-answer check did the same. | Schemas for 12 close matches (plus named and tried ones), summaries for the next 24, the rest by name grouped by module. A planning call's tool list went from about 39,000 to 19,000 characters. |
| 6 | Low | **Checks already picked were offered again.** A check the model picked but the per-iteration cap cut was put back to select-checks next iteration: one more call (11,000 characters in the replay), and a second answer could drop it. | Picked checks wait for a place without asking again. |

Own audit of the fix: the first version of finding 1 matched notes by any two shared
words, and for the replay's engine-specific concerns it picked notes on sunk costs,
Goodhart's law and regression to the mean. Notes now need at least three shared words
whose rarity across all notes adds up (a fixed threshold set from the replay: notes on the
concern's own topic scored 18 to 26, loose matches 9 to 13), so a concern with no topical
note gets none. The common-word list used to match concerns to calculations, claims and
notes grew from 23 to about 80 words.

`PROMPT_VERSION` is `w6.6`. Tests: `tests/review/test_understanding_audit_r2.py`.

## Round 3: fresh data, not stale

Baseline: round 2. Checked how each read is dated, what the model is told about it, and
whether anything reuses old reads. Nothing caches a read across reviews or within one
(every fetch goes to the source); evidence carried into a resumed review is dropped when
its source changed (`memory/staleness.py`); the Mingstreet read plan always includes the
data-health read.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **No step could tell how old its data was.** Evidence showed `data_as_of` but never the present, and a model cannot know today's date: in the replay, fear-and-greed history saved 220 hours before the trade read like that day's. No prompt said that old data describes its own moment. | Each reading shows `age_when_read` (worked out by code from when it was read and what it says it is from). Hypothesize, investigate, evaluate and ask are told that data describes its own moment, not the present, and that data older than the decision needed is a problem to test or ask about. |
| 2 | Medium | **A replay dated every read on the day it ran,** so a past read's age could not be worked out (the replayed review would see data nine days younger than "now", or ten days old). | A replayed read is dated at the replayed moment. |
| 3 | Medium | **A source's own staleness warning could be folded away.** When a wide record had to be folded to its top level, `warnings: ["STALE_SOURCE: saved 220 hours ago."]` became `[1 items]`. | `as_of`, `warnings`, `limitations` and `errors` at a record's top level are never folded, and come first when fields have to be left out. |

`PROMPT_VERSION` is `w6.7`. Tests: `tests/review/test_understanding_audit_r3.py`.

## Round 4: never ask what it can answer itself

Baseline: round 3. Followed every path by which a candidate question reaches the user: the
evaluator's "only the user can answer" reason, pack facts its tools should establish (sent
back by `tool_fact_gaps`, now including counts, round 1), the self-answer check, and the
clarifying question at the start. Exams were read for what they test (generated items with
answer keys computed by tested code, on both calculations and reasoning); the earlier
focused audits cover their design, and nothing new was found there.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **The self-answer check judged blind.** It saw the question, its hypothesis, what was checked and the tool list, but not the evidence the question rests on nor what the review had read. It could not tell a question whose answer sits in a read the review already holds (in the replay, "was the expected gain negative at entry?" when the record held `ev` -0.9%) from one only the user can answer, and could not name which read to look at again. | It sees the cited evidence (up to 2,000 characters each) and the outline of every read, and is told to answer "tools can" when the evidence already answers the question (naming where) or when a read, a part of it not yet looked at, or a calculation on it would settle it. The plan goes back to investigation as before. |

`PROMPT_VERSION` is `w6.8`. Tests: `tests/review/test_understanding_audit_r4.py`.

## Round 5: a second replay, end to end

Baseline: round 4. Replayed the same engine trade (`MS-EVAL-010`, mock provider, every
model step answered by hand as a careful model would, as of the trade's moment) with
rounds 1 to 4 in place. The review ran 89 model steps and 45 tool calls and stopped at its
iteration cap. Of 18 candidate questions, 8 were kept, 6 held back by the attention budget
and 4 dropped by the numbers gate. Prompt sizes: the one ask call 87,825 characters,
proposing hypotheses about 38,000, planning about 30,000, the self-answer check about
18,600. What worked: focused reads, calculations on data references (`spread_stats`,
`scenario_grid`, `moments`), data ages, severity raised by the user's priorities, the
self-answer check seeing the evidence, background shown for pack checks.

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | **The numbers gate dropped questions that quoted the trade's own record.** A source's `"paths":2000` was read as a year and skipped, so "2,000 simulated paths" had no source (2 questions). Only the excerpt kept of a cited read counted, so the exit rule's -40, 50 and 20, in the same record but outside the parts kept, were refused (1 question). "In 2026," counted as a number because of its comma. | The numbers a source shows keep year-like values; a question's own years are still ignored, commas or not. The whole of each read a question cites counts, not only its excerpt. |
| 2 | High | **The ask and sharpen prompts contradicted the gate.** They allowed only calculation outputs as numbers, while the gate accepts values a cited read shows (round 1), so a model following them would write vaguer questions. Nothing said not to round: "0.426 means 43%" dropped a question. | Both prompts allow a value exactly as a cited read shows it and say never to round, convert or combine one. |
| 3 | High | **Proposing hypotheses saw 8 of the 20 it must not repeat.** The list was cut at 6,000 characters, while the prompt said the pack checks already proposed were "under existing hypotheses". | Every hypothesis is listed with its statement whole and its note clipped (dropped if even that does not fit), with the findings so far, in up to 24,000 characters. |
| 4 | High | **Six questions went back to investigation for nothing.** Their pack checks lacked tool facts, so the self-answer gate sent them back, although investigating them had just gathered nothing new. That cost twelve calls and a second ask of about 40,000 characters, and found nothing. | Missing tool facts send a question back only when its last look still gathered something; otherwise the model's self-answer check alone decides (it still sees the evidence and reads). |
| 5 | Medium | **The same evidence was read again for the same facts.** Each look that found nothing more asked the fact reader the same question of the same evidence (8 calls). | A check's facts are not asked again of unchanged evidence (recorded only once a call succeeds). |
| 6 | Medium | **Known failure modes listed checks already in hand.** Checks picked but waiting their turn (cut by the per-iteration cap) and checks that hold with no facts were offered to the model, which could propose them again. When all were left out it said "no pack checks for these domains". | Both are left out, and an empty list says every check for these domains is already proposed or judged not to apply. |
| 7 | Medium | **A fact quoted from compact JSON was refused for a stray quote mark.** A quote starting inside a key's quote marks (`pop.eg.fc":{...}`) or spaced like pretty JSON (`{"n": 0}`) was "not in the evidence". | Quotes and evidence are matched forgiving only quote marks around the quote, curly quotes, escaped quotes and spacing after a colon or comma; numbers are still read from the quote as written. |
| 8 | Medium | **Focused reads lost parts unseen.** A seventh focus path was dropped without a word, and a `[*]` path failed whole when one list item lacked the field. | Up to 8 paths are kept and the rest named as not kept (the planner is told the limit); under `[*]`, an item without the field shows `null` (calculation inputs stay strict). |
| 9 | Medium | **Background on the wrong topic.** A note on AM-settled index options was shown for a concern about a stock stop (six everyday words shared), weak runner-up notes stood beside strong ones, and a long note was cut through its citation. | A model concern's note must share enough rare words for both their lengths (`BACKGROUND_MIN_DENSITY`), a runner-up must score a third of the best, and a long note is cut at a sentence with its citation kept. |
| 10 | Medium | **The data a question may show was cut.** One record read six times listed its shape six times, and the list was cut at 6,000 characters before the other reads. | A read of the same data names the first instead of repeating its shape, and the list has 12,000 characters. |
| 11 | Low | Evidence summaries ended a purpose with two full stops; the stop reason "budget" did not say it also covers the iteration cap. | Fixed both. |

Not changed: the single ask call writes every question at once (87,825 characters here).
Splitting it would cost more calls than it saves now that the wasted second ask (finding 4)
is gone; its size is recorded here for a later cost pass. `PROMPT_VERSION` is `w6.9`. Tests:
`tests/review/test_understanding_audit_r5.py`.
