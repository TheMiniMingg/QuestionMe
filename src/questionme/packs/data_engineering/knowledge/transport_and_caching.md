# Transport, serialization and caches

Paraphrased notes. Each bullet cites its source.

- JSON numbers have no fixed precision in the standard, and implementations commonly use IEEE 754 doubles, so very large integers and some decimals do not survive a round trip. [@rfc-8259]
- CSV carries no types: dates, leading zeros, decimal separators and missing values are interpreted by whoever reads the file. [@rfc-4180]
- Paginated APIs return one page at a time with links to the next; a client that does not follow them silently reads only the first page. [@github-rest-pagination]
- A cache is a copy that can be out of date; it needs an expiry or an invalidation tied to the source changing, and a cache hit should carry the age of the data it returns. [@kleppmann-2017] [@beyer-et-al-2016-sre]
- Several feeds bought or scraped from the same upstream provider share its outages and errors, so they are not independent confirmations of each other. [@kleppmann-2017] [@sculley-et-al-2015]
