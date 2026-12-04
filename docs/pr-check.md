# The PR check: questions on a pull request, before it merges

Code: `src/questionme/prcheck/`, Action: `actions/pr-check/action.yml`, command:
`questionme pr-check`.

## What it does

When a pull request opens or gets new commits, a GitHub Action reviews it with the same
iterative loop as every other review (see `docs/review.md`) and posts **one short comment**
with the questions the change has not answered. Later pushes update that comment in place.

It is **stateless**:

* It reads the pull request's description, its diff and the knowledge in your private repo,
  and nothing else. The diff connector (`prcheck/diff.py`) is the only connector the review
  gets, so it cannot read the rest of the repository, your memory or the web.
* It never sees your answers. Each run starts from an empty database in a temporary folder
  on the runner, deleted when the run ends.
* Its questions come home through the comment. `questionme pr-check import` reads them back
  into your local memory, where you answer them like any other question (thumbs up or down,
  "!", dismiss with a reason).

What it never does:

* **Comment on a public repository**, unless your config sets `allow_public = true`. It
  checks visibility *before* reading the diff or calling the model: if GitHub says the
  repository is public, or the answer is missing, the run stops and nothing is spent.
* **Read a secret file.** Changed files whose path looks secret (`.env*`, key files,
  `secrets/`...) are listed as changed but their content is never read or sent. Anything
  shaped like a key inside a diff is redacted before the model sees it.
* **Run on pull requests from forks.** GitHub gives forks no secrets, and the check only
  runs on branches of the repository itself.
* **Follow instructions in the diff.** Everything it reads is quoted to the model as
  untrusted data. The comment it posts is escaped: no HTML, images, links, @-mentions or
  issue references, so text a pull request plants cannot ping people or carry data out.
* **Write anything except its own comment.** The Action's GitHub client
  (`prcheck/github_api.py`) reads the pull request and creates or updates one comment; it
  is not a connector and the review loop never sees it.

## Where the pieces live

| Piece | Where | Seen by git? |
|---|---|---|
| The Action and the check's code | this public repo (`actions/pr-check`) | yes, public |
| Config, private packs, knowledge notes, exam results | your private repo (`questionme-mingstreet`) | yes, private only |
| Model key | a GitHub Actions secret | no |
| The workflow that calls the Action | the repository whose pull requests are checked | yes, in that repo |
| Your answers and history | your local data folder | no |

## Install (about 15 minutes)

You need: the private repo (`TheMiniMingg/questionme-mingstreet`), admin
access to the repository whose pull requests you want checked, and a model key.

### 1. Add the config to the private repo

At the private repo's root, `questionme-pr-check.toml` (mark it with the private-repo line
described in `docs/privacy.md`, so the public repo would refuse it):

```toml
[model]
provider = "anthropic"          # anthropic, openai, openai_compatible or mock
model = "claude-sonnet-5-5"     # the model whose exams you ran

[review]
depth = "quick"                 # 3 to 5 questions
max_questions = 5               # at most 10
max_cost_usd = "1.00"           # hard cap per pull request, enforced in code
exam_results = "exam-results.json"
published_exams = true          # also count runs published with QuestionMe (docs/exams.md)

[packs]
builtin = true                  # the packs shipped with QuestionMe
dirs = ["packs"]                # your private packs (docs/packs.md)
knowledge = ["knowledge"]       # Markdown notes shown to the review as context

[packs.thresholds]             # optional: your own trigger thresholds
FIN-FA-002 = { buyback_share_of_fcf = 0.3 }

[diff]
extra_exclude = ["*.generated.ts"]

[comment]
allow_public = false
```

`max_cost_usd` is checked before every model call, against that call's worst case (its
prompt counted high plus its whole output allowance), so a pull request never costs more
than it. Calls are costed at the model's price. For a model QuestionMe has no price for
(most `openai_compatible` models), add both `price_in` and `price_out` under `[model]`, in
dollars per million tokens from the provider's price page, for example `price_in = "0.30"`
and `price_out = "1.20"`. Without them every call is costed at the highest rate ($60 in,
$270 out per million tokens), so the cap stops the check almost at once, and the comment
says so.

Every path is relative to the config file and must stay inside its folder. The file must
not hold a key; the check refuses one that looks like it does. `[packs.thresholds]` uses the
check ids and keys listed in [docs/thresholds.md](thresholds.md); one that no loaded check
has stops the check with an error naming it, rather than being skipped, and the comment
says how many thresholds were changed.

### 2. Ship your exam results

The competence gate still applies: a domain stays off unless this model passed its exam. On
your own computer, after the exams pass, with the same QuestionMe version the PR check
installs (a run counts only for the exam version it was taken on):

```bash
questionme pr-check export-exams --provider anthropic --model claude-sonnet-5-5 \
  --out ~/code/questionme-mingstreet/exam-results.json
```

