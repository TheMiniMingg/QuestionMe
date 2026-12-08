# Export questions audit

The user asked on 2026-12-08 to export questions as PDF, Markdown or other files, so that
they can hand them to Claude to read and address, and added that the export belongs on the
question's own page. The export is `src/questionme/present/export.py` (one document, then
Markdown, JSON or HTML) and `export_pdf.py` (the PDF), the web page's Export links and
`/export`, `questionme export-questions`, and in the Mac app the Export links (a save panel)
and File > Export Open Questions (⌘E). It reads the store only: no model, no cost.

## What was checked

Every format was made from a store holding one question of each presentation (chart, table,
comparison, timeline, diagram, worked example, code) and a plain one, in English and Chinese,
and from a copy of a real Mingstreet question (a CRWV put spread with a marked table row).
The PDFs were drawn to pictures and read page by page; the web page was drawn in Chrome at
the width of the app. 56 questions export in 0.3 s (Markdown), 3.9 s (PDF, 290 KB) and
1.6 s (HTML). Tests refuse any model client while exporting.

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | `questionme export` already makes the data backup (a zip): the new command clashed with it. | High | The command is `questionme export-questions`; a test fails if two commands share a name, and `export` stays the backup. |
| 2 | Chinese PDFs drew some Latin words as other letters (`QuestionMe` came out as "V-P12/076P", larger). fpdf2 2.9 sets the font inside a line's own `q…Q` block when the line switches to the Chinese font, then takes it as still set after the `Q`. | High | Every line states its font again (`_Pdf._render_styled_text_line`). A test draws Chinese and Latin lines in turn and reads the text back. |
| 3 | PDF tables gave every column the same width, so an id such as `CRWV-P-12/07/26-11:09` or a time was cut across lines while a row-number column took as much room. | Medium | Columns take what their cells need; when that is more than the page, only the widest are narrowed, never below their longest word while that fits, and English tables wrap between words. The test checks the id is never cut. |
| 4 | Markdown escaped too much for a reader (every `&`, `>` and backslash), and lines a model indented turned into code blocks. | Medium | Only what could change the structure is escaped: a line start that would make a heading, list, quote, rule or fence, and a `<` that could open a tag. Leading spaces are dropped. Tests feed model text that tries each. |
| 5 | A link label or address with `]`, `(` or spaces broke the Markdown link. | Low | Labels escape brackets; addresses percent-encode brackets and spaces. |
| 6 | The pack check's title was written into exports where the page itself does not show pack text (private packs). | Medium | The title follows `shows_pack_text()`, as on the page. |
| 7 | Charts in the PDF showed their title twice (in the picture and above it). | Low | PDF pictures are drawn without the title (`render.png(titled=False)`). |
| 8 | The PDF did not say its language, so readers could pick the wrong voice or font. | Low | `zh-CN` or `en`. |
| 9 | The Mac app opened the save panel from inside the web view's navigation callback. | Medium | The callback cancels the navigation and opens the panel on the next turn of the main loop, modally. |
| 10 | On the Mac, the Chinese font picked was a PostScript (CFF) face (Hiragino Sans GB); fpdf2 embeds those with their own character map, and pypdf (which tools that read PDFs for a model use) read every Chinese character back with a NUL before it. | Medium | A TrueType Chinese font is preferred (Heiti, Songti, Arial Unicode on a Mac); a PostScript one is used only when there is no other. A Mac test checks the face is TrueType. |
| 11 | Checked: the export is on each question's own card (Markdown, PDF, JSON) and the list ("Export all", in the order shown) and a review's page; the file goes to Downloads, never inside a git working tree unless the repository ignores it (`--allow-git` to override); files are 0600 and written atomically; JSON is English; Markdown, PDF and HTML follow the display language; ids, commands and paths stay as they are in Chinese; the Help manual (both languages), README, docs and the command list name the new command. | None | |
