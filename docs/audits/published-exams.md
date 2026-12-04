# Audit: published exam results (2026-12-04)

MiniMe asked for exam results to be published per model, so most people never take the
exams ("435 questions would take me like 12 hours"), and then for two audits before
shipping, "making sure the questions are answered properly too". This log covers both
rounds on PR #116. The exams are answered by the model, not by the user; "answered
properly" is read here as: every exam answer is graded right, a right answer written another
way is not marked wrong, and a published result can be re-graded by anyone.

Only the mock model and fake servers were used; no keys. Exam fingerprints were checked
before and after against QuestionMe 0.2.0: all 31 are unchanged, so runs taken on 0.2.0
still count on the user's own machine.

## Round 1

### Grading, every exam

A script (`exam.generate`, `grade_answer`, `regrade`) went over all 31 built-in exams with
12 seeds each: 372 runs, 5,220 questions, 14,638 answer fields (9,618 numbers, 2,163
true/false, 1,515 single choices, 1,342 multiple picks).

- Every answer key grades as right, also after a JSON round trip (what the store and a
  published file do).
- 32,275 other ways of writing a right answer were all accepted: a number as text, an
  integer for a whole-number float, a choice in another letter case or with spaces around
  it, `true`/`yes` for a flag, picks in another order or case.
- Every wrong answer (a number well outside its tolerance, the other flag, another option,
  a pick missing or added) was refused.
- Every run rebuilt from its seed re-graded to exactly what it recorded, and the same seed
  always gives the same prompts and keys.

Nothing to fix.

### Code review

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | Important | Learning proposals stayed blocked on published passes: the note said to run `questionme exams run`, which skips topics that are on. | Round 2 settled it (below, #2). |
| 2 | Important | `exams publish` labelled every stored run with today's server, so runs taken on a local server could be signed as a hosted one's. | Runs record their server (`ExamResult.endpoint`); only runs through the server in settings are published, and a file whose runs name another server is refused. |
| 3 | Important | A `base_url` with a port out of range crashed reviews, `questionme exams` and the doctor. | `endpoint_for` returns no server for it. |
| 4 | Important | Tailscale/CGNAT addresses and `.lan`, `.home.arpa`, `.ts.net` names counted as public. | Any IP that is not public, and the common private-network name endings, count as local. |
| 5 | Minor | The doctor's "your model took N exams" counted published runs. | It counts your own. |
| 6 | Minor | Published runs on an earlier exam showed as "runs on an earlier exam version not counted", for runs the user never took. | Left out of that count. |
| 7 | Minor | A field docstring in `ReplaySetup` had moved. | Moved back. |
| 8 | Minor | `exams verify` called runs on a topic with no built-in exam "earlier version" and passed. | Named, and the file fails. |
| 9 | Minor | A file with a lone surrogate crashed `exams verify --any-signer`. | Refused as a bad file. |
| 10 | Minor | Setup credited published runs when your own had switched every topic on. | Only said when published runs spare exams you would otherwise take. |

## Round 2

### End to end, every exam, replies like a real model's

A full run of all 31 exams (435 questions) through the real runner, with a fake provider
whose replies take the shapes real models give: structured JSON (55%), a fenced JSON block
(13%), prose then JSON with numbers as text (8%), a reply cut off at the token limit and
asked again (4%), wrong answers (12%) and replies with no JSON at all (8%). Twice, with two
seeds. Each run was stored, published, signed, read back and re-graded from the store.

- Every one of the 870 answers was graded as its reply deserved; every reply with no JSON
  kept its text for review.
- Every answer re-graded from its seed to the same result.
- The topics the published file switches on equal the maintainer's own standing (22 and
  20 of 31 in the two runs). A full file is about 120 KB.

Nothing to fix.

### Code review

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | Important | A run already paid for could fail to be recorded: an answer's item id had a 200-character limit, which a very large `--seed` passes. | No limits on what the runner records. |
| 2 | Important | Round 1's fix for learning proposals let an old published run stand in for a recent one, which loosened the 30-day rule. | The rule is as strict as before; the blocked note now names `questionme exams run <pack ids>`, which takes those exams even when their topics are on. |
| 3 | Pre-existing | `apply_approved` read the default settings for any data folder. | Reads the settings for its own folder. |
| 4 | Minor | `:443`/`:80` written out made the same server look different; a query string made two servers look the same. | Default ports are dropped; a server named with a query is never matched or published. |
| 5 | Minor | Applied proposals may name published run ids, which are not in the store. | Kept on purpose (they name the shipped file's runs) and documented. |
| 6 | Minor | `exams publish` blamed "the offline mock" for a missing server address, on stdout. | Its own message, on stderr. |
| 7 | Minor | A damaged signing key in the keychain gave a traceback. | A clear error that says how to replace it. |
| 8 | Minor | `pr-check export-exams` would write the new fields, which a PR check on an older QuestionMe refuses. | Left out of the export (the gate needs neither). |

CI's gitleaks flagged a test parameter named `key` typed `Ed25519PrivateKey` as a possible
secret (no key material is in the repo; keys are made at runtime). The parameters were
renamed and the branch squashed.

## Still to come

No published file ships yet. The first comes from a real run that keeps its answers:
runs from QuestionMe 0.2.0 and earlier kept none, so they cannot be published (they still
count on the machine that took them). Before it ships, its answers get the same
re-grading, and each wrong answer is read to check the grading was fair.
