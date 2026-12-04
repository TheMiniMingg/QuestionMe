# Model risk management

Paraphrased notes. Each bullet cites its source.

- Model risk is the potential for adverse consequences from decisions based on model output. It comes from two places: a model with errors, and a correct model used wrongly or beyond its intended purpose; both need managing. [@sr-26-2] [@pra-ss1-23]
- Sound practice keeps an inventory of models with enough information to understand their risks (purpose, assumptions, limits), validates each independently, generally before first use, and revalidates on a schedule and after material changes. [@sr-26-2] [@pra-ss1-23]
- Validation covers conceptual soundness, ongoing monitoring and outcomes analysis (comparing what the model predicted with what happened, for example by back-testing), and can include comparison with challenger models. [@sr-26-2] [@pra-ss1-23]
- Adjustments and overrides of model output should be tracked and reviewed; recurring adjustments for the same limitation point to a flawed model, and scoring overrides against outcomes is the only way to see whether the model or the person was right. [@pra-ss1-23] [@sr-26-2]
- People who accept an algorithm at first tend to drop it faster than a human adviser after seeing it err, even when it is the better forecaster, so override habits need data rather than impressions. [@dietvorst-simmons-massey-2015] [@prahl-van-swol-2017] [@logg-minson-moore-2019]
