# Evaluation, imbalance and calibration

Paraphrased notes. Each bullet cites its source.

- When positives are rare, accuracy can look good for a useless classifier and ROC plots can mislead; precision-recall curves show performance on the rare class. [@saito-rehmsmeier-2015] [@sklearn-precision-recall]
- Many classifiers produce scores that are not probabilities: boosted trees and SVMs push scores away from 0 and 1, and modern neural networks tend to be overconfident. Scores should be checked for calibration, and calibrated if needed, before they are used as probabilities. [@niculescu-mizil-caruana-2005] [@guo-et-al-2017]
- On the M3 forecasting competition's monthly series, which are short (66 to 144 observations), machine-learning methods were less accurate than simple statistical methods at every horizon tested; on much longer series the gap closes or reverses, so a complex model must be compared with a simple one on the same split. [@makridakis-et-al-2018] [@cerqueira-torgo-soares-2019]
- In asset pricing, machine-learning methods improved out-of-sample return prediction over linear benchmarks, but the predictive R-squared stayed small (at best about 0.4% a month for US individual stocks), and the gains concentrate in hard-to-arbitrage stocks and shrink after trading costs, so a credible claim of gain needs the same out-of-sample comparison, net of costs. [@gu-kelly-xiu-2020] [@leippold-wang-zhou-2022] [@avramov-cheng-metzker-2023]
- Feature importance describes the fitted model, not the world; importances can be biased toward features with more categories or scale, and they do not show cause. [@strobl-et-al-2007] [@lipton-2018]
