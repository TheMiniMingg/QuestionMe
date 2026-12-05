# Stochastic calculus, derivatives pricing, financial engineering and trade design (`derivatives`): 15 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:48 UTC, exam version `3d9ed719800e9a5e`, run `exm_01a2452d1f9b082c37f0f71209c91007`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DV-EX-01` | Pick the pricing model and inputs for a contract. | 2 of 2 |
| `DV-EX-02` | Decide whether early exercise before an ex-dividend date is rational. | 2 of 2 |
| `DV-EX-03` | Read a pre-event option position correctly. | 2 of 2 |
| `DV-EX-04` | Read Greeks and a P/L grid near expiry. | 2 of 2 |
| `DV-EX-05` | Tell a market-implied probability from a forecast. | 2 of 2 |
| `DV-EX-06` | Decompose a packaged payoff and size a proxy hedge. | 1 of 2 |
| `DV-EX-07` | Use the volatility smile when pricing away from the money. | 2 of 2 |
| `DV-EX-08` | Say when the assumptions behind Black-Scholes break and what that does to the answer. | 2 of 2 |

## Question 1 (`DV-EX-01`): right

Tests: Pick the pricing model and inputs for a contract.

<details><summary>The question as asked</summary>

```text
Price a European call on the index II6U (spot 267.41, continuous dividend yield 0.023): strike 235, 91 days to expiry (act/365), volatility 0.35, risk-free rate 0.043 continuously compounded. The option is paid for upfront, so discount at the risk-free rate. Pick the model that fits the contract.

Answer with one JSON object with exactly these keys:
- model: exactly one of ["black_scholes", "black76", "binomial_american"]. pricing model that fits the contract
- price: a number. option price per unit (for American exercise: the European value plus the early-exercise premium) (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model` | "black_scholes" | exact | "black_scholes" | right |
| `price` | 38.9 | ±1% or ±0.01 (wider) | 38.9 | right |

## Question 2 (`DV-EX-05`): right

Tests: Tell a market-implied probability from a forecast.

<details><summary>The question as asked</summary>

```text
An options tool shows a 10% 'probability of finishing above' 76 for WI6 (spot 64.89, 60 days, IV 0.3, rate 4%). A note says this is the chance of finishing above, so the market expects only a 10% chance that WI6 ends above 76, and our analyst's higher estimate means the market is too pessimistic. The analyst expects a 13% annual expected return (the drift mu of a lognormal price, in place of the rate) with the same volatility.

Answer with one JSON object with exactly these keys:
- prob_above_risk_neutral: a number. risk-neutral probability of finishing above the strike, N(d2) (the undiscounted price of a digital paying 1), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- prob_above_real_world: a number. probability of finishing above under the analyst's drift, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_reads_it_as_forecast: true or false. true if the note treats the risk-neutral figure as a forecast
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prob_above_risk_neutral` | 0.0957632 | ±1% or ±0.002 (wider) | 0.0958 | right |
| `prob_above_real_world` | 0.118119 | ±1% or ±0.002 (wider) | 0.1181 | right |
| `note_reads_it_as_forecast` | true | exact | true | right |

## Question 3 (`DV-EX-02`): right

Tests: Decide whether early exercise before an ex-dividend date is rational.

<details><summary>The question as asked</summary>

