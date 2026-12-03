# Evaluation, imbalance and calibration

Paraphrased notes. Each bullet cites its source.

- When positives are rare, accuracy and even ROC curves can look good for a useless classifier; precision-recall curves show performance on the rare class. [@saito-rehmsmeier-2015]
- Many classifiers produce scores that are not probabilities: boosted trees and SVMs push scores away from 0 and 1, and modern neural networks tend to be overconfident. Scores must be calibrated before they are used as probabilities. [@niculescu-mizil-caruana-2005] [@guo-et-al-2017]
- In forecasting competitions, complex machine-learning methods often failed to beat simple statistical baselines out of sample, so a complex model must be compared with a simple one on the same split. [@makridakis-et-al-2018]
- In asset pricing, machine-learning methods can add predictive power, but the gains are measured out of sample against simple linear benchmarks and are small in absolute terms. [@gu-kelly-xiu-2020]
- Feature importance describes the fitted model, not the world; importances can be biased toward features with more categories or scale, and they do not show cause. [@strobl-et-al-2007] [@lipton-2018]
