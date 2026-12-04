# Edge cases and boundary inputs

Paraphrased notes. Each bullet cites its source.

- Boundary-value analysis: errors cluster at the edges of input and output ranges (exactly at, just below and just above each limit), so test cases should be chosen there rather than only in the middle of a range. [@myers-2011-testing] [@iso-29119-4-2021]
- Equivalence partitioning splits inputs into classes the program should treat alike, valid and invalid, and picks one test per class; invalid classes (empty, negative, missing, wrong type) are where untested behaviour hides. [@myers-2011-testing] [@iso-29119-4-2021]
- Error guessing adds cases that experience says often fail, such as zero, empty lists, a single element, duplicates and the maximum size, even when no specification mentions them. [@myers-2011-testing] [@iso-29119-4-2021]
- In market systems, typical boundaries include zero or negative prices and quantities, a position that crosses zero, an option exactly at the strike, the last minute before a close, an empty data window and the first day after a rule change. [@myers-2011-testing] [@klein-2007-premortem]
