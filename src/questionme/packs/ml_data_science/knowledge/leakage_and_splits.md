# Leakage and honest splits

Paraphrased notes. Each bullet cites its source.

- Leakage is information in training that would not be available at prediction time; it makes models look far better in testing than in use. One safeguard is tagging every feature with when it became known. [@kaufman-et-al-2012-leakage] [@sklearn-common-pitfalls]
- Fitting a scaler, imputer or feature selector on the full dataset before splitting leaks test information into training; the preprocessing must be fitted inside each training fold. [@sklearn-common-pitfalls] [@hastie-tibshirani-friedman-2009]
- For time series, shuffled k-fold cross-validation puts training rows right next to test rows and trains on the future to predict the past; when labels span several periods or features are persistent, this leaks information, so splits should keep time order and purge overlapping observations with an embargo. [@sklearn-timeseriessplit] [@lopez-de-prado-2018]
- An empirical study of time-series predictors found blocked cross-validation (contiguous blocks rather than shuffled points) gave robust error estimates, so the alternative to shuffling is not only a single holdout. [@bergmeir-benitez-2012]
- Choosing among many configurations on a validation set and then reporting that same validation score is optimistically biased; an untouched test set or nested cross-validation is needed for the reported number. [@cawley-talbot-2010] [@sklearn-nested-cv]
