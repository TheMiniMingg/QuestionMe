# Dependencies and the supply chain

Paraphrased notes. Each bullet cites its source.

- Software supply chain failures, which include using components with known vulnerabilities, are a top risk (A03:2025); dependencies should be inventoried and checked against vulnerability databases (CVE, NVD, OSV) continuously, not once. [@owasp-top10-2025] [@nist-sp-800-218]
- Vulnerability databases such as OSV list the affected version ranges and versions for each advisory, so a scan needs the exact resolved versions to test against them, not the ranges a manifest allows. [@osv-schema]
- Attacks on open-source supply chains include typosquatting, compromised maintainer accounts and malicious new versions, and version pinning is among the safeguards. [@ladisa-et-al-2023]
- Pinning exact versions with hashes makes installs repeatable and refuses tampered files. [@pip-secure-installs] [@nist-sp-800-218]
