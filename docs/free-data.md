# Free data sources

Reviews look things up in free public data to check a premise before asking you about it:
was this number known on the date a backtest used it, what did the yield curve look like
that day, when did that rule take effect. Every source is a read-only connector that only
contacts its own official hosts, is rate-limited under the published limit, and returns
items cited as untrusted `free_data` with an as-of time.

FRED/ALFRED and SEC EDGAR are described in [calc.md](calc.md#free-data-fredalfred-and-sec-edgar).
This page covers the six added in roadmap step 6.

**No sign-ups needed.** Every source except BEA works without a key or account, and setup
does not ask for any. FRED reads its public CSV, BLS uses its keyless API version, and FINRA
reads its public short-volume and short-interest files. SEC EDGAR needs only a contact name
and email, which setup fills in from git and shows you (both travel with every EDGAR
request, as the SEC asks). Keys are optional and only raise limits or add
datasets (FRED vintages and metadata, FINRA's query API, BEA's own tables). One exception
in practice: FRED's keyless CSV download has been refused for some series since about
mid-2026, so if FRED reads fail, the free FRED key is the fix (see
[calc.md](calc.md#fred-and-alfred)).

| Source | Locator prefix | Needs | Hosts contacted |
| --- | --- | --- | --- |
| US Treasury rates and Fiscal Data | `treasury:` | nothing | `home.treasury.gov`, `api.fiscaldata.treasury.gov` |
| Bureau of Labor Statistics | `bls:` | nothing; a free key raises the daily limit from 25 to 500 | `api.bls.gov` |
| Bureau of Economic Analysis | `bea:` | free UserID (optional: FRED mirrors the main BEA series without one) | `apps.bea.gov` |
| CFTC Commitments of Traders | `cftc:` | nothing | `publicreporting.cftc.gov` |
| FINRA equity data | `finra:` | nothing for the public files; a free credential adds the query API | `cdn.finra.org` (and `api.finra.org`, `ews.fip.finra.org` with a credential) |
| Federal Register | `fedreg:` | nothing | `www.federalregister.gov` |

Optional keys go in the keychain through `questionme setup --more-keys` (press Enter to
skip any) or in environment variables: `FRED_API_KEY`, `BLS_API_KEY`, `BEA_API_KEY`, `FINRA_API_CLIENT_ID` and
`FINRA_API_CLIENT_SECRET` (or the same names with a `QUESTIONME_` prefix). They are never
written to settings, a locator, a citation, an error or a log line.

Every source is on by default except BEA, which joins once its UserID is set. Switch any
source off in the settings file:

```json
{"free_data": {"disabled": ["cftc", "fedreg"]}}
```

A lookup tells the source which series or symbol you are looking at. That is the only thing
these connectors send.

## US Treasury

| Locator | Returns |
| --- | --- |
| `treasury:yield_curve/2024` | The daily par yield curve for 2024, one row per day |
| `treasury:yield_curve/2024-11?start=2024-11-15` | One month, optionally narrowed by date |
| `treasury:real_yield_curve/...`, `bill_rates/...`, `long_term_rate/...`, `real_long_term/...` | The other daily rate sets |
| `treasury:fiscal/v2/accounting/od/avg_interest_rates?filter=record_date:gte:2024-01-01` | Any [Fiscal Data](https://fiscaldata.treasury.gov/api-documentation/) dataset; `fields`, `filter`, `sort` and `limit` pass through |

Rate rows keep the feed's own field names (`BC_1MONTH` ... `BC_30YEAR` for the par curve)
with the date as `date`. A maturity Treasury did not quote that day is absent, not zero.

## Bureau of Labor Statistics

| Locator | Returns |
| --- | --- |
| `bls:CUUR0000SA0` | The series for the last ten years |
| `bls:CES0000000001?start=2010&end=2024` | Chosen years (split into ten-year requests, at most 40 years) |
| `bls:LNS14000000/latest` | The latest value |
| `?catalog=true` | Adds the series title and details (key needed) |

Rows keep `year`, `period` (`M01`, `Q02`, `A01`...), `value`, footnotes and a `preliminary`
flag, plus `date` for the start of the period. BLS revises some series (payrolls above all)
and its API serves only today's values, so for a point-in-time check use the ALFRED version
of the series where one exists.

## Bureau of Economic Analysis

| Locator | Returns |
| --- | --- |
| `bea:datasets` | The datasets BEA serves |
| `bea:NIPA/parameters` | The parameters a dataset takes |
| `bea:NIPA/values/TableName` | Allowed values of one parameter |
| `bea:NIPA?TableName=T10101&Frequency=Q&Year=2023,2024` | Data |

`value` is `DataValue` as a number, **not** scaled by `UNIT_MULT` (a power of ten that each
row keeps). BEA echoes request parameters, the UserID included, so that part of every
response is dropped before anything is kept. BEA locks out clients that pass 100 requests,
100 MB or 30 errors a minute; the connector stays at one request a second and waits out a
throttle once.

Without a UserID, use FRED, which republishes the main BEA series keylessly: for example
`fred:GDP` (nominal GDP), `fred:GDPC1` (real GDP), `fred:A191RL1Q225SBEA` (real GDP growth,
annualized), `fred:PCE` and `fred:PCEPI` (personal consumption and its price index),
`fred:PCEPILFE` (core PCE prices) and `fred:DSPIC96` (real disposable income).

## CFTC Commitments of Traders

Reports: `legacy_futures`, `legacy_combined`, `disaggregated_futures`,
`disaggregated_combined`, `tff_futures`, `tff_combined`, `cit_supplemental`.

| Locator | Returns |
| --- | --- |
| `cftc:legacy_futures?code=067651&start=2024-01-01` | One market by contract market code |
| `cftc:tff_futures?market=s%26p+500` | Markets whose name contains the words |
| `list_items("cftc:disaggregated_futures?market=gold")` | Matching markets and their codes |

Positions are as of a Tuesday and published the following Friday at 3:30 pm Eastern (later
after a federal holiday). Each row carries `position_date` and `released_estimate` (that
Friday), and the item's as-of time is the latest release estimate, so a backtest check can
see whether a model traded on a report before it was public.

## FINRA

No credential needed for FINRA's public files on `cdn.finra.org`:

| Locator | Returns |
| --- | --- |
| `finra:regsho/daily/2024-01-02?symbol=XYZ` | That day's short-sale volume (all symbols without `symbol`) |
| `finra:regsho/daily?symbol=XYZ&start=2024-01-01&end=2024-03-31` | One symbol across days (92 at most; weekends and holidays skipped) |
| `...&market=FNQC` | Another file: `CNMS` (consolidated, the default, from 2018-08-01), `FNQC`, `FNRA`, `FNSQ`, `FNYX`, `FORF` |
| `finra:shortinterest/2024-01-12?symbol=XYZ` | Short interest for that settlement date (columns as the file names them) |

Short-sale volume is the volume of short sales reported that day, not short interest (open
short positions). The daily files appear by 6 pm ET on the trade date and their items are
as of the end of that day. Short-interest files exist only for settlement dates (about two a
month), appear about a week later and can be revised, so their items are as of the read.

FINRA's query API needs a credential for every dataset, public ones included. To use it,
create a free "public" credential in the FINRA API Console and give QuestionMe its client id
and secret. The connector trades them for a short-lived token and sends the token only to
`api.finra.org`. The query API takes filters in a POST body; that POST reads rows and changes
nothing.

| Locator (credential needed) | Returns |
| --- | --- |
| `finra:otcMarket/consolidatedShortInterest?symbol=XYZ&start=2024-01-01` | Short interest by settlement date |
| `finra:otcMarket/regShoDaily?symbol=XYZ&start=...&end=...` | Daily short-sale volume |
| `finra:otcMarket/weeklySummary?symbol=XYZ` | Weekly OTC (ATS and non-ATS) volume |
| `...?eq.<field>=<value>&fields=a,b&limit=100` | Exact-match filters on any field, chosen fields |
| `finra:metadata/otcMarket/consolidatedShortInterest` | The dataset's fields |

Short interest is as of a settlement date and published about a week later; rows can be
revised (`revisionFlag`).

## Federal Register

| Locator | Returns |
| --- | --- |
| `fedreg:search?term=short+sale&agency=securities-and-exchange-commission&type=RULE,PRORULE&start=2024-01-01` | Matching documents, newest first (`order=oldest` or `relevance`; `limit` up to 2000) |
| `fedreg:doc/2024-12345` | One document: dates, agencies, CFR parts, docket, comment deadline, effective date |
| `fedreg:doc/2024-12345/text` | Its full text |
| `fedreg:agencies` | Every agency and its slug |

`publication_date` is when a document became public, `effective_on` when a rule takes
effect, `comments_close_on` when comments are due. Document text is untrusted and is only
ever quoted.

## Testing

`tests/connectors/free_data/test_more_sources.py` serves each API's documented response
shapes from in-memory fakes with invented identifiers, and checks paging, filters, timing
fields, locator validation (including SoQL and path injection attempts), host allowlists,
that no credential ever reaches an item, an error or a log line, and that no connector has a
write-like method.

The request and response shapes follow each source's published documentation. They have not
yet been run against the live APIs, because the cloud sessions that built them have no
network access to these hosts; the first real run on your machine confirms them. The least
certain are FINRA's filter body (`dateRangeFilters`), the CFTC column names, the column
names in FINRA's short-interest file (read from its header, so a change there does not break
the read) and the header of FRED's CSV (`observation_date`, or `DATE` in older files; both
are accepted). `tests/connectors/free_data/test_keyless.py` covers the keyless routes.
