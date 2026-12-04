# Dependencies and the supply chain

Paraphrased notes. Each bullet cites its source.

- Software supply chain failures, which include using components with known vulnerabilities, are a top risk (A03:2025); dependencies should be inventoried and checked against vulnerability databases (CVE, NVD, OSV) continuously, not once. [@owasp-top10-2025] [@nist-sp-800-218]
- Vulnerability databases such as OSV and the GitHub Advisory Database list the range of versions each advisory affects and the first fixed version, so a scan needs the exact resolved versions to test against them, not the ranges a manifest allows; audit tools resolve the full dependency tree first. [@osv-schema] [@github-advisory-database] [@pip-audit]
- Attacks on open-source supply chains include typosquatting, taking over maintainer accounts (for example through an expired e-mail domain) and malicious new versions of popular packages; version pinning, kept current by automated updates, is among the safeguards. [@ladisa-et-al-2023] [@npm-threats-and-mitigations] [@ossf-scorecard-checks] [@zahan-et-al-2022]
- Pinning exact versions with hashes makes installs repeatable and refuses tampered files. [@pip-secure-installs] [@nist-sp-800-218]
