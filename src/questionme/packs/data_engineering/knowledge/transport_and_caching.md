# Transport, serialization and caches

Paraphrased notes. Each bullet cites its source.

- JSON numbers have no fixed precision in the standard, and implementations commonly use IEEE 754 doubles, so very large integers and some decimals do not survive a round trip. [@rfc-8259] [@ecma-404]
- CSV defines structure only and carries no types (RFC 4180 is informational, and typing needs separate metadata), so dates, leading zeros, decimal separators and missing values are interpreted by whoever reads the file. [@rfc-4180] [@w3c-tabular-data-model]
- Paginated APIs return one page at a time with links to the next; a client that does not follow them silently reads only the first page. [@github-rest-pagination] [@microsoft-graph-paging]
- A cache is a copy that can be out of date; it needs an expiry or an invalidation tied to the source changing, and a cache hit should carry the age of the data it returns. [@rfc-9111] [@azure-cache-aside]
- Several feeds bought or scraped from the same upstream provider share its outages and errors, so they are not independent confirmations of each other: a single cause can make them fail together, and dependence between sources sharply cuts what agreement between them is worth. [@iec-iev-common-cause-failures] [@clemen-winkler-1985]
