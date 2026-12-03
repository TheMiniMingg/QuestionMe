# Factor models and risk premia

Paraphrased notes. Each bullet cites its source.

- In the capital asset pricing model, an asset's expected excess return is proportional to its beta with the market; return that comes only from market exposure is not evidence of skill. [@sharpe-1964]
- Alpha is the intercept of a regression of a strategy's excess returns on factor returns; it measures return not explained by the factors included, and is only as good as that factor list. [@jensen-1968]
- Size and value factors, and later momentum, explain much of the cross-section of stock returns; a strategy that tilts toward small, cheap or recently rising stocks will show apparent alpha against the market alone. [@fama-french-1993] [@carhart-1997]
- The five-factor model adds profitability and investment factors to market, size and value. [@fama-french-2015]
- Daily and monthly returns for these factors are published free, so any backtest can be regressed on them. [@french-data-library]
- Strategies that sell options earn the variance risk premium: implied variance has on average exceeded realised variance, so selling it pays most of the time and loses heavily in market stress. [@carr-wu-2009] [@coval-shumway-2001]
- Index puts have earned strongly negative average returns, which is the other side of the premium earned by option sellers, and that premium is payment for crash risk rather than free money. [@coval-shumway-2001]
- Many return sources are compensation for bearing risks that show up rarely but badly (crash, liquidity, carry); a smooth backtest from such a premium can hide a large left tail that a short sample never shows. [@ilmanen-2011] [@carr-wu-2009]
