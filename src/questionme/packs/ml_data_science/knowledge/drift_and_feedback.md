# Drift, skew and feedback

Paraphrased notes. Each bullet cites its source.

- The relation between inputs and the target changes over time (concept drift), and input distributions shift too; deployed models need monitoring and a plan for retraining. [@gama-et-al-2014] [@breck-et-al-2017]
- Features computed by different code or from different sources in training and in production diverge (training-serving skew); the same code path, or training on the feature values logged at serving time, prevents it, and a check comparing training and serving data catches it. [@breck-et-al-2017] [@breck-et-al-2019] [@uber-feature-consistency-2026] [@tfdv-guide]
- When a model's decisions determine which outcomes get observed (only picked items are tracked), training on those outcomes learns from a biased sample; randomised exploration gives unbiased data. [@bottou-et-al-2013] [@li-chu-langford-wang-2011]
- Predictions that change the outcomes they predict (performative prediction) and models that consume their own outputs create hidden feedback loops. [@perdomo-et-al-2020] [@sculley-et-al-2015]
