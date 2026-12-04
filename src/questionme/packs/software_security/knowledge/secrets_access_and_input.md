# Secrets, access and untrusted input

Paraphrased notes. Each bullet cites its source.

- Secrets committed to public repositories are common and become searchable within seconds of being pushed (one study measured a median of about 20 seconds), and deleting the file does not remove them from history; a leaked key must be revoked or rotated first. [@meli-mcniece-reaves-2019] [@github-removing-sensitive-data]
- Least privilege: every program and credential should have only the access its job needs, so a leak or bug can do only limited damage. [@saltzer-schroeder-1975] [@nist-sp-800-218]
- Injection happens when untrusted input reaches an interpreter (SQL, shell, template, eval) as code rather than as data (A05:2025); the fix is a safe API with parameterised calls and allow-lists, with hand escaping only as a last resort. [@owasp-top10-2025] [@cwe-89]
- Loading a pickle runs code chosen by whoever wrote the file, so pickles from untrusted sources must never be loaded (deserialisation of untrusted data, CWE-502). [@python-pickle-docs] [@cwe-502]
- Branch protection can require passing status checks and reviews before a merge; without it, untested code can reach the main branch, and by default the rules do not bind admins unless set to. [@github-protected-branches] [@nist-sp-800-218]
