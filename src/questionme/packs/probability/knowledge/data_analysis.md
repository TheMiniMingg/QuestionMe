# Analysis that misleads

Paraphrased notes. Each bullet cites its source.

- Data sets with the same mean, variance, correlation and regression line can look completely different when plotted; summary statistics alone can hide outliers, curvature and clusters, so data should be plotted before it is summarised. [@anscombe-1973] [@matejka-fitzmaurice-2017]
- Datasets can be generated with identical summary statistics to two decimal places and wildly different shapes, which shows how little a mean and standard deviation pin down. [@matejka-fitzmaurice-2017] [@anscombe-1973]
- An average of trade results says nothing about the spread; one large win can carry an average while most trades lose, so the median, the distribution and the largest contributors belong next to any average. [@anscombe-1973] [@nist-sematech-handbook]
- A graphic distorts when the size of the effect shown differs from the size of the effect in the data (Tufte's lie factor); truncated axes, uneven intervals and areas scaled in two dimensions for a one-dimensional quantity are common causes. [@tufte-2001] [@huff-1954] [@cairo-2019]
- A chart should show the data in context, for comparison over a fair window; choosing a start or end date that flatters the result changes the story without changing the data. [@tufte-2001] [@cairo-2019]
- A relationship that holds in every subgroup can reverse when the groups are combined, because the groups differ in size or composition (Simpson's paradox). [@simpson-1951] [@bickel-hammel-oconnell-1975]
- In the Berkeley admissions data, the aggregate seemed to show bias against women while most departments showed none or the reverse, because women applied more to departments with low admission rates; the aggregate answered a different question. [@bickel-hammel-oconnell-1975] [@freedman-pisani-purves-2007]
