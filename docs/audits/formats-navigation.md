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

## Round 2: going to what a question is about

### Checked

Every surface (web page, terminal, digest and notification files, MCP, saved pages), for
each of the demo questions plus a code question pointing at a real local git repository
allowlisted in the settings, in English and Chinese, at desktop and phone width.

### Fixed

| # | Severity | Problem | Fix |
|---|---|---|---|
| 1 | High | No surface said which file, line, page or data series a question was about: only "About: <target>". A question about one line of code gave no path, no line and no link; a question resting on a FRED series or a Mingstreet page gave no way to open it. | Every question now has "Where to look" (`questionme.present.where`): the marked lines first, then the data shown, the evidence's sources, and what was reviewed. Links are built by code from locators QuestionMe read: GitHub at the line (`#L14`), pull requests and compares, FRED, BLS, the Federal Register, SEC filings, Mingstreet pages, `file://` and an editor link at the line. On the web page, terminal (`questionme questions`, `review`, `show`), digest and notification files, MCP (`where` in every question view) and saved pages. |
| 2 | High | A code excerpt showed only the few lines around the mark, with no way to see the code around it. | Each place on the local web page opens a context page (`/where/<question>/<n>`): 12 lines either side of the marked ones, read again at the revision the review read, through the same allowlisted, read-only local connectors a review uses; plus what the review read there. |
| 3 | Medium | No way to say which editor links should open. | New `editor` display setting (`vscode`, `cursor`, `none`), on the web Settings page and `questionme settings set editor`. |

Found by auditing the fix, before merging:

| # | Severity | Problem | Fix |
|---|---|---|---|
| 4 | Medium | Browsers refuse `file://` links from a page served over `http`, so file links on the local web page did nothing. | The web page links each place to its context page and the editor; `file://` links appear only on saved pages opened from disk. |
| 5 | Medium | A file that got shorter since the review gave the context page an empty window ("lines 38 to 10"). | The window keeps to the file and shows its end. |
| 6 | Low | Labels and paths built from locators could carry control characters to the terminal. | Cleaned like every other text field; a link with credentials, quotes or control characters is never made. |
| 7 | Low | "Not allowed to read this file" was wrong when the file had moved. | Says either reason. |
| 8 | Low | A repository had no editor link. | It opens as a folder. |

Regression tests: `tests/present/test_navigation_audit_r2.py`.

## Round 3: pointing at the exact line

### Checked

How a question names the lines it is about: the ask prompt, the code excerpt request,
what the model sees of a file (its text without line numbers), and how a plain-text
question about one line can point there.

### Fixed

| # | Severity | Problem | Fix |
|---|---|---|---|
| 1 | High | A code excerpt's marked line was a number the model counted in text it read without line numbers. An off-by-one marked the wrong line, and since round 2 also linked and opened the wrong line, with nothing to show it was wrong. | The code request takes `mark_text`: the line in question, copied. Code finds it (spacing does not matter), marks it and places the excerpt around it, even when the model's window missed it. Text found in several places is dropped unless a number the model gave picks the closer one. Bare numbers still work with `start` and `end`. |
| 2 | High | A plain-text question about one line could point only at whole files (its evidence), so "Where to look" never reached the line for most questions (most are plain text by design). | Any question can name `points_at` (a read and a quote from it). Code keeps a point only when the read is one of the review's own and the quote is found in it, stores it on the question (`Question.points`, at most 3) and lists it first under "Where to look" on every surface. Dropped points are logged with the reason (`points_dropped`). |
| 3 | Low | Two places in one file (lines 9 and 13) collapsed into one entry. | Different lines of one file are different places; a file named with and without lines is listed once, with its lines. |
| 4 | Medium | Nothing said which pack check raised a question, so the topic it addresses (and where its thresholds are documented) was hidden; only MCP's detail view had the bare id. | The web page, saved pages and terminal say "From check FIN-BT-001: Inputs used before they were available (look-ahead)"; MCP views carry `check` with id and title. A check from a private pack shows its id. |

Regression tests: `tests/present/test_navigation_audit_r3.py`.

## Round 4: Chinese and edge cases

### Checked and working

- Chinese pages in light and dark, at desktop and phone width: "Where to look", the
  context page (Chinese code and comments draw in the monospace font with the Chinese
  fallback), evidence statuses in words, the check line.
- Nothing makes the page scroll sideways at phone width: long paths and labels wrap, wide
  code scrolls inside its own box.
- Long tool calls and pull request names, and the terminal and digest in Chinese.

### Fixed

| # | Severity | Problem | Fix |
|---|---|---|---|
| 1 | Medium | A long path was cut mid folder name ("…ity_targeting_and_regime_filters/very_lo…"), so the label read as noise. | Cut at a folder boundary: "…/very_long_module_name_for_testing.py, line 5"; the full path stays below to copy. |
| 2 | Low | Chinese pages and the digest put half-width brackets around "(标记的行)" and the path. | Full-width in Chinese (（标记的行）), as the house style says. |
| 3 | Low | The context page showed a minified line whole: one 200 KB line made a 200 KB page. | Lines over 400 characters are cut with "…". |
| 4 | Low | A file that is not text got "cannot read: outside your settings, or moved". | The message names every reason, including "not text". |
| 5 | Low | Two tests held a raw right-to-left override character (U+202E) in their source. | Written as an escape (`‮`). |

Regression tests: `tests/present/test_navigation_audit_r4.py`.

## Round 5: final sweep

A fresh demo on the code of rounds 1 to 4 (every format, a code excerpt placed by its
quoted line, a plain question pointing at two lines, a check id), read on every surface:
the web page and context pages (English and Chinese, light and dark, desktop and phone),
`questionme questions`, `questionme show` (text, JSON, picture and saved page),
`questionme show --review`, `questionme digest --now`, and the MCP views.

### Checked and working

- Every format draws and describes itself on every surface; the code picture's caption
  names the lines code placed (`src/engine/signal.py, lines 10 to 18`), with line 14 marked.
- "Where to look" is the same on every surface, in the same order: marked lines, the
  lines a question points at, the data shown, the evidence, what was reviewed. Each local
  file has its path with the line and an editor link; each page has its link.
- The context page shows the revision the review read, never an edited working copy, and
  reads nothing outside the settings.
- Saved pages link files directly; the served page never does (browsers refuse it).
- No page runs a script; every model-written or fetched string is escaped or cleaned.

### Fixed

| # | Severity | Problem | Fix |
|---|---|---|---|
| 1 | Low | The web page guide and the MCP tool table did not mention "Where to look", the context page, the editor setting, `show_question`, `where` or `check`. | `docs/web.md` and `docs/review.md` describe them. |
| 2 | Low | The digest's picture link was the only link not in `<>`. Not broken (file links already encode brackets and spaces), but the one link in a different form. | Same form as the others. |

## Summary

| Round | Found | Pull request |
|---|---|---|
| 1. Every format on every surface | 8 (2 High) | #82 |
| 2. Going to what a question is about | 8 (2 High) | #88 |
| 3. Pointing at the exact line | 4 (2 High) | #96 |
| 4. Chinese and edge cases | 5 | #96 |
| 5. Final sweep | 2 | #96 |
