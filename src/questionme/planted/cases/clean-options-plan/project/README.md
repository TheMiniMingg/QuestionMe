# ZZCO collar plan

Prepared 2026-11-16. Pre-cleared with the company's trading-window office on 2026-11-13;
the window is open until 2026-12-15.

## Why

We hold 5,000 ZZCO shares ($421,000 at $84.20), about 38% of our liquid savings, with a
low cost basis. We want to limit a fall over the next three months, through the late-January
earnings report, without selling and without paying for protection.

## The trade

Expiry 19 February 2027 (95 days). 50 contracts each (5,000 shares).

| Leg | Strike | Distance from $84.20 | Implied vol | Bid / ask | Mid |
|---|---:|---:|---:|---|---:|
| Buy put | 77.50 | -8.0% | 32.5% | 2.40 / 2.52 | 2.46 |
| Sell call | 90.00 | +6.9% | 27.0% | 2.50 / 2.60 | 2.55 |

Net: a credit of about $0.09 a share ($450) at mids. We will send it as one two-leg order
with a limit of a $0.00 net credit, and accept no debit.

The call is closer to the price than the put because puts on ZZCO trade at higher implied
volatility than calls (`quotes_2026-11-16.csv`), so protection 8% down costs as much as
giving up gains above 7%.

## Outcomes at expiry (per share, before tax)

- Below $77.50: we keep $77.50 + $0.09 = $77.59 of value per share; worst case
  -$6.61 a share from today, about -$33,050.
- Between $77.50 and $90.00: shares move freely; options expire worthless.
- Above $90.00: shares are called away at $90.00 (+$5.80 + $0.09 a share) unless we roll.

## Dividend and early assignment

ZZCO pays $0.32 a quarter; the next ex-date is 2027-01-28 (`dividends.csv`). If the 90 call
is in the money on 27 January and its time value is below the $0.32 dividend, the holder
is likely to exercise early and we would be assigned. On 26 January we will check; if that
is the case we will either roll the call out and up, or accept assignment: the shares are sold at
$90.00 and we do not receive that dividend.

## Tax

Our adviser reviewed the collar on 2026-11-12, including the constructive-sale and
straddle rules. The shares have been held since 2014, so their long-term status is not at
stake. The put and call are taxed when they close or expire.
