# Audit: question formats and navigation (2026-12-04)

One of the parallel audit threads MiniMe asked for after the Chinese trade work (#81): five
rounds over the whole repository, each finding problems, fixing them in a pull request and
auditing its own fix. This thread covers two things MiniMe asked for:

1. Questions can be shown in more ways than plain text (a chart then the question, a
   table, a comparison, a timeline, a diagram, a worked example, a code excerpt with the
   line marked), and each format works wherever questions are read: the local web page,
   the terminal, the morning digest and notification files, and Claude (MCP).
2. It is easy to understand exactly what a question is about, and to go there: the file
   and line, the feature or page, the data series, with enough context.

Method: a demo data folder with one question per format plus a plain one, with realistic
sources (a local git file, a GitHub file, a FRED series, Mingstreet MCP reads), rendered
on every surface in English and Simplified Chinese, at desktop and phone width (Chromium),
plus edge cases (long labels, Chinese in code, a grid with a marked output). The mock model
only; no keys. Baseline: main at `d9fffc6` (#81), 7657 passed and 3 skipped.

## Round 1: every format on every surface

### Checked and working

- All seven formats build from data refs, describe themselves in words and draw, on the
  web page (native HTML for tables, comparisons, code and plain worked examples; a picture
  for charts, timelines, diagrams and grids), in `questionme questions` / `review` (the
  text version, indented, with `questionme show <id> --open`), in `questionme show`, and
  over MCP (`show_question` returns the PNG and the text).
- Marks survive trimming (a long table or timeline keeps every marked row and event).
- The web page at phone width scrolls wide tables and code sideways instead of the page.

### Fixed

Severity is the impact on a user before the fix.

| # | Severity | Problem | Fix |
|---|---|---|---|
| 1 | High | The morning digest, critical pushes and data-problem notifications showed no format at all: no text version, no picture, no link (the docs promised a link). A question built around a chart read as bare text. | Each question with a format now shows "Shown as a chart: <title>", its text version in a quoted block (the fence is always longer than any backticks in the data, so quoted code cannot break out into Markdown), and a link to its page with the picture plus `questionme show <id> --open`. |
| 2 | High | A worked example with a scenario grid dropped its inputs and outputs, including the output the question was about, from both the picture and the page: only the grid was shown. | The page shows the inputs and outputs table (marked row highlighted) and the grid as a native table with the marked cell outlined and gains/losses shaded; the picture draws both, table above grid. |
| 3 | Medium | Chinese text in a code excerpt (a comment or string) drew as empty boxes in the picture, because the monospace font had no Chinese fallback. | Code is drawn with a monospace font followed by the installed Chinese fonts. |
| 4 | Medium | A code picture (the PNG sent to Claude, `questionme show`) did not say which file or lines it showed. | A caption line names the file (the path inside the repository) and the line range. |
| 5 | Medium | Timelines: a long label on a late event ran off the right edge, squeezing the whole axis into the left half; dates without times were ticked every 12 hours ("12:00" between days). | Events in the later half are labelled to their left; date-only timelines tick whole days. |
| 6 | Low | Pages drew each picture's title twice: as the heading and again inside the picture. | Pages embed the picture without its title (PNG files keep it, since they stand alone). |
| 7 | Low | "Difference" (comparison) and "Input"/"Output" (worked example) stayed English on the Chinese page and pictures. | Translated (差值, 输入, 输出). |
| 8 | Low | The terminal said "shown as a code:" and text versions led with "[code]". | Formats read as words: "code excerpt", "worked example" (Chinese keeps 代码片段, 计算示例). |

Regression tests: `tests/present/test_formats_audit_r1.py`.
