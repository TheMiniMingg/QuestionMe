# Leakage and honest splits

Paraphrased notes. Each bullet cites its source.

- Leakage is information in training that would not be available at prediction time; it makes models look far better in testing than in use, and it is easiest to prevent by tagging every feature with when it became known. [@kaufman-et-al-2012-leakage]
- Fitting a scaler, imputer or feature selector on the full dataset before splitting leaks test information into training; the preprocessing must be fitted inside each training fold. [@sklearn-common-pitfalls] [@hastie-tibshirani-friedman-2009]
- For time series, shuffled k-fold cross-validation trains on the future to predict the past; splits must respect time order, and when labels span periods, overlapping observations need purging and an embargo. [@sklearn-timeseriessplit] [@lopez-de-prado-2018] [@bergmeir-benitez-2012]
- Choosing among many configurations on a validation set and then reporting that same validation score is optimistically biased; an untouched test set or nested cross-validation is needed for the reported number. [@cawley-talbot-2010]
