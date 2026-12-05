# Shipped exam results

These pages show every question in the signed exam results that ship with QuestionMe
(`src/questionme/exams/published_runs/`): the question as asked, the answer key, the band
each number was graded with, the model's answer and whether it was right. They were written
by `questionme exams publish` from the same runs as the signed files, on QuestionMe 0.4.0,
through Anthropic's API.

| Model | Right | Topics switched on |
|---|---|---|
| [Claude Opus 5.5](anthropic--claude-opus-5-5/index.md) | 428/435 | 31 of 31 |
| [Claude Sonnet 5.5](anthropic--claude-sonnet-5-5/index.md) | 425/435 | 30 of 31 (not sector and industry) |
| [Claude Haiku 5.5](anthropic--claude-haiku-5-5/index.md) | 414/435 | 31 of 31 |

`questionme exams verify` re-grades every answer from each run's seed. How results are
published and kept current: [docs/exams.md](../exams.md#published-exam-results).
