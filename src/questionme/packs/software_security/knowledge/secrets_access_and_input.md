# Secrets, access and untrusted input

Paraphrased notes. Each bullet cites its source.

- Secrets committed to public repositories are common and can be discovered within seconds of being pushed (a study measured a median of about 20 seconds), and deleting the file does not remove them from history; a leaked key must be rotated. [@meli-mcniece-reaves-2019]
- Least privilege: every program and credential should have only the access its job needs, so a leak or bug can do only limited damage. [@saltzer-schroeder-1975] [@nist-sp-800-218]
- Injection happens when untrusted input reaches an interpreter (SQL, shell, template, eval) as code rather than as data; the fix is parameterised calls and allow-lists, not escaping by hand. [@owasp-top10-2021]
- Loading a pickle runs code chosen by whoever wrote the file, so pickles from untrusted sources must never be loaded. [@python-pickle-docs]
- Branch protection can require passing status checks and reviews before a merge; without it, untested code can reach the main branch. [@github-protected-branches] [@nist-sp-800-218]
