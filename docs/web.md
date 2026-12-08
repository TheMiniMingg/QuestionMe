# Local web page (optional)

```sh
questionme open           # opens the page; starts it in the background if needed
questionme web            # runs it in this terminal, prints a link and opens it
questionme web --no-open --port 8765
```

`questionme open` returns at once. It reuses a page that is already running, or starts one
that stops by itself after 30 minutes without use. On macOS with `terminal-notifier`, a
click on a QuestionMe notification runs it, so a question is one click from its buttons.

A page on your own computer for reading your questions and responding to them. It shows:

- **Open questions**, most severe first, with what was already checked and why the
  question needs you. **Sort:** switches to newest first, by what each is about, or by
  topic (with a heading per group); the order picked is marked and kept as you move
  between questions. On a wide window the list sits beside the question you picked;
- **Reviews**, each with the findings it settled itself and the questions it asked;
- the question formats from [question-formats.md](question-formats.md): charts and
  diagrams as embedded pictures, tables and code excerpts with the problem marked.
- **Where to look** under every question: the file and line, page or data series it is
  about, most precise first. Each opens a page with the lines around the marked ones (as
  the review read them), the link to the page, an editor link at the line, and what the
  review read there. Pick the editor (VS Code, Cursor or none) in Settings. See
  [question-formats.md](question-formats.md#where-a-question-points).
- Which pack check raised a question, with what it looks for.

Every question has the same responses as `questionme respond`: addressed (no action),
addressed (needs work), good question, later, dismiss (with an optional reason), and a
written answer. Where Claude proposed a response through the MCP server, you can accept it
as your own. Responses from the page are your own taps.

**Export** links download questions as a file: **Export this question** on each question's
first line (Markdown, PDF, JSON), **Export all** above the list in the order shown (also
HTML), and on a review's page its questions. `/export` makes the file from what the
database holds (no model, no cost) and sends it as a download; inside the Mac app the app
asks where to save it. `questionme export-questions` does the same from the terminal
(`--out -` prints Markdown or JSON); see [question-formats.md](question-formats.md#exporting-questions).

**Help** (`/help`, in the header) is the manual, the same one as the Mac app's Help: the
whole workflow, setting up, costs, each command, tips and what to do when something goes
wrong, with an **English** and a **简体中文** tab, contents and a search. Inside the Mac app
the page leaves it out of its header: the app's own sidebar has Help.

**Problems and learning** (`/learning`, in the header) does the rest of what the command
line does for the success measures:

- **Log a problem QuestionMe should have caught** (`questionme problem log`): what went
  wrong, more detail, how bad, and which folder, repository or page it was in. The list
  below then shows earlier questions that may have named it; **This one named it** or **No
  earlier question named it** records which (`questionme problem link`), and **Accept the
  proposed link** accepts one Claude proposed. `questionme stats` counts them.
- **Changes the monthly learning report proposes** (`questionme learning approve` and
  `reject`): approve or reject each, with an optional reason. An approved change applies at
  once when its topics' exams have passed on your model; otherwise it waits under
  **Approved, waiting for their exams**, and **Apply the ones whose exams passed** applies it
  once they have (`questionme learning apply`). **Decided earlier** lists past decisions,
  with **Undo** for an applied change (`questionme learning revert`). The home page says
  when some wait.

When the review model has passed no topic's exam yet, the empty home page says that reviews
can only ask about missing context until the exams are taken (`questionme exams run`).

## Language and look

Every page's header has a one-click language switch (**EN / 简体中文**), light, automatic
and dark themes, **A− / A+** for text size and a **⚙ Settings** link. Settings has fonts,
line spacing, card spacing, page width, high contrast, the editor file links open in and
the language new questions are written in, with a live preview. The same settings work from the command line with
`questionme settings`. See [display-and-language.md](display-and-language.md).

## Safety

- It listens on `127.0.0.1` only and refuses to start on any other address.
- The printed link carries a random session token. Without it, nothing loads. Do not
  share the link; stop the page with Ctrl+C and the token is gone. While the page runs,
  the link is kept in `web.json` in the data folder (readable only by you) so
  `questionme open` can reuse it; the file is removed when the page stops.
- Every form carries a second random token, and requests must name the local host, so
  another website cannot submit responses or reach the page through DNS tricks.
- The page runs no scripts and loads nothing from the network. Its Content Security
  Policy forbids both, and every value is escaped. Pictures are `data:` images.
- Nothing about your questions is written to the terminal.
