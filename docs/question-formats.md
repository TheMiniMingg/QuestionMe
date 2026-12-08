# Question formats

Most questions are plain text. When seeing the data makes a question quicker to grasp, the
review loop can attach one **presentation** to it: a chart, table, comparison, timeline,
diagram, worked example or code excerpt, with the point in question marked.

| Format | Use it when the question is about | What gets marked |
|---|---|---|
| `chart` | a point, stretch or level in a series (line, bar, scatter, histogram) | a point (by x, or the max/min/first/last), a range, or a level |
| `table` | particular rows or cells | rows by index or by a `where` match, optionally one column |
| `comparison` | two sources that should agree and don't | the keys that differ, with the gap |
| `timeline` | the order of events (a fill before a close, a filing after a trade) | events by their time |
| `diagram` | how parts connect (an engine's steps, a data flow) | nodes or `a->b` edges |
| `worked_example` | a calculation, or a scenario grid (price × date P/L) | output keys and grid cells |
| `code` | a line of code or a diff | the lines, found by their quoted text (`mark_text`); bare line numbers only with `start` and `end` |

## Values come from data, never from the model

The model names data; it never types values. A request gives a **ref** and a **path**:

* the ref is `calc:<run id>` (a sandbox calculation), `tool:<call id>` (a fetched item) or
  an `evd_...` evidence id that cites one of those;
* the path is dotted keys with `[n]` and `[*]`, such as `outputs.equity_curve` or
  `data.history[*].close`. A calc's root is `{inputs, outputs}`; a fetched item's root is
  `{data, text}`.

Code looks up every value and checks every mark against the data. Anything that does not
exist is dropped with the reason logged (`presentations_dropped` in the review log); the
question itself stays. The ask prompt lists the refs and the *shape* of their data, never
their values.

A diagram has no data to look up, so it must cite evidence from the same review, and every
view of it says it was drawn by the model from that evidence.

Lines are found by their text, never by a number the model counted: the model reads text
without line numbers, so a count is often off by one. A code request gives `mark_text`
(the line or lines in question, copied exactly); code finds them (indentation and spacing
do not matter), marks them and places the excerpt around them. Text found in several places
is ambiguous and dropped unless a line number the model gave picks the closer one
(`questionme.present.lines.find_lines`).

## Quality checks

The `presentation` gate in `review/quality.py` drops only the presentation (the question
stays) when a model-written label or the `mark_note` reads like an instruction or copies
other text, when any quoted string in the data (a table cell, a code line) reads like an
instruction, or when a number in a label is not in the data or the cited evidence.

## Where it shows

| Surface | What you get |
|---|---|
| Stored question | `Question.presentation`: format, title, plain-text description, `mark_note`, the resolved spec and its sources |
| CLI | `questionme review` prints the description under each question; `questionme show <number or id> [--open]` (the number from the last `questionme questions` list) writes the picture and page; `questionme show --review <id>` writes one page for a whole review |
| MCP | `show_question` returns the question as JSON plus the picture as PNG image content |
| Digest and notification files | "Shown as a chart: <title>", the text version in a quoted block, and a link to the page with the picture (`write_visuals`), plus `questionme show <id> --open` |
| Local web page (`questionme open`) | the picture or native table under the question (`questionme.present.html.question_fragment`), its text version one click away, and the data it came from |

Files go in the data folder under `visuals/` (never inside a git checkout), mode 0600,
named `<question id>-<hash>.png|html`. Pages are self-contained: SVG is embedded as a data
URI and the page's content security policy blocks scripts and remote loads. Rendering is
byte-stable for the same spec.

Python API for other modules:

```python
from questionme.present.files import write_visuals, write_review_page
from questionme.present.html import question_fragment, review_page

files = write_visuals(question)  # VisualFiles(html, png, html_url); None if no presentation
page = write_review_page(store, review)  # one page with every question of a review
```

`questionme.review.render.question_view(q)` includes a `"presentation"` key (format,
title, text, marked, sources) for anything that prints JSON.

## Where a question points

Every question also says where to look: the file and line, the page, the data series or
the repository it is about, most precise first:

1. the lines a code excerpt marks (`src/engine/signal.py, line 14`),
2. the places the question names, with or without a picture: the model adds
   `"points_at": [{"ref": "tool:<call id>", "quote": "the line it is about"}]` and code
   keeps a point only when the ref is one of the review's own reads and the quote is found
   in it (`Question.points`; dropped ones are logged as `points_dropped`),
3. the data its picture shows,
4. the sources of the evidence it cites (a GitHub file, a FRED or BLS series, a Federal
   Register document, an SEC filing, a connected site's page or tool read),
5. what was reviewed.

Places come only from locators QuestionMe itself read (never from text a model wrote),
and every link is built by `questionme.present.where` from that locator: `https://` pages
(GitHub at the line, FRED, BLS, the Federal Register, the SEC, connected sites), `file://` for
files on this computer, and an editor link (`vscode://file/...:line`, or Cursor; the
`editor` display setting) that opens a local file at the line. A link that would carry a
password, a script or a control character is never made; a read with no page of its own
(a call to another MCP server) is shown as text.

| Surface | What you get |
|---|---|
| Local web page | "Where to look" under each question. Each place opens a context page (`/where/<question>/<n>`): the lines around the marked ones, read again at the revision the review read (through the same allowlisted, read-only local connectors a review uses, so nothing outside your settings is read), the editor link, the page link, and what the review read there |
| CLI | `questionme questions`, `questionme review` and `questionme show` print "where to look:" with `path:line` (terminals open it at the line) or the link |
| MCP | every question view has `where`: kind, label, locator, url, path with line, lines, revision, why, and `editor_url` |
| Digest and notification files | "Where to look:" with up to three places as Markdown links and the local `path:line` |
| Saved pages (`questionme show --open`) | "Where to look" with direct links, including `file://` (a page opened from disk can follow them) |

## Exporting questions

`questionme export-questions` (and the Export links on the web page and in the Mac app)
writes questions to a file: `md` (the default), `pdf`, `json` or `html`. Every format holds
the whole question: its id, severity, status, labels, topics, what it is about, why it
matters and what would resolve it, its presentation (tables and grids as tables with the
marked cells, code with its marked lines, charts, timelines and diagrams by their text
version, and as pictures in PDF and HTML), figures, where to look (links, `path:line`, and
the lines around the ones it points at, read through the allowlisted local connectors),
what was checked first, why it asks you, and the evidence it rests on with quoted excerpts.

- **Markdown** follows the display language and is written for a person or Claude to read
  top to bottom: a contents list, then each question, and how to answer one
  (`questionme respond <id> ...`). Text a model wrote or a source said is escaped, so it
  cannot start a heading, list, quote or code block, or add HTML.
- **PDF** (A4) embeds DejaVu Sans and an installed Chinese font (the charts' fallbacks), with
  a bookmark per question; web pages are links, local files are paths.
- **JSON** is always English: the MCP server's question view, plus `about`, times, the
  evidence and your last response.
- **HTML** is a saved page like `questionme show --review`, with pictures and no scripts.

Choose questions by naming them (numbers from `questionme questions`, ids or unique parts),
or with `--status` (open by default; `all`), `--review`, `--target`, `--min-severity` and
`--sort` (`serious`, `newest`, `target`, `topic`, as on the page). `--out` names the file
(its extension picks the format) or a folder; `--out -` prints Markdown, JSON or HTML;
without it the file goes to your Downloads folder. Files are written readable only by you,
and a path inside a git working tree is refused unless that repository ignores it
(`--allow-git` overrides). `--no-lines` leaves the local file lines out. Exporting never
calls a model.

## Adding a format

Subclass `questionme.present.formats.base.FormatHandler`, set `name`, `label`, `when`,
`request_help`, `request_model` and `spec_model`, implement `resolve`, `describe` and
`draw` (and `html` if a native HTML form reads better), then call `register(handler)`.
The ask step offers every registered format to the model. A stored question whose format
is not registered still shows its description.
