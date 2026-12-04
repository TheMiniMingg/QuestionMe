# Cost and expiry

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- Cloud costs are usage-based, so the teams that run a workload should own its cost: forecast it, track it against a budget, and review actual spend against the forecast as usage grows. [@finops-framework] [@aws-wa-cost-budgets]
- Public TLS certificate lifetimes are shrinking: Let's Encrypt moves its default from 90 days to 64 days on 10 February 2027 and to 45 days on 16 February 2028 and recommends renewing about two-thirds of the way through, and CA/Browser Forum rules cap all public certificates at 47 days by March 2029, so renewal has to be automated. [@letsencrypt-lifetimes-2025] [@cabf-ballot-sc-081]
