# Audit: Simplified Chinese and every screen (2026-12-04)

One of the parallel audit threads MiniMe asked for after the Chinese update (five rounds over
the whole repository). This one covers Simplified Chinese and all the UI: the local web page,
terminal output, the morning digest, Mac notifications and the display settings (font, size,
spacing, dark mode, phone width). MiniMe's top concern: they have never seen a Chinese
question, so Chinese questions (model-written ones, pack judgement questions, broker trade
questions, and charts and tables with Chinese labels) must not be broken and must read
naturally.

Method: real reviews were run end to end with the scripted mock model (no keys), the real
topic packs and the real calculations, against a fake engine with prices, fills, events and
code, so every question format appears. The mock's Chinese answers are written the way the
ask step's language rule tells a model to write them; everything else on the card is what
QuestionMe's own code puts there. Every trade question kind was recorded from the broker
test scenarios. Pages were rendered in Chromium and read; a scanner pulls the visible text of
each Chinese page (with every "Already checked" and "Text version" opened) and lists English
words outside ids, tickers, paths and code names. Screenshots are in the project's
`ui-screenshots/audit-5-rounds/` folder.

## Round 1

### Fixed

**High**

- *A Chinese question that named a month or a time was thrown away.* The numbers check read
  "9 月份" (September), "11 月 5 日" and "下午 4 点" as quantities no calculation produced and
  dropped the question; the same question in English ("September") passed. Chinese dates and
  clock times are now treated like English ones. Durations ("3 个月"), tenors ("3 月期"),
  index points ("下跌 50 点") and line numbers still count as numbers.
- *English sentences inside Chinese cards.* "Why it asks you" joined the model's Chinese
  note and reason with English ("… Only the user can answer because: …"); a premise the model
  left out was filled with the hypothesis in English ("假如以下情况属实：Live win rate is far
  below…"); "Already checked" listed code-written English lines with the raw inputs and
  outputs of each calculation as JSON (up to 1,000 characters). Text written by a step that
  has no language rule is no longer shown on a Chinese card: the note is joined in Chinese,
  the premise and "why it asks you" fall back to Chinese sentences, and each check is one
  short line ("运行了经过测试的计算 options.scenario_grid。", "读取了 …/fills.json。"). In
  English, the line keeps its wording without the JSON dump.

**Medium**

- *Stray spaces between Chinese words.* Templates space their placeholders for a date or a
  ticker, so a value ending in Chinese left gaps: "看跌期权 成本为", "美东时间 晚 15 分钟",
  "回测 与 实盘 的对比". A single space between two Chinese characters is now removed from
  every translated string (wider gaps that line up columns are kept). Trade question times
  read "2026-12-01 09:45（美东时间），你买入…".
- *The plan-and-fill comparison showed English rows and words* (strike, quantity, cost, buy,
  put). A comparison can now name its rows and words for readers without changing the data;
  the trade check names them in the question's language (行权价, 数量, 成本, 买入, 看跌).
  "differs" and "same" are translated.
- *Wrong or awkward Chinese in trade questions.* Paying above the plan's range said the
  trade "少了 $14.00" (got $14 less) and is now "多付了"; a sale below the range "少收了";
  "（你多了 100%）" read as if the plan were larger and is now "（实际多出 100%）"; "都有一方
  让钱承担了风险" did not make sense and now reads "都有钱押在其中一方上，承担着风险"; the
  figure "相对计划少得的金额" is "相对计划的损失".
- *Chart dates.* Chinese ticks showed "06月"; they show "6月". The corner label named the
  last tick's month for data spanning several months ("2026年10月" on a June to September
  chart, "2026-Oct" in English); it now shows only the year unless every point is in one
  month.

**Low**

- A table's column list in the text version used an English comma in Chinese (now "、").
- A chart's text version repeated the axis name when the series already had it
  ("FAKE 收盘价（收盘价）").

### Left to other threads

