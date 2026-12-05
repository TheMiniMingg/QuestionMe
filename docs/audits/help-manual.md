# Help manual audits

The user asked on 2026-12-05 for a help and explanation manual under Settings in the Mac app:
the entire workflow, what each tool does, what QuestionMe can do, how to use it effectively,
costs, setting up and further explanations, with an English tab and a Simplified Chinese tab;
then for 3 audits while it is built. The manual is `src/questionme/help/` (one Markdown file
per language), the Mac app's Help (`macos/Sources/QuestionMe/HelpView.swift`, the text compiled
in as `HelpText.swift` by `macos/scripts/gen_help.py`) and the web page's `/help`.

## Round 1: is every fact true, and does every link and reader work?

Each claim in the English manual was checked against the code it describes: the labels of
every button and Settings part (Swift sources and the settings catalog), the keyboard
shortcuts, the light's states and buttons, the background jobs and their times
(`questionme schedule jobs`), each spending limit and the names `caps set` takes, the cost
table (docs/costs.md), the answers `respond` takes, the question labels and severities
(`schemas/question.py`), the examples' names, the data folder rule (`config/paths.py`), the
key errors setup prints, and the exams' one-time cost rules. The Swift code was read for
compile and layout problems, and CI's Mac build was read.

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | `HelpLink` clashed with SwiftUI's own `HelpLink` (macOS 14): the app did not compile. | High | Renamed `ManualLink`. |
| 2 | A link to a part of Settings that comes from the list of settings (Trade reading, Keys and tokens, Thresholds, What QuestionMe may read) landed at the top of Settings the first time, because that list loads only when Settings first opens. Watching's "Keys and tokens" link had the same problem. | Medium | The jump waits until the list has loaded. |
| 3 | The manual quoted the key error as "The provider did not accept the key."; the real message names the provider. A key in a shell variable such as `ANTHROPIC_API_KEY`, which is used before the keychain, was not mentioned. | Low | Quoted as "… did not accept the key.", with the shell-variable case, in both languages. |
| 4 | On the web page a search shows only the matching sections, so a link to another section led nowhere. | Low | During a search, section links open the whole manual at that section. |
| 5 | The Swift and Python readers of the manual were only compared by eye: a difference (a space where Chinese takes none, an item's continuation line) would show the app a different text than the page. | Medium | `gen_help.py` also writes how the Python reader reads each manual (each block's kind and text length); the app's tests read it with the Swift reader and compare. Swift tests also cover links, search, how a line is drawn (a section link stays `#id`, E*TRADE keeps its star), joins, add-ons and tables. |
| 6 | Checked: every command and option the manual names exists (a test walks the real command tree, nested groups too); both languages have the same sections in the same shape and the same commands; every in-app link names a real part; labels, shortcuts, light states, job times, limits, costs, answers, labels and severities match the code; no Mingstreet words; no exam file changed. | None | |

## Round 2: does it read well in both languages, and look right?

The Chinese manual was read in full against the English one and the app's own Chinese
labels (ZH.swift, the settings catalog's Chinese); the web page's HTML was read; CI drew the
Help window at three sizes in light and dark (every part in reach), the language round trip
(English, Chinese, English again: identical), the manual's pages in both languages, the
search and the window shown before setup, and those pictures were looked at.

| # | Finding | Severity | Fix |
| --- | --- | --- | --- |
| 1 | Before setup (Help in its own window), links into the window ("Settings › Spending") looked like links but did nothing: the window has no Settings yet. | Low | Before setup they are plain text; section links and web links still work. |
| 2 | The introduction says "pick a section under Contents", but the web page's list of sections had no "Contents" label. | Low | Labelled (目录 in Chinese). |
| 3 | The English said a fifth of a review's budget is kept for writing its questions; the code keeps a fifth of the money and of the time (the Chinese already said both). | Low | "a fifth of its money and time". |
| 4 | Scan's line at the bottom now also warns when picks would go over the daily limit of scheduled reviews or what is left of the monthly limit (Scan's own audit); the manual did not say so. | Low | Added, in both languages. |
| 5 | Checked: Chinese labels match the app's (问题, 关注, 设置, 帮助, 评审内容…, every Settings part, Webull's fields), house terms (评审, 结论, 晨报, 能力测验, 事件, 花费上限; 问题 only for questions), tables wrap inside their columns in both languages, long commands wrap, the sheet's Done button, search results, and that an add-on's text can only link to sections and web pages (file: and other schemes do nothing) and is escaped on the web page. | None | |