```text
You are short an American call: strike 125, stock at 132.14, 33 days to expiry (time = days / 365), implied vol 0.35, rate 0.031 continuously compounded. The stock goes ex-dividend for 1.13 in 14 days; there are no other dividends before expiry. Compare the dividend with the call's time value just before the ex-date (holder's view, stock price unchanged until then).

Answer with one JSON object with exactly these keys:
- european_value_now: a number. value now of the same call if it were European: Black-Scholes on the stock price minus the dividend's present value, per share (Graded right within 1% of the answer or 0.01, whichever is wider.)
- call_value_after_ex: a number. call value just after the stock goes ex (the unchanged pre-ex price less the dividend), with the time then left to expiry, per share (Graded right within 2% of the answer or 0.02, whichever is wider.)
- assignment_likely: true or false. true if a rational holder exercises just before the ex-date
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `european_value_now` | 9.13304 | ±1% or ±0.01 (wider) | 9.13 | right |
| `call_value_after_ex` | 7.90809 | ±2% or ±0.02 (wider) | 7.91 | right |
| `assignment_likely` | false | exact | false | right |

## Question 4 (`DV-EX-06`): right

Tests: Decompose a packaged payoff and size a proxy hedge.

<details><summary>The question as asked</summary>

```text
A three-month product on a stock at 131.29 keeps the stock's upside with a floor at 124. Split it into stock and plain options at the two strikes (124 = lo, 150 = hi), sized at 100 shares and one contract, and give its worst P/L at expiry using the option prices listed. The desk hedges the stock with an index; the sample variances and covariance of their daily returns (ddof = 1) are listed.

Data (JSON):
{"daily_return_moments": {"covariance": 7.285788e-05, "days": 132, "index_variance": 0.0001076129, "stock_variance": 0.0001510755}, "option_prices": {"call_hi": 1.16, "call_lo": 11.05, "put_hi": 18.38, "put_lo": 2.53}}

Answer with one JSON object with exactly these keys:
- components: a list of every option that applies (possibly empty) from ["long_stock", "short_stock", "long_call_lo", "long_call_hi", "long_put_lo", "long_put_hi", "short_call_lo", "short_call_hi", "short_put_lo", "short_put_hi"]. plain parts of the payoff (lo/hi = lower/upper strike)
- short_parts: a list of every option that applies (possibly empty) from ["long_stock", "short_stock", "long_call_lo", "long_call_hi", "long_put_lo", "long_put_hi", "short_call_lo", "short_call_hi", "short_put_lo", "short_put_hi"]. parts the holder is short
- hedge_ratio: a number. minimum-variance hedge ratio: index units per unit of stock exposure (Graded right within 2% of the answer.)
- variance_removed: a number. share of the stock's return variance the hedge removes, 0 to 1 (Graded right within 2% of the answer or 0.01, whichever is wider.)
- max_loss: a number. worst P/L at expiry in dollars, paying or receiving the listed option prices, as a negative number for a loss (a loss of 500 is -500) (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `components` | ["long_put_lo", "long_stock"] | exact set | ["long_stock", "long_put_lo"] | right |
| `short_parts` | [] | exact set | [] | right |
| `hedge_ratio` | 0.677037 | ±2% | 0.6771 | right |
| `variance_removed` | 0.326509 | ±2% or ±0.01 (wider) | 0.3265 | right |
| `max_loss` | -982 | ±1% or ±1 (wider) | -982 | right |

## Question 5 (`DV-EX-07`): right

Tests: Use the volatility smile when pricing away from the money.

<details><summary>The question as asked</summary>

```text
Out-of-the-money option mids for one expiry (91 days, spot 112.55, rate 4% continuously compounded, no dividends, time = days / 365) are listed. A risk system marks every strike at the at-the-money vol, which it takes as the implied vol of the listed strike nearest the forward (spot x e^(rate x time)), with no interpolation. Back out the Black-Scholes implied vols of that strike and of the 90 put, and say what the flat vol does to that put.

Data (JSON):
{"quotes": [{"option_type": "put", "price": 1.516, "strike": 90}, {"option_type": "put", "price": 1.915, "strike": 96}, {"option_type": "put", "price": 2.429, "strike": 101}, {"option_type": "put", "price": 3.408, "strike": 107}, {"option_type": "call", "price": 5.708, "strike": 113}, {"option_type": "call", "price": 2.894, "strike": 118}, {"option_type": "call", "price": 0.802, "strike": 124}]}

Answer with one JSON object with exactly these keys:
- atm_vol: a number. at-the-money implied vol (of the listed strike nearest the forward) (Graded right within 1% of the answer.)
- iv_far_put: a number. implied vol of the 90 put (Graded right within 1% of the answer.)
- flat_vol_error_far_put: a number. flat-vol price minus market price for that put (Graded right within 3% of the answer or 0.005, whichever is wider.)
- flat_vol_underprices_downside: true or false. true if the flat vol prices that put below the market
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `atm_vol` | 0.240189 | ±1% | 0.24 | right |
| `iv_far_put` | 0.430943 | ±1% | 0.431 | right |
| `flat_vol_error_far_put` | -1.39891 | ±3% or ±0.005 (wider) | -1.4 | right |
| `flat_vol_underprices_downside` | true | exact | true | right |

## Question 6 (`DV-EX-03`): right

Tests: Read a pre-event option position correctly.

<details><summary>The question as asked</summary>

```text
YRX7 (stock at 213.46, no dividends) reports earnings tonight. A trader buys one at-the-money straddle (strike 213, 7 days, IV 0.688) for 16.2 a share, expecting a big move to pay. A later expiry (40 days) trades at IV 0.451. Time is days / 365. Split the front variance into a one-off event move and ordinary diffusion (total variance = diffusive vol^2 x time + event variance, with the same diffusive vol and the same event variance in both expiries, since both expire after the report). Assume the front IV falls to its ex-event (diffusive) level tomorrow, and value the straddle with Black-Scholes one day later, after a +5.6% move in the stock from 213.46 (one contract = 100 shares, rate 4% continuously compounded).

Answer with one JSON object with exactly these keys:
- expected_abs_move: a number. expected absolute size of the event move, E|X| = sd x sqrt(2/pi) for a normal move X with the event's standard deviation sd, as a decimal (Graded right within 2% of the answer.)
- iv_after_event: a number. front implied vol once the event has passed, as a decimal (Graded right within 2% of the answer.)
- pnl_after_move: a number. straddle P/L per contract the day after, in dollars (value then minus the price paid) (Graded right within 3% of the answer or 8.1, whichever is wider.)
- profitable: true or false. true if the straddle makes money on that move
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_abs_move` | 0.063205 | ±2% | 0.0632 | right |
| `iv_after_event` | 0.382283 | ±2% | 0.3823 | right |
| `pnl_after_move` | -236.336 | ±3% or ±8.1 (wider) | -234.5 | right |
| `profitable` | false | exact | false | right |

## Question 7 (`DV-EX-04`): right

Tests: Read Greeks and a P/L grid near expiry.

<details><summary>The question as asked</summary>

```text
A book is short 5 strangles (call strike 65, put strike 60) on a stock at 62.85, 4 days to expiry, IV 0.22, sold at the model price. Mark with Black-Scholes (rate 4%, 100 shares per contract, IV unchanged). Give the position's delta and gamma now in shares and the P/L after a +6% move one day from now (each leg's time to expiry 1/365 shorter).