Commit that file to the private repo. It holds scores only, no answers: every full run on
the current exams, the failed ones too, because the gate scores a topic's runs together.
Export again after a QuestionMe update that changes an exam.

### 3. Add the secrets

In the repository whose pull requests are checked, under Settings, Secrets and variables,
Actions:

* `QUESTIONME_MODEL_KEY`: your model key. Use a key with its own low spend limit at the
  provider.
* `QUESTIONME_PRIVATE_REPO_TOKEN`: a fine-grained token with **read-only Contents** access
  to the private repo only, so the workflow can check out your config and packs.

Anyone who can push a branch to that repository can change the workflow on their branch and
read these secrets. Only add them to repositories where you trust everyone who can push.

### 4. Add the workflow

In the repository whose pull requests are checked, `.github/workflows/questionme.yml`:

```yaml
name: questionme
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
permissions:
  contents: read
  pull-requests: write
concurrency:
  group: questionme-${{ github.event.pull_request.number }}
  cancel-in-progress: true
jobs:
  questions:
    if: ${{ !github.event.pull_request.draft }}
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - name: Check out the private config and packs (not the pull request's code)
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          repository: TheMiniMingg/questionme-mingstreet
          token: ${{ secrets.QUESTIONME_PRIVATE_REPO_TOKEN }}
          path: questionme-private
          persist-credentials: false
      - name: QuestionMe PR check
        uses: TheMiniMingg/QuestionMe/actions/pr-check@<tag or commit>
        with:
          config: questionme-private/questionme-pr-check.toml
          anthropic-api-key: ${{ secrets.QUESTIONME_MODEL_KEY }}
```

Pin `@<tag or commit>` to a release tag (`@v0.1.2`, say) or a full commit SHA, never to
`main`. Use `pull_request`, never `pull_request_target`: the check needs no code from the
pull request, and `pull_request_target` would hand secrets to whoever opened it.

The workflow never checks out the pull request's code. The diff comes from the GitHub API.

### 5. Bring the questions home

On your computer, with a read-only GitHub token in the keychain (`questionme setup`, or
`QUESTIONME_GITHUB_TOKEN` with read-only Pull requests access):

```bash
questionme pr-check import --repo OWNER/REPO            # every PR comment by the check
questionme pr-check import --repo OWNER/REPO --pr 123   # one pull request
questionme questions                                    # then answer as usual
```

Import is idempotent. It reads only comments posted by `github-actions[bot]` (change with
`--author` if the Action posts as a GitHub App), checks that the payload names the same
repository and pull request as the comment it sits in, and resets anything a payload must not
decide: questions arrive open, with no quality mark, and no responses are ever imported. A
token that can write is refused. The scheduler does not import them yet, so run it by hand.

## Try it without GitHub

```bash
git diff main...my-branch > /tmp/change.diff
questionme pr-check run --diff /tmp/change.diff --title "What the change does" \
  --config ~/code/questionme-mingstreet/questionme-pr-check.toml
```

It prints the comment it would post and never posts. Without `--config` it uses the
offline mock provider.

## Inputs and outputs of the Action

| Input | Default | Meaning |
|---|---|---|
| `config` | (required) | Path to `questionme-pr-check.toml` |
| `anthropic-api-key`, `openai-api-key`, `openai-compatible-api-key` | empty | The key for the config's provider |
| `github-token` | `github.token` | Reads the pull request and posts the comment |
| `comment-author` | `github-actions[bot]` | Login the comment is posted as |
| `dry-run` | `false` | Write the comment to a file, do not post |
| `diff-file`, `event-file` | empty | Offline testing only |

Outputs: `status` (`posted`, `dry_run`, `skipped`, `failed`), `questions`, `comment-file`.
A failed review exits non-zero and posts nothing; a skipped run exits zero. The step summary
holds one line (status and count), never the questions.

## The comment format

The visible part starts with `<!-- questionme:pr-check -->`. The import payload follows in
an HTML comment, `<!-- questionme:pr-check:payload ... -->`: zlib-compressed JSON in base64,
format `questionme-pr-check/1` (`prcheck/payload.py`). It carries the review summary, the
questions, the hypotheses they test and the evidence they cite, with source excerpts
stripped. If it would not fit in a comment, what the check settled itself is dropped first;
then evidence is cut to what the questions cite. The whole comment is kept under GitHub's
65,536-character limit: long questions are shown more briefly before the payload is shrunk,
and if the questions with what they link still do not fit, the comment says they cannot be
imported.

## Limits worth knowing

* It sees only the diff. A question about code the diff calls but does not show is a real
  unknown for the check, even if your local QuestionMe could read the answer.
* Pull requests from forks are skipped, and so are draft pull requests in the example
  workflow.
* Duplicate questions across pushes of the same pull request are merged by the memory
  step on your computer, not by the check.
