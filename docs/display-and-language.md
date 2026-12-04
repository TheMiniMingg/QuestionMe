# Display and language

QuestionMe speaks English (the default) and Simplified Chinese (简体中文). The local web
page also lets you choose its font, text size, line spacing, theme and width.

> 简体中文：在网页右上角点“简体中文”即可切换语言，或运行
> `questionme settings set language zh-CN`。网页、晨报、通知、命令行和设置都会使用中文；
> 新问题默认也用中文书写。

## The quickest way

Every page of `questionme open` has these in its header, each one click:

- **EN / 简体中文** switches the language of the page, the morning digest, notifications and
  the command line.
- **☀ / ◐ / ☾** sets light, automatic (follows your computer) or dark.
- **A− / A+** makes the text smaller or larger.
- **⚙ Settings** opens every choice, with a live preview: the page restyles as you pick,
  and **Save** keeps it.

## Every setting

| Setting | Choices | Default |
|---|---|---|
| `language` | `en`, `zh-CN` | `en` |
| `question-language` | `auto` (same as `language`), `en`, `zh-CN` | `auto` |
| `theme` | `system`, `light`, `dark` | `system` |
| `font` | `system`, `serif`, `rounded`, `legible`, `mono`, `custom` | `system` |
| `custom-font` | a font installed on your computer, such as `Avenir Next` or `LXGW WenKai` | none |
| `font-size` | 12 to 24 pixels | 15 |
| `line-height` | 1.2 to 2.4 | 1.5 |
| `density` | `comfortable`, `compact` (less space between cards) | `comfortable` |
| `width` | `narrow`, `normal`, `wide`, `full` | `normal` |
| `high-contrast` | `on`, `off` (darker secondary text, stronger borders) | `off` |
| `expand-details` | `on`, `off` (open "Already checked" and "Text version" by default) | `off` |
| `editor` | `vscode`, `cursor`, `none` (the editor that "Where to look" links open a local file in, at the line) | `vscode` |

From the command line:

```sh
questionme settings                         # show them
questionme settings set language zh-CN      # also: zh, 中文, chinese
questionme settings set font-size 17
questionme settings set custom-font "LXGW WenKai"
questionme settings reset font-size         # one back to its default
questionme settings reset                   # all back (your language is kept)
QUESTIONME_LANG=en questionme questions     # one command in English
```

They are saved in `settings.json` in the data folder, under `display`. `questionme setup
--language zh-CN` sets the language during setup; on a computer set to Chinese, setup asks
once.

## What changes with the language

- **Translated:** everything you read on the web page, the morning digest and its health
  line, desktop notifications, the weekly and monthly reports, the confirmation form Claude
  shows when you answer a question through it, command-line messages (setup, `doctor`,
  `schedule status`, `watch`, `problem`, `exams`, backups and costs included). Severities,
  statuses, categories and topic names are shown in Chinese too. A problem you log is
  called 事件, so it never reads as 问题 (a question).
- **Never translated:** stored values (statuses, severities, topic and pack ids, check ids),
  command names, flags and their `--help` text, file paths and tickers. `--json` output is
  always English, text included, so scripts read the same thing in either language. A saved
  question means the same in both languages.
- **Written once:** a notice, a scheduled run's summary or a review's angle is written in
  the language set when it happens, and stays that way.
- **For Claude and for GitHub:** what the MCP server returns to Claude stays in English
  (Claude answers you in your own language), and PR check comments on GitHub are written
  in English, since other people read them.
- **Questions themselves:** the model writes new questions and findings in the
  `question-language` (by default, your interface language), using standard mainland
  finance terms (期权, 行权价, 隐含波动率, 最大回撤, 夏普比率...). Questions already asked stay
  as they were written. English prompts are unchanged, so choosing English changes nothing.
  The text version of a chart, table or diagram is written in the question's language too.
  Findings from a topic pack's own checks quote the pack's wording, which is English.
  The trade check ([docs/brokers.md](brokers.md)) uses no model: its questions are written
  from fixed sentences in the `question-language`, with the same figures in both languages.
  What your broker export or plan file says (a block reason, a skipped row) is quoted as
  written.
- QuestionMe's own checks on a question work on Chinese text too: numbers written in
  Chinese (百分之三十, 两倍, 五万美元) still have to come from evidence or a calculation,
  duplicates are recognised, vague groups ("多个模型", "一些交易") are sent back to be named,
  and instruction-like or copied text is refused.

## Fonts

Each font choice ends with Chinese fonts in the order a computer is likely to have them
(PingFang SC and Hiragino Sans GB on macOS, Microsoft YaHei on Windows, Noto Sans CJK SC and
WenQuanYi on Linux), so Chinese shows in a matching style. Pages are marked `lang="zh-CN"`
in Chinese, so browsers pick Simplified glyphs. Charts drawn as pictures use an installed
Chinese font for Chinese labels.

The page runs no scripts: the live preview is plain CSS, and every button is a small form.
A custom font name may use letters, digits, spaces and `. - + & '` only, so it can never
change the page's code.