The formats thread (#82) translates the comparison's "Difference" header and the worked
example's "Input"/"Output" labels, removes the title drawn twice above a picture and names
formats in the text version; those were found here too and are not changed twice.

### Still open after round 1

- A topic pack's own finding ("已查明：Of 3 inputs, 1 became available after…") is still
  shown in English on a Chinese card and in the review's findings list. Round 2 translates
  the 357 finding patterns.

## Round 2

### Fixed

**High**

- *Every topic-pack finding was English on a Chinese card.* A pack check states what its
  tools established with an English pattern, and that text was shown as "已查明：Of 3
  inputs, 1 became available after…" under "Already checked", in the review's findings list
  on the web page and in `questionme reviews <id>`. All 357 patterns now have a Chinese
  version (`i18n/zh_cn_findings.py`, keyed by the English pattern like the interface
  catalog). The stored finding stays English, because the review and the model read it; at
  display time the English sentence is matched back to its pattern and the Chinese pattern is
  filled with the same values. Numbers are never rewritten; yes/no/not measured become
  是/否/未测量, and the fixed choices of the 23 text facts (long/short, real/nominal,
  announced/final...) are named in Chinese. A test fails when a check's English wording
  changes without its translation.

**Medium**

- *Tables and worked examples showed code field names* (fill_price, model_price, worst,
  spot) as headings in a Chinese question. Like the comparison in round 1, a table can now
  name its columns and a worked example its inputs and outputs for readers (`labels`), and
  the format menu the model reads asks for names in the question's language. The data and
  every check on it keep the field names.

**Low**

- The terminal's "already checked" line joined full sentences with "。；" (and ".; " in
  English); each item now drops its own full stop before the join.

### Seen and left as they are

- A plan source's own reason for blocking a plan is shown as the source wrote it, in
  brackets ("（an Owner set this name to avoid）"): it is quoted data, like a fetched file.
- Calculation and input names in brackets inside a model's question (earnings_date) are
  code names, kept on purpose.

### Still open after round 2

- The web page answers an unknown address with a bare "找不到该页面。" and no way back
  (both languages). Round 3, with the terminal, digest and notifications.

## Round 3

Terminal commands (`questions`, `reviews`, `show`, `respond`, `doctor`, `schedule status`,
`digest --now`, `info`, `costs`, `caps`, `settings show`, `trades status`, `problem list`),
the morning digest file and every desktop notification text were read in Chinese.

### Fixed

**Medium**

- *Times inside brackets read "（2026-12-02 09:00（美东时间））".* Eastern Time is now named
  first, as Chinese names a time zone ("美东时间 2026-12-02 09:00"), in trade questions,
  scheduled-run times and the schedule list ("交易日美东时间 08:45；下次：美东时间 12月4日周五
  08:45"). A day reads 12月4日周五 everywhere (it was sometimes 12月4日 周五).
- *"Problem" was written 问题, the word for a question,* in notifications and labels: a
  scheduler failure ("调度程序出现 2 个问题"), a failed review ("评审出现问题"), data
  problems ("数据问题") and a finding's meaning ("问题已证实" next to the 问题 list). They
  are now 故障, 评审出错, 数据异常 and 已证实存在隐患 / 已核查，不构成隐患, as the house rule
  already did for logged problems (事件).
- *The web page's error answers were bare text*: an unknown address or review showed only
  "找不到该页面。" with no way back, and a refused request showed backticks as text. A
  missing page now has the usual page with its links; a refusal is a small page in the
  saved theme and language, with commands in code style.

**Low**

- A trade question's figure read "相差（%） 100%"; it is now "与计划的规模相差 100%" (the
  value already carries the percent sign; in English "Size difference").
- An urgent notice's title joined "QuestionMe" with an English colon in Chinese.

### Seen and left as they are

- `questionme info` lists the database's table names (targets, reviews…) and `costs` the
  review step names (ask, evaluate…): they are names in the data, like ids.
- Commands, settings keys and values (`font-size`, `comfortable`) stay as typed.

## Round 4

Display settings: every page (open questions, reviews, a review, settings, a missing page)
was checked for content wider than the window at 320, 390 and 1280 pixels, in both
languages, with the largest text (24px), the widest line spacing (2.4), the full page width,
the monospaced font and details opened, and again with the smallest text, compact cards, the
narrow width, the serif font and high contrast. No page is wider than the window at any of
them. Question cards were then looked at on a phone in dark mode with high contrast.

