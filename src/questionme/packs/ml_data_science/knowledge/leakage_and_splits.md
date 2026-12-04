# Leakage and honest splits

Paraphrased notes. Each bullet cites its source.

- Leakage is information in training that would not be available at prediction time; it makes models look far better in testing than in use. One safeguard is tagging every feature with when it became known. [@kaufman-et-al-2012-leakage] [@sklearn-common-pitfalls]
- Fitting a scaler, imputer or feature selector on the full dataset before splitting leaks test information into training; the preprocessing must be fitted inside each training fold. [@sklearn-common-pitfalls] [@hastie-tibshirani-friedman-2009] [@ambroise-mclachlan-2002]
- For time series, shuffled k-fold cross-validation puts training rows right next to test rows and trains on the future to predict the past; when labels span several periods or features are persistent, this leaks information, so splits should keep time order and leave a gap between training and test data (López de Prado calls removing overlapping observations purging, and the gap after the test period an embargo). [@sklearn-timeseriessplit] [@lopez-de-prado-2018] [@arlot-celisse-2009]
- Blocked cross-validation (contiguous blocks rather than shuffled points) gave robust error estimates on stationary series, but on real-world non-stationary series out-of-sample methods that keep time order (repeated or rolling holdouts) were more accurate, so the alternative to shuffling is not only a single holdout. [@bergmeir-benitez-2012] [@cerqueira-torgo-mozetic-2020]
- Choosing among many configurations on a validation set and then reporting that same validation score is optimistically biased; an untouched test set or nested cross-validation is needed for the reported number. [@cawley-talbot-2010] [@sklearn-nested-cv]
