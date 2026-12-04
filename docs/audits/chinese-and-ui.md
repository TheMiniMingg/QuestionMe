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
