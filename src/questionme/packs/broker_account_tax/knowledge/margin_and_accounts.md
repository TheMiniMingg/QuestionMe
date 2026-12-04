# Margin, day trading and settlement

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- Maintenance margin for long equity positions is at least 25% of current market value, and brokers may set higher house requirements (often 30% to 40%). [@finra-4210] [@sec-margin-investor-pub]
- Margin for an uncovered short equity option is 100% of the option's current market value plus 20% of the underlying's value, less any out-of-the-money amount, with a minimum of the option's value plus 10% of the underlying's value for a call or of the exercise price for a put. [@finra-4210] [@cboe-strategy-margin]
- Under the pattern day trader rule a margin customer who makes four or more day trades within five business days, when those trades are more than 6% of the account's trades in that period, must keep at least 25,000 dollars of equity to day trade. [@investor-gov-pdt] [@finra-4210]
- FINRA replaced the pattern day trader rule (the day-trade count and the 25,000 dollar minimum) with intraday margin standards effective 4 June 2026, and brokers may keep the old requirements while they phase in the new ones until 20 October 2027, so whether an account can still be flagged depends on the broker. [@finra-rn-26-10] [@investor-gov-pdt]
- In a cash account a purchase must be paid for in full; selling a security before paying for it (freeriding) withdraws the privilege of paying after the trade date for 90 days, so the broker freezes the account and purchases must be paid for in full by the trade date. [@investor-gov-cash-accounts] [@reg-t-220-8]
- US equity trades have settled one business day after the trade (T+1) since 28 May 2024, so cash from a sale is available a day later than the trade. [@sec-settlement-2024] [@finra-rn-23-15]
- The individual investors who trade most earn less than those who trade least: in one large broker sample the most active fifth earned 11.4% a year against 17.9% for the market, mainly through trading costs, and high-stake investors who trade more do worse too. [@barber-odean-2000] [@anderson-2013]
