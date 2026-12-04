# Versions, drift and sampling variability

Paraphrased notes. Each bullet cites its source.

- The behaviour of a model behind the same name can change substantially within months; one study found large swings in accuracy and formatting between two dated versions of the same named service, and another measured a drop between releases a few weeks apart. [@chen-zaharia-zou-2024] [@aiyappa-et-al-2023]
- Providers publish fixed model identifiers and, for some models, aliases that move to a newer version when one is released; production use should pin and record a fixed identifier. Small behaviour changes can still come from the provider's serving infrastructure under the same identifier. [@anthropic-models-overview] [@google-gemini-models]
- Sampled outputs vary from run to run; on the reasoning benchmarks tested, sampling several reasoning paths and taking the most consistent answer was more accurate than one sample, and disagreement between samples is itself a sign of an unsettled or hallucinated answer. [@wang-et-al-2023-self-consistency] [@manakul-liusie-gales-2023]
- Confidence that a model states in words tends to be overconfident and must be calibrated against outcomes before it is read as a probability. [@xiong-et-al-2024] [@groot-valdenegro-toro-2024]
