# Documentation that matches the code

Paraphrased notes. Each bullet cites its source.

- Incomplete or outdated documentation is widely reported (93% of respondents in GitHub's 2017 open source survey), and docs that are wrong actively mislead, because people act on them: a comment that disagrees with the code can lead callers to put faults into their own code. [@github-open-source-survey-2017] [@tan-et-al-2012-tcomment]
- Claims in docs about behaviour (defaults, units, schedules, thresholds) can be checked against the code and tests, for example by running documented examples as tests; each mismatch is either a code bug or a doc bug. [@python-doctest-docs] [@tan-et-al-2012-tcomment]