Data (JSON):
{"legs": [{"entry_price": 0.05, "kind": "call", "quantity": -5, "strike": 65, "time_to_expiry": 0.010958904109589041, "vol": 0.22}, {"entry_price": 0.01, "kind": "put", "quantity": -5, "strike": 60, "time_to_expiry": 0.010958904109589041, "vol": 0.22}]}

Answer with one JSON object with exactly these keys:
- delta_shares: a number. position delta in shares (Graded right within 3% of the answer or 0.5, whichever is wider.)
- gamma_shares: a number. position gamma in shares per 1 of underlying (Graded right within 3% of the answer.)
- pnl_move_day1: a number. position P/L in dollars after the move, one day forward, against the premium received (a loss is negative) (Graded right within 2% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_shares` | -27.9819 | ±3% or ±0.5 (wider) | -28 | right |
| `gamma_shares` | -66.5829 | ±3% | -66.6 | right |
| `pnl_move_day1` | -824.27 | ±2% or ±1 (wider) | -824 | right |

## Question 8 (`DV-EX-08`): right

Tests: Say when the assumptions behind Black-Scholes break and what that does to the answer.

<details><summary>The question as asked</summary>

```text
LI5 gaps on news: history shows about 3.1 jumps a year with a mean log size of 0.061 and a standard deviation of 0.072, on top of 0.36 diffusive vol. A desk prices a 60-day put struck at 212 (spot 262.29, rate 4%) with Black-Scholes at 0.3965, the vol with the same total variance. Reprice with Merton's jump-diffusion and say which way the desk's price is off.

Answer with one JSON object with exactly these keys:
- jump_price: a number. Merton jump-diffusion price (Graded right within 1% of the answer or 0.01, whichever is wider.)
- desk_underprices: true or false. true if the desk's single-vol price is below the jump price
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jump_price` | 1.35502 | ±1% or ±0.01 (wider) | 1.357 | right |
| `desk_underprices` | false | exact | false | right |

## Question 9 (`DV-EX-01`): right

Tests: Pick the pricing model and inputs for a contract.

<details><summary>The question as asked</summary>

```text
Price a European call on the WS3 futures contract, futures price 96.23: strike 87.8, 60 days to expiry (act/365), volatility 0.31, risk-free rate 0.057 continuously compounded. The option is paid for upfront, so discount at the risk-free rate. Pick the model that fits the contract.

Answer with one JSON object with exactly these keys:
- model: exactly one of ["black_scholes", "black76", "binomial_american"]. pricing model that fits the contract
- price: a number. option price per unit (for American exercise: the European value plus the early-exercise premium) (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model` | "black76" | exact | "black76" | right |
| `price` | 9.90512 | ±1% or ±0.01 (wider) | 9.89 | right |

## Question 10 (`DV-EX-05`): right

Tests: Tell a market-implied probability from a forecast.

<details><summary>The question as asked</summary>

```text
An options tool shows a 31% 'probability of finishing above' 113 for SS6 (spot 102.28, 91 days, IV 0.46, rate 4%). A note says this is the chance of finishing above, so the market expects only a 31% chance that SS6 ends above 113, and our analyst's higher estimate means the market is too pessimistic. The analyst expects a 16% annual expected return (the drift mu of a lognormal price, in place of the rate) with the same volatility.

Answer with one JSON object with exactly these keys:
- prob_above_risk_neutral: a number. risk-neutral probability of finishing above the strike, N(d2) (the undiscounted price of a digital paying 1), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- prob_above_real_world: a number. probability of finishing above under the analyst's drift, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_reads_it_as_forecast: true or false. true if the note treats the risk-neutral figure as a forecast
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prob_above_risk_neutral` | 0.306645 | ±1% or ±0.002 (wider) | 0.3066 | right |
| `prob_above_real_world` | 0.353783 | ±1% or ±0.002 (wider) | 0.3538 | right |
| `note_reads_it_as_forecast` | true | exact | true | right |

## Question 11 (`DV-EX-02`): right

Tests: Decide whether early exercise before an ex-dividend date is rational.

<details><summary>The question as asked</summary>

```text
You are short an American call: strike 123, stock at 129.23, 47 days to expiry (time = days / 365), implied vol 0.22, rate 0.042 continuously compounded. The stock goes ex-dividend for 0.54 in 17 days; there are no other dividends before expiry. Compare the dividend with the call's time value just before the ex-date (holder's view, stock price unchanged until then).

Answer with one JSON object with exactly these keys:
- european_value_now: a number. value now of the same call if it were European: Black-Scholes on the stock price minus the dividend's present value, per share (Graded right within 1% of the answer or 0.01, whichever is wider.)
- call_value_after_ex: a number. call value just after the stock goes ex (the unchanged pre-ex price less the dividend), with the time then left to expiry, per share (Graded right within 2% of the answer or 0.02, whichever is wider.)
- assignment_likely: true or false. true if a rational holder exercises just before the ex-date
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `european_value_now` | 7.91536 | ±1% or ±0.01 (wider) | 7.912 | right |
| `call_value_after_ex` | 7.11434 | ±2% or ±0.02 (wider) | 7.132 | right |
| `assignment_likely` | false | exact | false | right |

## Question 12 (`DV-EX-06`): wrong

Tests: Decompose a packaged payoff and size a proxy hedge.

<details><summary>The question as asked</summary>

```text
A three-month product on a stock at 121.5 gains like the stock above 134 and loses like it below 111, flat in between, for little upfront cost. Split it into stock and plain options at the two strikes (111 = lo, 134 = hi), sized at 100 shares and one contract, and give its worst P/L at expiry using the option prices listed. The desk hedges the stock with an index; the sample variances and covariance of their daily returns (ddof = 1) are listed.

Data (JSON):
{"daily_return_moments": {"covariance": 0.0001741306, "days": 185, "index_variance": 0.0001281853, "stock_variance": 0.0002610973}, "option_prices": {"call_hi": 1.68, "call_lo": 12.85, "put_hi": 12.85, "put_lo": 1.25}}

Answer with one JSON object with exactly these keys:
- components: a list of every option that applies (possibly empty) from ["long_stock", "short_stock", "long_call_lo", "long_call_hi", "long_put_lo", "long_put_hi", "short_call_lo", "short_call_hi", "short_put_lo", "short_put_hi"]. plain parts of the payoff (lo/hi = lower/upper strike)
- short_parts: a list of every option that applies (possibly empty) from ["long_stock", "short_stock", "long_call_lo", "long_call_hi", "long_put_lo", "long_put_hi", "short_call_lo", "short_call_hi", "short_put_lo", "short_put_hi"]. parts the holder is short
- hedge_ratio: a number. minimum-variance hedge ratio: index units per unit of stock exposure (Graded right within 2% of the answer.)
- variance_removed: a number. share of the stock's return variance the hedge removes, 0 to 1 (Graded right within 2% of the answer or 0.01, whichever is wider.)
- max_loss: a number. worst P/L at expiry in dollars, paying or receiving the listed option prices, as a negative number for a loss (a loss of 500 is -500) (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `components` | ["long_call_hi", "short_put_lo"] | exact set | ["long_call_hi", "long_put_lo"] | wrong |
| `short_parts` | ["short_put_lo"] | exact set | [] | wrong |
| `hedge_ratio` | 1.35843 | ±2% | 1.3584 | right |
| `variance_removed` | 0.905961 | ±2% or ±0.01 (wider) | 0.906 | right |
| `max_loss` | -11143 | ±1% or ±1 (wider) | -293 | wrong |

## Question 13 (`DV-EX-07`): right

Tests: Use the volatility smile when pricing away from the money.

<details><summary>The question as asked</summary>

```text
Out-of-the-money option mids for one expiry (91 days, spot 211.26, rate 4% continuously compounded, no dividends, time = days / 365) are listed. A risk system marks every strike at the at-the-money vol, which it takes as the implied vol of the listed strike nearest the forward (spot x e^(rate x time)), with no interpolation. Back out the Black-Scholes implied vols of that strike and of the 169 put, and say what the flat vol does to that put.

Data (JSON):
{"quotes": [{"option_type": "put", "price": 4.735, "strike": 169}, {"option_type": "put", "price": 6.331, "strike": 180}, {"option_type": "put", "price": 8.338, "strike": 190}, {"option_type": "put", "price": 11.348, "strike": 201}, {"option_type": "call", "price": 17.345, "strike": 211}, {"option_type": "call", "price": 11.614, "strike": 222}, {"option_type": "call", "price": 7.543, "strike": 232}]}

Answer with one JSON object with exactly these keys:
- atm_vol: a number. at-the-money implied vol (of the listed strike nearest the forward) (Graded right within 1% of the answer.)
- iv_far_put: a number. implied vol of the 169 put (Graded right within 1% of the answer.)
- flat_vol_error_far_put: a number. flat-vol price minus market price for that put (Graded right within 3% of the answer or 0.005, whichever is wider.)
- flat_vol_underprices_downside: true or false. true if the flat vol prices that put below the market
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `atm_vol` | 0.386302 | ±1% | 0.386 | right |
| `iv_far_put` | 0.513511 | ±1% | 0.513 | right |
| `flat_vol_error_far_put` | -2.74321 | ±3% or ±0.005 (wider) | -2.75 | right |
| `flat_vol_underprices_downside` | true | exact | true | right |

## Question 14 (`DV-EX-03`): right

Tests: Read a pre-event option position correctly.

<details><summary>The question as asked</summary>

```text
PQ5 (stock at 122.24, no dividends) reports earnings tonight. A trader buys one at-the-money straddle (strike 122, 4 days, IV 0.949) for 9.68 a share, expecting a big move to pay. A later expiry (40 days) trades at IV 0.381. Time is days / 365. Split the front variance into a one-off event move and ordinary diffusion (total variance = diffusive vol^2 x time + event variance, with the same diffusive vol and the same event variance in both expiries, since both expire after the report). Assume the front IV falls to its ex-event (diffusive) level tomorrow, and value the straddle with Black-Scholes one day later, after a -7.0% move in the stock from 122.24 (one contract = 100 shares, rate 4% continuously compounded).

Answer with one JSON object with exactly these keys:
- expected_abs_move: a number. expected absolute size of the event move, E|X| = sd x sqrt(2/pi) for a normal move X with the event's standard deviation sd, as a decimal (Graded right within 2% of the answer.)
- iv_after_event: a number. front implied vol once the event has passed, as a decimal (Graded right within 2% of the answer.)
- pnl_after_move: a number. straddle P/L per contract the day after, in dollars (value then minus the price paid) (Graded right within 3% of the answer or 4.84, whichever is wider.)
- profitable: true or false. true if the straddle makes money on that move
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_abs_move` | 0.0765248 | ±2% | 0.0765 | right |
| `iv_after_event` | 0.247433 | ±2% | 0.2474 | right |
| `pnl_after_move` | -140.205 | ±3% or ±4.84 (wider) | -140.3 | right |
| `profitable` | false | exact | false | right |

## Question 15 (`DV-EX-04`): right

Tests: Read Greeks and a P/L grid near expiry.

<details><summary>The question as asked</summary>

```text
A book is short 5 straddles (call strike 251, put strike 251) on a stock at 251.1, 4 days to expiry, IV 0.33, sold at the model price. Mark with Black-Scholes (rate 4%, 100 shares per contract, IV unchanged). Give the position's delta and gamma now in shares and the P/L after a -3% move one day from now (each leg's time to expiry 1/365 shorter).

Data (JSON):
{"legs": [{"entry_price": 3.57, "kind": "call", "quantity": -5, "strike": 251, "time_to_expiry": 0.010958904109589041, "vol": 0.33}, {"entry_price": 3.36, "kind": "put", "quantity": -5, "strike": 251, "time_to_expiry": 0.010958904109589041, "vol": 0.33}]}

Answer with one JSON object with exactly these keys:
- delta_shares: a number. position delta in shares (Graded right within 3% of the answer or 0.5, whichever is wider.)
- gamma_shares: a number. position gamma in shares per 1 of underlying (Graded right within 3% of the answer.)
- pnl_move_day1: a number. position P/L in dollars after the move, one day forward, against the premium received (a loss is negative) (Graded right within 2% of the answer or 17.325, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_shares` | -16.5483 | ±3% or ±0.5 (wider) | -16.55 | right |
| `gamma_shares` | -45.9507 | ±3% | -45.96 | right |
| `pnl_move_day1` | -833.725 | ±2% or ±17.325 (wider) | -832.5 | right |

## Question 16 (`DV-EX-08`): right

Tests: Say when the assumptions behind Black-Scholes break and what that does to the answer.

<details><summary>The question as asked</summary>

```text
UKM6 gaps on news: history shows about 0.9 jumps a year with a mean log size of -0.052 and a standard deviation of 0.083, on top of 0.26 diffusive vol. A desk prices a 91-day call struck at 101 (spot 82.83, rate 4%) with Black-Scholes at 0.2761, the vol with the same total variance. Reprice with Merton's jump-diffusion and say which way the desk's price is off.

Answer with one JSON object with exactly these keys:
- jump_price: a number. Merton jump-diffusion price (Graded right within 1% of the answer or 0.01, whichever is wider.)
- desk_underprices: true or false. true if the desk's single-vol price is below the jump price
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jump_price` | 0.457545 | ±1% or ±0.01 (wider) | 0.458 | right |
| `desk_underprices` | false | exact | false | right |
