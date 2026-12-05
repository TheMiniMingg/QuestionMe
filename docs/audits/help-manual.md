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