### Fixed

**Medium**

- *Tables broke words and dates apart on a phone.* A table squeezed every column to its
  narrowest, so headings read 编/号, 成交/价, 成交时/间 one or two characters per line, dates
  broke as "2026-/11-02", and a grid's corner read 天/数/\/价/格 down the cell. Short cells
  and headings now stay on one line and the table scrolls sideways (it already could); only
  cells longer than 24 characters wrap.
- *The answer and dismiss boxes cut off their hint on a phone* ("为什么这是个不好的问题？（可"),
  worse with larger text. The button now moves under the box when the box would be too
  narrow, so the hint is shown in full.

### Seen and left as they are

- A long source path wraps inside its line on a phone (…/fills.jso / n), since it has no
  space to break at.
- Font choices already end in Chinese fonts (PingFang SC, Songti SC, Noto…) and the charts
  in installed Chinese fonts, so each choice changes Chinese text too.


## Round 5

The final sweep covered both languages on main, rebased to include what the other audit
threads had added since round 1:

- the formats audit's "where to look" links and the page for each place (#88);
- the roadmap audit's review preview and pack switches (#83, #97);
- the cost audit's spend-limit messages (#84, #87, #91, #94).

Fresh sample reviews and every trade question kind were generated in each language. Each
page was then scanned twice: the Chinese pages for English, and the English pages for
Chinese. Every terminal command a reader sees was also run in Chinese:

- caps, costs, settings and reviews;
- digest, stats, info, pause and resume;
- schedule and trades status;
- thresholds, examples, show and questions.

### Fixed

**Medium**

- *`questionme show` on a question with no picture never printed the question.* It printed
  only "This question is plain text; it has no picture." and where to look. It now prints
  the question first, as it does for a question with a picture.
- *`questionme examples` and `examples answers` were English to a Chinese reader.* This
  covered each example's name and summary and every planted issue. Each example file now
  has a `[translations.zh-CN]` table, and each planted issue has one too. The intent and
  angle stay English, because they go to the model.

**Low**

- *The "where to look" list on the web page put half-width brackets around a Chinese
  role,* as in "fakestreet: engine() (评审对象)". The formats audit fixed this at the same
  time (#96), so it now reads "（评审对象）", as the terminal already did. This round adds
  the test.
- *A missing "where to look" page answered with a bare line.* It is now the usual missing
  page, with the links back, in the saved language and look.
- *A trade against a signal cited the signal with a half-width colon,* as in
  "…发出的看跌信号: Trend turned down". The signal's own words now follow a Chinese colon.
- *The monthly learning report read "每月 1 日 18:00（美东时间）"*, while every other job
  names Eastern Time first. It now reads "每月 1 日美东时间 18:00". Another time zone keeps
  its space: "每月 1 日 Europe/London 18:00".

### Seen and left as they are

- The English sample review kept 2 of its 5 questions; this was not a QuestionMe fault.
  The sample's scripted model gave three hypotheses the same English question, and the
  novelty gate dropped the copies, as it should. The code before round 1 does the same.
  The sample now gives each hypothesis its own question, and both languages show 5 of 5.
- `--help` text stays English, like the commands themselves.
- A plan's or signal's own words are quoted as written, in English ("Trend turned down").
- English pages show no Chinese. The only Chinese is the font previews in Settings
  ("Aa 汉字 123"), which are there on purpose.

### Where the five rounds leave Chinese

- Model-written questions, pack judgement questions and their findings are in Chinese, and
  so is every trade question kind.
- Every question format (chart, table, comparison, worked example, price-by-days grid,
  timeline, diagram and code) has Chinese labels and headings.
- Dates and Eastern Time read the Chinese way.
- Pages hold together at phone width, in dark mode and with the largest text.
- The examples and the terminal commands a reader sees are in Chinese.
- English-only on purpose: `--json`, what the MCP server sends to Claude, PR check
  comments, model-facing text, and ids, paths, tickers and commands.
