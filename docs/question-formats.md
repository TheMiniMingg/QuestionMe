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
| `code` | a line of code or a diff | line numbers |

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

## Adding a format

Subclass `questionme.present.formats.base.FormatHandler`, set `name`, `label`, `when`,
`request_help`, `request_model` and `spec_model`, implement `resolve`, `describe` and
`draw` (and `html` if a native HTML form reads better), then call `register(handler)`.
The ask step offers every registered format to the model. A stored question whose format
is not registered still shows its description.
