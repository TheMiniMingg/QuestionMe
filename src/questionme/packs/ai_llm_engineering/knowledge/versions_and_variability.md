# Versions, drift and sampling variability

Paraphrased notes. Each bullet cites its source.

- The behaviour of a model behind the same name can change substantially within months; one study found large swings in accuracy and formatting between two dated versions of the same named service. [@chen-zaharia-zou-2024]
- Providers publish fixed model identifiers and, for some models, aliases that move to a newer snapshot when one is released; production use should pin a fixed identifier so behaviour does not change unannounced. [@anthropic-models-overview]
- Sampled outputs vary from run to run; sampling several reasoning paths and taking the most consistent answer is more accurate than one sample, and the disagreement rate is itself a measure of how settled an answer is. [@wang-et-al-2023-self-consistency]
- Confidence that a model states in words tends to be overconfident and must be calibrated against outcomes before it is read as a probability. [@xiong-et-al-2024]
