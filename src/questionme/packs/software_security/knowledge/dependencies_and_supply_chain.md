# Dependencies and the supply chain

Paraphrased notes. Each bullet cites its source.

- Using components with known vulnerabilities is a standing top risk; dependencies should be inventoried and checked against vulnerability databases continuously, not once. [@owasp-top10-2021] [@nist-sp-800-218]
- Vulnerability databases such as OSV map advisories to exact package versions, so a scan needs the exact resolved versions, not ranges. [@osv-schema]
- Attacks on open-source supply chains include typosquatting, compromised maintainer accounts and malicious new versions; unpinned dependencies pull in whatever is newest at install time. [@ladisa-et-al-2023]
- Pinning exact versions with hashes makes installs repeatable and refuses tampered files. [@pip-secure-installs] [@nist-sp-800-218]
