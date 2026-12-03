# Evaluating models honestly

Paraphrased notes. Each bullet cites its source.

- Benchmark items that appeared in a model's training data inflate its score (contamination); contamination has to be measured per benchmark and per model. [@sainz-et-al-2023]
- A model used as a judge shows position bias, verbosity bias and a preference for its own answers; its agreement with people must be measured before its scores are trusted. [@zheng-et-al-2023-judge]
- Measurement of AI systems should be planned, repeated over the system's life, and done on data that reflects how it is used. [@nist-ai-100-1]
- When a measure becomes the target of optimisation it stops measuring what it did (Goodhart's law); a system tuned on its own score drifts toward what the score rewards. [@manheim-garrabrant-2018]
- Models trained on their own generated output lose the tails of the original distribution and degrade over generations (model collapse). [@shumailov-et-al-2024]
