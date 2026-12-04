# Evaluating models honestly

Paraphrased notes. Each bullet cites its source.

- Benchmark items that appeared in a model's training data can inflate its score (contamination); contamination has to be measured per benchmark and per model. [@sainz-et-al-2023] [@magar-schwartz-2022]
- A model used as a judge shows position bias, verbosity bias and a preference for its own answers; its agreement with people must be measured before its scores are trusted. [@zheng-et-al-2023-judge] [@wang-et-al-2024-fair-evaluators] [@panickssery-bowman-feng-2024]
- Measurement of AI systems should be planned, repeated over the system's life, and done on data that reflects how it is used; the EU AI Act requires this lifecycle testing for high-risk systems. [@nist-ai-100-1] [@eu-ai-act-article-9]
- When a measure becomes the target of heavy optimisation it tends to stop measuring what it did (Goodhart's law); optimising a learned reward model too hard lowers true performance, and a system tuned on its own score drifts toward what the score rewards. [@manheim-garrabrant-2018] [@gao-schulman-hilton-2023]
- Models trained over generations on their own generated output, with real data replaced rather than kept, lose the tails of the original distribution and degrade (model collapse); keeping the real data alongside the synthetic data avoids it in the settings studied. [@shumailov-et-al-2024] [@alemohammad-et-al-2024] [@gerstgrasser-et-al-2024]
- Language models tuned on human feedback tend to agree with a view the user states, even when it is wrong (sycophancy): five leading assistants showed it, and in one model family both scaling and instruction tuning increased it. A model asked to review an idea while the prompt states its author's view is likely to lean toward agreeing, so the review prompt should leave the author's position out, or the review should be re-run with it reversed. [@sharma-et-al-2023] [@wei-et-al-2023-sycophancy]
