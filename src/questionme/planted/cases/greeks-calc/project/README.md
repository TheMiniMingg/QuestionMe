# Evening Greeks sheet

Prices and Greeks for my single-stock options book, written to `greeks.csv`
every evening. I use theta to see what the book earns per day and gamma to
decide which short options to roll.

Data as of 2026-11-18.

Inputs: `book.csv` (positions), closing prices and implied volatilities from my
broker's export. All options in the book are standard US equity options.
