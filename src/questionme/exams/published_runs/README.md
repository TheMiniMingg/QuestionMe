# Published exam runs

Each `.json` file here holds one model's exam runs, signed by a maintainer, so people using
that model need no exams of their own. QuestionMe counts a run here only when its signature
checks against a key in `TRUSTED_SIGNERS` (`src/questionme/exams/published.py`) and its
provider, model, server and exam version match the user's exactly. Every run carries the
model's answer to every item, so `questionme exams verify` can re-grade it from its seed.

How to add one: `docs/exams.md`, "Published exam results".
