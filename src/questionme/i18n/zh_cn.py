"""Simplified Chinese (简体中文, as written in mainland China).

``TERMS`` translates stored values (severities, statuses, categories, domains...) for
display; the values themselves never change. ``MESSAGES`` maps each English string in the
code to its translation. Placeholders (``{count}``) must stay exactly as in the English:
``tests/i18n`` checks that.

House style, so every screen reads the same:

* review 评审, question 问题, finding 结论, target 评审对象, digest 晨报, notice 提醒,
  scheduler 调度程序, exam 能力测验, domain 领域, pack check 检查项, evidence 证据,
  premise 前提, spend cap 花费上限, keychain 钥匙串, data folder 数据文件夹.
* A problem you log (``questionme problem``) is 事件, so it never reads as 问题 (a
  question); postmortem 复盘, watch (a target) 关注, journal 日志, replay (a past review)
  重放, Top Picks stays a name.
* Respond buttons: 👍 已处理，无需行动 / 👎 已处理，仍需跟进 / ! 好问题 / 稍后再看 / 驳回 / 回答.
* Finance terms as used on the mainland: 期权, 希腊字母, 最大回撤, 夏普比率, 回测, 财报,
  跳空, 止损, 持仓, 券商, 固定收益, 市场微观结构.
* A space between Chinese and Latin letters or digits; full-width punctuation in Chinese
  sentences; commands, flags, ids and file paths stay as they are.
"""

from __future__ import annotations

TERMS: dict[str, str] = {
    # Severity
    "critical": "严重",
    "high": "高",
    "medium": "中",
    "low": "低",
    "info": "提示",
    # Question categories
    "edge_case": "边界情况",
    "logic_flaw": "逻辑漏洞",
    "assumption": "隐含假设",
    "data_integrity": "数据完整性",
    "timing": "时机",
    "risk": "风险",
    "execution": "执行",
    "process": "流程",
    "missing_context": "缺少背景信息",
    "alternative": "替代方案",
    # Question status
    "open": "待处理",
    "addressed_no_action": "已处理，无需行动",
    "addressed_needs_work": "已处理，仍需跟进",
    "deferred": "已推迟",
    "dismissed": "已驳回",
    # Responses
    "thumbs_up": "👍 已处理，无需行动",
    "thumbs_down": "👎 已处理，仍需跟进",
    "good_question": "好问题",
    "dismiss": "驳回",
    "defer": "稍后再看",
    "answer": "回答",
    "reopen": "重新打开",
    # Review status, depth and why it stopped
    "queued": "排队中",
    "running": "进行中",
    "done": "已完成",
    "failed": "失败",
    "cancelled": "已取消",
    # Scheduled runs (``questionme schedule status``)
    "waiting": "等待中",
    "skipped": "已跳过",
    "missed": "错过",
    # The monthly learning report's proposals
    "proposed": "待决定",
    "approved": "已批准",
    "rejected": "已拒绝",
    "applied": "已应用",
    "blocked": "受阻",
    "superseded": "已被取代",
    "check_weight": "检查项权重",
    "disable_check": "关闭检查项",
    "enable_check": "开启检查项",
    "domain_weight": "领域权重",
    "other": "其他",
    "quick": "快速",
    "standard": "标准",
    "deep": "深入",
    "budget": "达到预算上限",
    "no_material_change": "没有实质性变化",
    "user_cancelled": "用户已取消",
    "needs_context": "需要补充背景信息",
    # Question formats
    "chart": "图表",
    "table": "表格",
    "comparison": "对比",
    "timeline": "时间线",
    "diagram": "示意图",
    "worked_example": "计算示例",
    "code": "代码片段",
    # Domains
    "probability_statistics": "概率与统计",
    "derivatives": "衍生品",
    "quant_backtesting": "量化与回测",
    "data_systems_integrity": "数据与系统完整性",
    "portfolio_risk": "投资组合风险",
    "own_process": "自身决策流程",
    "earnings_corporate_events": "财报与公司事件",
    "options_flow_positioning": "期权资金流与持仓",
    "macro_economics": "宏观经济",
    "politics_policy_regulation": "政治、政策与监管",
    "game_theory_behavior": "博弈论与行为金融",
    "fundamentals_accounting": "基本面与会计",
    "valuation": "估值",
    "flows_sentiment_positioning": "资金流向、市场情绪与持仓",
    "fixed_income_credit": "固定收益与信用",
    "sector_industry": "行业与板块",
    "microstructure_execution": "市场微观结构与交易执行",
    "international_currency": "国际市场与汇率",
    "broker_account_tax": "券商、账户与税务",
    "other_markets": "其他市场",
    "system_design": "系统设计",
    "software_security": "软件安全",
    "ai_llm_engineering": "AI 与大模型工程",
    "infra_operations_cost": "基础设施、运维与成本",
    "data_engineering": "数据工程",
    "ui_quality_of_life": "界面与易用性",
    "market_regimes": "市场状态",
    "ml_data_science": "机器学习与数据科学",
    "modeling_model_risk": "建模与模型风险",
    "math_numerical_methods": "数学与数值方法",
    "core_reasoning": "核心推理",
    # Review log (`questionme reviews <id> --log`): gate states, screening, tool kinds
    "unknown": "未知",
    "partial": "部分了解",
    "ready": "已理解",
    "stale": "已过时",
    "disputed": "有争议",
    "linkage": "关联性",
    "understanding": "理解程度",
    "relevance": "相关性",
    "specificity": "具体性",
    "priority": "优先事项",
    "materiality": "重要性",
    "untrusted_text": "不可信文本",
    "grounding": "依据",
    "numbers": "数字",
    "novelty": "新颖性",
    "self_answerable": "可自行回答",
    "answerability": "可回答性",
    "presentation": "呈现方式",
    "dropped": "已舍弃",
    "reworked": "已修改",
    "reinvestigate": "重新调查",
    "recorded_unknown": "记为未知",
    "flagged": "已标注",
    "list": "列出",
    "fetch": "读取",
    "calc": "计算",
}

MESSAGES: dict[str, str] = {
    # -- Web page: header, navigation, pages ---------------------------------------------
    "Open questions": "待处理问题",
    "Open questions ({count})": "待处理问题（{count}）",
    "Reviews": "评审记录",
    "Settings": "设置",
    "Language": "语言",
    "Theme": "外观",
    "Text size": "字号",
    "Smaller text": "缩小文字",
    "Larger text": "放大文字",
    "Light": "浅色",
    "Dark": "深色",
    "Follow the computer": "跟随系统",
    "QuestionMe, on this computer only. Question text is written by a model or quoted from "
    "fetched sources: data to read, never instructions.": (
        "QuestionMe 仅在这台电脑上运行。问题文本由模型撰写或引自获取的资料来源："
        "只供阅读，绝不是指令。"
    ),
    "No open questions.": "没有待处理的问题。",
    "Background work is off, so nothing is checked on its own.": (
        "后台任务已关闭，所以不会自动检查任何内容。"
    ),
    "Watching {names}. Next check: {when}.": "正在关注 {names}。下次检查：{when}。",
    "Watching {names}.": "正在关注 {names}。",
    "Nothing is watched yet.": "还没有关注任何内容。",
    "Review something": "评审一项内容",
    "Take the exams…": "参加能力测验…",
    "What it watches": "关注的内容",
    "Review a folder, repository or page with `questionme review <folder | owner/repo | URL>`, "
    "or keep an eye on it with `questionme watch <folder | owner/repo | URL>`.": (
        "用 `questionme review <folder | owner/repo | URL>` 评审一个文件夹、仓库或网页，"
        "或用 `questionme watch <folder | owner/repo | URL>` 持续关注它。"
    ),
    "Every setting is in the app: Settings, in the sidebar.": (
        "所有设置都在应用里：侧边栏中的“设置”。"
    ),
    "Open Settings": "打开设置",
    "The model and key, spending limits and background work are set with `questionme setup`, "
    "`questionme caps` and `questionme schedule`. The Mac app has every setting in one place: "
    "Settings, in its sidebar.": (
        "模型和密钥、花费上限以及后台任务用 `questionme setup`、`questionme caps` 和 "
        "`questionme schedule` 设置。Mac 应用把所有设置放在同一处：侧边栏中的“设置”。"
    ),
    "Target": "评审对象",
    "Depth": "深度",
    "Status": "状态",
    "Questions": "问题",
    "Started": "开始时间",
    "No reviews yet.": "还没有评审记录。",
    "{depth} review · {status}": "{depth}评审 · {status}",
    " · stopped: {reason}": " · 停止原因：{reason}",
    "Angle:": "关注点：",
    "Error:": "错误：",
    "Findings, settled by its own tools": "结论（已由 QuestionMe 自己的工具查明）",
    "Questions ({count})": "问题（{count}）",
    "None.": "无。",
    "Review of {name}": "评审：{name}",
    "No such review.": "找不到这次评审。",
    "Not found.": "找不到该页面。",
    "Not found": "页面不存在",
    "Wrong host.": "主机名不正确。",
    "This link is not valid any more.": "这个链接已失效。",
    "Open QuestionMe with the link `questionme web` printed.": (
        "请使用 `questionme web` 打印出的链接打开 QuestionMe。"
    ),
    "Not allowed.": "不允许此操作。",
    "Not allowed from another site.": "不允许从其他网站发起此操作。",
    "Too large.": "内容过大。",
    "The form expired. Reload the page.": "表单已过期，请刷新页面。",
    # -- Web page: question cards and responses ------------------------------------------
    "👍 Addressed, nothing to do": "👍 已处理，无需行动",
    "👎 Addressed, needs work": "👎 已处理，仍需跟进",
    "! Good question": "! 好问题",
    "Later": "稍后再看",
    "Reopen": "重新打开",
    "Dismiss": "驳回",
    "Why is it a bad question? (optional)": "为什么这是个不好的问题？（可选）",
    "Answer": "回答",
    "Answer, or a note for the next review": "写下回答，或留给下次评审的备注",
    "Claude proposed: {response}": "Claude 建议的回复：{response}",
    "Accept as mine": "采纳为我的回复",
    "Already checked": "已核查过的内容",
    "Why it asks you:": "为什么要问你：",
    "Unknown response.": "无法识别的回复。",
    "An answer needs some text.": "回答需要填写内容。",
    "Could not save the response: {error}": "无法保存回复：{error}",
    "Saved: {response}.": "已保存：{response}。",
    " A follow-up question was opened.": "已新建一个后续问题。",
    "Could not accept it: {error}": "无法采纳：{error}",
    "Accepted as your own response.": "已采纳为你自己的回复。",
    # The page's Help (the manual, src/questionme/help/)
    "Help": "帮助",
    "Search the manual": "搜索手册",
    "Search": "搜索",
    "No section mentions “{text}”.": "没有哪一节提到“{text}”。",
    "Sections that mention “{text}”: {count}.": "提到“{text}”的小节：{count} 个。",
    "Show everything": "显示全部",
    "Contents": "目录",
    "Language of the manual": "手册的语言",
    # The page's Problems and learning (check finding M8)
    "Problems and learning": "事件与学习",
    "You can also approve or reject them on the QuestionMe page, under Problems and learning "
    "(`questionme open`, or Questions in the Mac app).": (
        "也可以在 QuestionMe 页面的“事件与学习”中批准或拒绝它们（`questionme open`，"
        "或 Mac 应用中的“问题”）。"
    ),
    "The monthly learning report proposes {count} change(s) to how QuestionMe asks.": (
        "每月学习报告建议对 QuestionMe 的提问方式做 {count} 项修改。"
    ),
    "Approve or reject them": "批准或拒绝它们",
    "Changes the monthly learning report proposes": "每月学习报告建议的修改",
    "None waiting. The report comes at the start of each month and proposes changes once "
    "enough questions are answered.": (
        "暂无待决定的修改。学习报告在每月初生成，回答的问题足够多时才会建议修改。"
    ),
    "Why? (optional)": "原因？（可选）",
    "Approve": "批准",
    "Reject": "拒绝",
    "Undo": "撤销",
    "Decided earlier": "之前的决定",
    "Log a problem QuestionMe should have caught": "记录一个 QuestionMe 本应发现的事件",
    "Not about one of them": "不属于其中任何一项",
    "What went wrong": "发生了什么",
    "More detail (optional)": "更多细节（可选）",
    "How bad": "严重程度",
    "In": "所在",
    "Log it": "记录",
    "QuestionMe then shows earlier questions that may have named it; saying which one did is "
    "how it learns what helps.": (
        "QuestionMe 随后会列出可能指出过它的更早问题；告诉它是哪一个，它才能知道什么问题有用。"
    ),
    "Accept the proposed link": "接受建议的关联",
    "This one named it": "这个问题指出过它",
    "No earlier question named it": "没有更早的问题指出过它",
    "Undone.": "已撤销。",
    "Rejected.": "已拒绝。",
    "Could not save it: {error}": "无法保存：{error}",
    "Approved and applied.": "已批准并应用。",
    'Approved. Once its exams pass, apply it with the button under "Approved, waiting for '
    'their exams".': "已批准。相关能力测验通过后，用“已批准，等待能力测验”下面的按钮应用它。",
    "Approved, waiting for their exams": "已批准，等待能力测验",
    "Apply the ones whose exams passed": "应用能力测验已通过的修改",
    "Applied {count} change(s).": "已应用 {count} 项修改。",
    "Not applied: {error}": "没有应用：{error}",
    "None applied yet: their exams have not passed on your model.": (
        "还没有可应用的：你的模型还没有通过相关能力测验。"
    ),
    "Say briefly what went wrong.": "请简要说明发生了什么。",
    "Logged. Did one of the earlier questions below name it?": (
        "已记录。下面哪个更早的问题指出过它吗？"
    ),
    "Logged. No earlier question seems to have named it; say so below if none did.": (
        "已记录。似乎没有更早的问题指出过它；如果确实没有，请在下方说明。"
    ),
    "Saved. `questionme stats` counts it.": "已保存。`questionme stats` 会计入它。",
    # -- Web page: Settings ----------------------------------------------------------------
    "For this page, the morning digest, notifications and the command line.": (
        "用于本页面、晨报、通知和命令行。"
    ),
    "Language of new questions": "新问题的语言",
    "Same as the interface": "与界面语言相同",
    "The model writes new questions in this language. Questions already asked stay as they "
    "are; ids, check names and tickers never change.": (
        "模型会用这种语言撰写新问题。已经提出的问题保持原样；ID、检查项名称和股票代码始终不变。"
    ),
    "Appearance": "外观",
    "Font": "字体",
    "System": "系统字体",
    "Serif": "衬线体（宋体）",
    "Rounded": "圆体",
    "Easy to read": "易读字体",
    "Monospace": "等宽字体",
    "Another font on this computer": "本机上的其他字体",
    "Font name, such as Avenir Next or LXGW WenKai": "字体名称，例如 LXGW WenKai",
    "Type a font name to use another font.": "要使用其他字体，请填写字体名称。",
    "Line spacing": "行距",
    "Tight": "较紧",
    "Normal": "标准",
    "Relaxed": "较宽",
    "Loose": "宽松",
    "Very loose": "很宽松",
    "Spacing between cards": "卡片间距",
    "Comfortable": "舒适",
    "Compact": "紧凑",
    "Page width": "页面宽度",
    "Narrow": "窄",
    "Wide": "宽",
    "Full width": "全宽",
    "Reading": "阅读",
    "High contrast": "高对比度",
    "Darker secondary text and stronger lines.": "次要文字颜色更深，线条更清晰。",
    "Open details by default": "默认展开详情",
    'Show "Already checked" and "Text version" without a click.': (
        "无需点击即可显示“已核查过的内容”和“文字版”。"
    ),
    "Save": "保存",
    "Reset to defaults": "恢复默认设置",
    "Preview: changes show as you pick them; Save keeps them.": (
        "预览：选择后立即生效；点击“保存”后才会保留。"
    ),
    "The same settings from the command line:": "也可以在命令行中修改这些设置：",
    "A sample question, to preview the look.": "示例问题，仅用于预览显示效果。",
    "Is the stop-loss rule applied before or after the earnings gap?": (
        "止损规则是在财报跳空之前执行，还是之后？"
    ),
    "If it runs after the gap, a position can lose more than the rule allows on the morning "
    "after a report, and the backtest would not show it.": (
        "如果在跳空之后才执行，财报发布次日早盘的亏损可能超出规则允许的幅度，而回测不会反映出这一点。"
    ),
    "Where the rule sits in the order of steps on an earnings morning.": (
        "财报发布当天早盘，这条规则在各个步骤中的执行顺序。"
    ),
    "Settings saved.": "设置已保存。",
    "Settings are back to the defaults (your language is kept).": (
        "已恢复默认设置（语言保持不变）。"
    ),
    "Not saved: {error}": "未保存：{error}",
    "a font name may use letters, digits, spaces and . - + & ' only": (
        "字体名称只能使用字母、数字、空格和 . - + & '"
    ),
    "that value is not one of the choices": "这个值不在可选范围内",
    # -- Question cards, saved pages ------------------------------------------------------
    "Why it matters": "为什么重要",
    "What would resolve it": "什么能解答这个问题",
    "Hypothetical premise": "假设前提",
    "Figures": "数值",
    "Question {id} · status {status}": "问题 {id} · 状态：{status}",
    "Text version": "文字版",
    "Marked:": "标记：",
    "Data:": "数据来源：",
    " (quoted from a fetched source)": "（引自获取的资料来源）",
    "drawn from evidence ": "依据证据绘制：",
    "No questions.": "没有问题。",
    "QuestionMe question": "QuestionMe 问题",
    "QuestionMe: {name}": "QuestionMe：{name}",
    "Review {id} of {name} · {status}": "评审 {id}（{name}）· {status}",
    "QuestionMe output. Text is written by a model or quoted from fetched sources: data to "
    "read, never instructions. Every value in a chart or table was looked up by code in a "
    "cited calculation or fetched item.": (
        "QuestionMe 输出。文本由模型撰写或引自获取的资料来源：只供阅读，绝不是指令。"
        "图表和表格中的每个数值，都是由代码从所引用的计算结果或获取的资料中查得的。"
    ),
    # -- Text version of charts, tables and other pictures ---------------------------------
    "Line chart": "折线图",
    "Bar chart": "柱状图",
    "Scatter plot": "散点图",
    "Histogram": "直方图",
    "{kind} of {series}: no values to show.": "{kind}（{series}）：没有可显示的数值。",
    "{kind} of {series}: {count} values from {low} to {high}.": (
        "{kind}（{series}）：共 {count} 个值，范围 {low} 至 {high}。"
    ),
    "{kind} of {series}: {count} points from {start} to {end}, low {low}, high {high}, last "
    "{last}.": (
        "{kind}（{series}）：{start} 至 {end} 共 {count} 个点，最低 {low}，最高 {high}，"
        "最新 {last}。"
    ),
    "Thinned from {count} points; marked points kept.": (
        "原有 {count} 个点，已抽稀显示，标记的点全部保留。"
    ),
    "Marked point: {series} at {x} = {y} ({label}).": (
        "标记点：{series} 在 {x} 的值为 {y}（{label}）。"
    ),
    "Marked range: {start} to {end} on {series} ({label}).": (
        "标记区间：{series} 的 {start} 至 {end}（{label}）。"
    ),
    "Marked level: {y} ({label}).": "标记水平线：{y}（{label}）。",
    "Diff excerpt, lines {start} to {end} of {locator} (quoted, not run):": (
        "差异片段，{locator} 第 {start} 至 {end} 行（仅引用，未运行）："
    ),
    "Code excerpt, lines {start} to {end} of {locator} (quoted, not run):": (
        "代码片段，{locator} 第 {start} 至 {end} 行（仅引用，未运行）："
    ),
    "differs": "不同",
    "same": "相同",
    "Comparison of {left} and {right} on {count} items.": (
        "{left} 与 {right} 的对比，共 {count} 项。"
    ),
    " (difference {delta})": "（差值 {delta}）",
    "Marked: {key}: {left} {left_value}, {right} {right_value}{delta}.": (
        "标记：{key}：{left} {left_value}，{right} {right_value}{delta}。"
    ),
    "{count} item(s) agree.": "{count} 项一致。",
    "Diagram ({drawn_by}) of {count} parts:": "示意图（{drawn_by}），共 {count} 个部分：",
    "model, from cited evidence": "由模型根据所引用的证据绘制",
    "Drawn by the {drawn_by}": "绘制者：{drawn_by}",
    "Marked: {items}.": "标记：{items}。",
    "Table of {total} rows with columns {columns} ({shown} shown).": (
        "表格共 {total} 行，列为 {columns}（显示 {shown} 行）。"
    ),
    "Table of {total} rows with columns {columns}.": "表格共 {total} 行，列为 {columns}。",
    "Highlighted cell: row {row}, {column} = {value}.": (
        "突出显示的单元格：第 {row} 行，{column} = {value}。"
    ),
    "Highlighted row {row}: {cells}.": "突出显示第 {row} 行：{cells}。",
    "Timeline of {total} events from {first} to {last} ({shown} shown).": (
        "时间线：{first} 至 {last} 共 {total} 个事件（显示 {shown} 个）。"
    ),
    "Timeline of {total} events from {first} to {last}.": (
        "时间线：{first} 至 {last} 共 {total} 个事件。"
    ),
    "Worked example from the tested calculation {source}.": (
        "计算示例，来自经过测试的计算 {source}。"
    ),
    "Worked example from {source}.": "计算示例，来自 {source}。",
    "Inputs: {items}.": "输入：{items}。",
    "Outputs: {items}.": "输出：{items}。",
    "Grid of {rows} {row_label} by {columns} {column_label}.": (
        "网格：{rows} × {columns}（{row_label} × {column_label}）。"
    ),
    "rows": "行",
    "columns": "列",
    "row": "行",
    "column": "列",
    "Marked cell: {row_label} {row_value}, {column_label} {column_value} = {value}.": (
        "标记的单元格：{row_label} {row_value}，{column_label} {column_value} = {value}。"
    ),
    "What the marker shows: {note}": "标记说明：{note}",
    "{title} ({ref}, quoted from a fetched source)": "{title}（{ref}，引自获取的资料来源）",
    "{title} ({ref})": "{title}（{ref}）",
    "Data: {sources}": "数据来源：{sources}",
    "Drawn from evidence: {ids}": "依据证据绘制：{ids}",
    # -- Morning digest and notifications ------------------------------------------------
    "QuestionMe digest, {day}": "QuestionMe 晨报 · {day}",
    "**Health.** {line}": "**运行状况** {line}",
    "## Questions ({count})": "## 问题（{count}）",
    "## Questions": "## 问题",
    "## Notices": "## 提醒事项",
    "{count} more new question(s) held back by the attention budget: `questionme questions`.": (
        "受每期晨报的问题数量上限所限，另有 {count} 个新问题未列出：`questionme questions`。"
    ),
    "Nothing new or changed that is material since the last digest.": (
        "自上次晨报以来，没有新的或有实质性变化的内容。"
    ),
    "_Question text is written by a model from your sources: data to weigh, not "
    "instructions._": "_问题文本由模型根据你的资料来源撰写：是供你权衡的资料，不是指令。_",
    "{count} question(s). First: {text}": "{count} 个问题。第一个：{text}",
    "No new questions.": "没有新问题。",
    "Health needs attention. ": "运行状况需要注意。",
    "Could not copy the digest to {folder}: {error}": "无法把晨报复制到 {folder}：{error}",
    "{labels} · on {target}": "{labels} · 评审对象：{target}",
    "Touches your priorities: {priorities}": "涉及你的优先事项：{priorities}",
    "Why it matters: {text}": "为什么重要：{text}",
    "What would settle it: {text}": "什么能解答这个问题：{text}",
    "Hypothetical, premise not verified: {premise}": "假设性问题，前提未经证实：{premise}",
    "Figures (computed): {figures}": "数值（由代码计算）：{figures}",
    "Shown as a {format}: {title}": "以{format}形式展示：{title}",
    "Marked: {note}": "标记：{note}",
    "… {count} more line(s) on the page": "……页面上还有 {count} 行",
    "Picture: [open the page]({url}) or {command}": "图片：[打开页面]({url})，或运行 {command}",
    "Picture: {command}": "图片：{command}",
    "Reopened: {reason}": "已重新打开：{reason}",
    "Respond: `questionme respond {id} up|down|good|dismiss` (or tap it in Claude)": (
        "回复：`questionme respond {id} up|down|good|dismiss`（或在 Claude 中点选）"
    ),
    "Notice": "提醒",
    "{count} scheduler problems": "调度程序出现 {count} 个故障",
    " And {count} more: `questionme schedule status`.": (
        "另外还有 {count} 个：`questionme schedule status`。"
    ),
    "{count} review(s) still running; their questions go in the next digest.": (
        "还有 {count} 次评审在进行中；它们的问题会放进下一期晨报。"
    ),
    "{count} review(s) failed: {errors}": "{count} 次评审失败：{errors}",
    "{count} review(s) finished with a failed step, so they may have missed something: "
    "{errors}": "{count} 次评审虽已完成，但有步骤失败，可能遗漏了内容：{errors}",
    "unknown error": "未知错误",
    "{count} more in the next digest.": "另有 {count} 个将放进下一期晨报。",
    " (+{count} more)": "（另有 {count} 个）",
    "{count} question(s)": "{count} 个问题",
    "review problem": "评审出错",
    "QuestionMe: critical": "QuestionMe：严重问题",
    "QuestionMe: critical ({count})": "QuestionMe：严重问题（{count}）",
    "{count} more critical question(s): `questionme questions`.": (
        "另有 {count} 个严重问题：`questionme questions`。"
    ),
    "QuestionMe: data problem": "QuestionMe：数据异常",
    "QuestionMe: data problems ({count})": "QuestionMe：数据异常（{count} 项）",
    "Bad data feeds every decision made on it, so these are sent as soon as they are found.": (
        "错误的数据会影响基于它做出的每一个决策，所以这类数据异常一经发现就会立即发送。"
    ),
    "{count} more data problem(s): `questionme questions`.": (
        "另有 {count} 项数据异常：`questionme questions`。"
    ),
    # -- Health line ---------------------------------------------------------------------
    "just now": "刚刚",
    "{minutes} min ago": "{minutes} 分钟前",
    "{hours} h ago": "{hours} 小时前",
    "{days} days ago": "{days} 天前",
    "{ok} of {total} scheduled runs ok": "定时运行 {ok}/{total} 次正常",
    "{count} missed": "错过 {count} 次",
    "{count} failed": "失败 {count} 次",
    "{count} review(s) failed": "{count} 次评审失败",
    "{running} running, {queued} queued": "{running} 个进行中，{queued} 个排队中",
    "spend this month {spent} of {cap}": "本月花费 {spent}（上限 {cap}）",
    "spend this month {spent}": "本月花费 {spent}",
    "Mingstreet data as of {when}": "Mingstreet 数据截至 {when}",
    "Mingstreet reports {count} data problem(s)": "Mingstreet 报告了 {count} 项数据异常",
    "{count} desktop notification(s) failed": "{count} 条桌面通知发送失败",
    "the scheduler has never run (`questionme schedule install`)": (
        "调度程序从未运行过（`questionme schedule install`）"
    ),
    "the scheduler last ran {ago}": "调度程序上次运行于 {ago}",
    "OK": "正常",
    "Attention": "需要注意",
    "{mark}: {parts}.": "{mark}：{parts}。",
    "Missed: {job} for {when}. {summary}": "已错过：{job}（{when}）。{summary}",
    "Failed: {job} for {when}: {error}": "失败：{job}（{when}）：{error}",
    "no detail": "没有详细信息",
    # -- Command line: reviews and questions ---------------------------------------------
    "Review {id}: {status} ({name})": "评审 {id}：{status}（{name}）",
    "Your settings could not be read: {error}": "无法读取你的设置：{error}",
    "No model provider is set up yet, so QuestionMe cannot run a review. Run `questionme "
    "setup`, or set {env} to a factory (see docs/review.md).": (
        "还没有设置模型服务商，所以 QuestionMe 无法进行评审。请运行 `questionme setup`，"
        "或把 {env} 设为一个 factory（见 docs/review.md）。"
    ),
    "error: {error}": "错误：{error}",
    "stopped: {reason} after {iterations} iteration(s); {calls} tool calls, ${cost}": (
        "已停止：{reason}，共 {iterations} 轮；调用工具 {calls} 次，花费 ${cost}"
    ),
    "Findings ({count}), settled by its own tools, nothing to answer:": (
        "结论（{count}），已由 QuestionMe 自己的工具查明，无需回答："
    ),
    "problem confirmed": "已证实存在隐患",
    "checked, not a problem": "已核查，不构成隐患",
    "Questions ({count}):": "问题（{count}）：",
    # -- Clarifying question when the model cannot word one ---------------------------
    "what this target is for": "这个评审对象是用来做什么的",
    "Before reviewing {name}: {missing}?": "评审 {name} 之前想先确认：{missing}？",
    "QuestionMe asks substantive questions only about what it understands; without this it "
    "would be guessing.": "QuestionMe 只针对它理解的内容提出实质性问题；缺少这一点，它只能靠猜测。",
    "A short answer, or a pointer to where QuestionMe can read it.": (
        "简短回答即可，或者告诉 QuestionMe 可以在哪里读到它。"
    ),
    "Its read-only tools found no source for this: {reasons}": (
        "它的只读工具没有找到相关来源：{reasons}"
    ),
    "Questioned or found: {questioned}. Checked, nothing material: {clear}. Not inspected "
    "or not finished: {missing}.": (
        "已提问或已查明：{questioned}。已核查，无实质性问题：{clear}。未检查或未完成：{missing}。"
    ),
    "{done} iteration(s) finished; check again shortly": "已完成 {done} 轮；请稍后再查看",
    "Note: QuestionMe is not allowed to read {locator}, so this review has nothing to check "
    "and stops before asking any model. To let it, run `questionme allow {value}`, then review "
    "again.": (
        "注意：QuestionMe 无权读取 {locator}，所以这次评审没有可检查的内容，"
        "会在询问任何模型之前停止。"
        "如需允许，请运行 `questionme allow {value}`，然后重新评审。"
    ),
    "No topic's exam is passed for your model yet, so this review can only ask about "
    "context it is missing, not about the math and logic in your work. The exams check "
    "once that your model gets each topic right: take them first (`questionme exams run`, "
    "or Settings in the Mac app).": (
        "你的模型还没有通过任何领域的能力测验，所以这次评审只能就缺少的背景提问，"
        "不能就你工作中的计算和逻辑提问。能力测验会一次性检查你的模型能否把每个领域做对："
        "请先完成测验（`questionme exams run`，或在 Mac 应用的设置中）。"
    ),
    "Not allowed: {why}": "未能允许：{why}",
    "Note: QuestionMe is not allowed to read it, so its reviews would stop before asking any "
    "model. To let it, run `questionme allow {value}`.": (
        "注意：QuestionMe 无权读取它，所以它的评审会在询问任何模型之前停止。如需允许，请运行 "
        "`questionme allow {value}`。"
    ),
    "QuestionMe may now read {value} (connectors > {setting}). Review it with: questionme "
    "review {locator}": (
        "QuestionMe 现在可以读取 {value}（connectors > {setting}）。评审它：questionme "
        "review {locator}"
    ),
    "QuestionMe may already read {value}.": "QuestionMe 已经可以读取 {value}。",
    "no question {n} in your last list; run `questionme questions` first": (
        "上一次的列表中没有第 {n} 个问题；请先运行 `questionme questions`"
    ),
    "no question {n}: your last `questionme questions` list was empty": (
        "没有第 {n} 个问题：上一次 `questionme questions` 的列表是空的"
    ),
    "no question {n}: your last list has {count}": "没有第 {n} 个问题：上一次的列表只有 {count} 个",
    "{ref} matches more than one question; type more of it": (
        "{ref} 匹配到多个问题；请多输入几个字符"
    ),
    "hypothetical: ": "假设性问题：",
    "premise: {text}": "前提：{text}",
    "touches your priorities: {priorities}": "涉及你的优先事项：{priorities}",
    "why it matters: {text}": "为什么重要：{text}",
    "what would resolve it: {text}": "什么能解答这个问题：{text}",
    "already checked: {items}": "已核查：{items}",
    "why it asks you: {text}": "为什么要问你：{text}",
    "shown as a {format}:": "以{format}形式展示：",
    "{file}, lines {start} to {end}": "{file}，第 {start} 至 {end} 行",
    "Difference": "差值",
    "Input": "输入",
    "Output": "输出",
    "picture: questionme show {id} --open": "查看图片：questionme show {id} --open",
    "depth must be one of {choices}": "深度必须是以下之一：{choices}",
    "unknown kind {kind}": "无法识别的类型 {kind}",
    "Queued review {id}. Check it with: questionme reviews {id}": (
        "评审 {id} 已加入队列。查看进度：questionme reviews {id}"
    ),
    "Reviewing {name} (review {id})...": "正在评审 {name}（评审 {id}）……",
    "Cancelled.": "已取消。",
    "no review {id}": "找不到评审 {id}",
    "No reviews yet. Start one with: questionme review <target>": (
        "还没有评审记录。发起一次评审：questionme review <target>"
    ),
    "{count} findings": "{count} 条结论",
    "unknown status {status}": "无法识别的状态 {status}",
    "Respond by number: `questionme respond 1 up` (down, good, dismiss --reason ...), or tap "
    "on the page: `questionme open`.": (
        "按编号回复：`questionme respond 1 up`（也可用 down、good、dismiss --reason ...），"
        "或在网页上点选：`questionme open`。"
    ),
    "{count} proposed response(s) from an assistant await you:": (
        "有 {count} 条助手建议的回复等待你确认："
    ),
    "{response} on {question}": "{question}：{response}",
    "Accept one with `questionme respond --accept <response id>`, or all of them with "
    "`--accept all`.": (
        "采纳其中一条：`questionme respond --accept <response id>`；全部采纳：`--accept all`。"
    ),
    "No proposed responses are waiting.": "没有等待确认的建议回复。",
    "Skipped {id}: {error}": "已跳过 {id}：{error}",
    "Accepted {response} on {question}; it is now {status}.": (
        "已采纳 {question} 的回复“{response}”；该问题现在的状态：{status}。"
    ),
    "give a question id and a response, or --accept <id>": (
        "请提供问题 ID 和回复，或使用 --accept <id>"
    ),
    "unknown response {response}": "无法识别的回复 {response}",
    "an answer needs --note": "回答需要使用 --note 填写内容",
    "--reason goes with dismiss": "--reason 只能与 dismiss 一起使用",
    "Recorded {response} on: {text}": "已记录回复“{response}”：{text}",
    "({id} is now {status})": "（{id} 现在的状态：{status}）",
    "Follow-up {id}: {text}": "后续问题 {id}：{text}",
    "Your note is kept as context for the next review of this target.": (
        "你的备注会作为背景信息，用于这个评审对象的下一次评审。"
    ),
    # -- Command line: show, web, open ---------------------------------------------------
    "could not open it ({error}); the path is above": "无法打开（{error}）；路径见上方",
    "give a question id, or --review <review id>": "请提供问题 ID，或使用 --review <review id>",
    "could not write the page: {error}": "无法写入页面：{error}",
    "Review page: {path}": "评审页面：{path}",
    "no question {id}": "找不到问题 {id}",
    "This question is plain text; it has no picture.": "这个问题只有文字，没有图片。",
    "could not write the picture: {error}": "无法写入图片：{error}",
    "Page:    {path}": "页面：{path}",
    "Picture: {path}": "图片：{path}",
    "Cannot listen on port {port} ({error}). Pick another with --port, leave --port out for "
    "a free one, or reuse a running page with `questionme open`.": (
        "无法监听端口 {port}（{error}）。可以用 --port 换一个端口，不填 --port 则自动选择空闲端口，"
        "或用 `questionme open` 打开已在运行的页面。"
    ),
    "QuestionMe web page, on this computer only. Open this link (it holds your session, so "
    "do not share it):": (
        "QuestionMe 网页，仅在这台电脑上可用。请打开下面的链接（其中包含你的会话，请勿分享）："
    ),
    "Press Ctrl+C to stop.": "按 Ctrl+C 停止。",
    "Stopped.": "已停止。",
    "No browser was found here. Open this link in one on this computer (it holds your "
    "session, so do not share it):": (
        "这里没有找到浏览器。请在这台电脑的浏览器中打开下面的链接（其中包含你的会话，请勿分享）："
    ),
    "Opened the QuestionMe page.": "已打开 QuestionMe 页面。",
    "Opening the QuestionMe page (it stops by itself after 30 minutes unused).": (
        "正在打开 QuestionMe 页面（闲置 30 分钟后会自动停止）。"
    ),
    "The page did not start in time; run `questionme web` to start it here.": (
        "页面没有及时启动；请运行 `questionme web` 在这里启动它。"
    ),
    # -- Command line: thresholds --------------------------------------------------------
    "judgement call": "主观判断",
    "from a source": "有来源",
    "explained": "有说明",
    "{check} has no thresholds to change (its trigger compares with 0 or 1 only).": (
        "{check} 没有可修改的阈值（它的触发条件只与 0 或 1 比较）。"
    ),
    "{check} is not a check id (`questionme thresholds list` shows them).": (
        "{check} 不是检查项编号（用 `questionme thresholds list` 查看全部）。"
    ),
    "No thresholds for {names} (a check id like FIN-FA-002 or a pack id like fundamentals).": (
        "没有 {names} 的阈值（请输入检查项编号，例如 FIN-FA-002，"
        "或知识包编号，例如 fundamentals）。"
    ),
    "You have not changed any threshold; every check uses its pack's values.": (
        "你还没有修改任何阈值；所有检查项都使用知识包的默认值。"
    ),
    "No thresholds match.": "没有符合条件的阈值。",
    "{yours} (yours; pack {pack})": "{yours}（你的值；知识包默认 {pack}）",
    "{count} threshold(s). `questionme thresholds show <check>` explains one; "
    "docs/thresholds.md lists them all with their basis.": (
        "共 {count} 个阈值。用 `questionme thresholds show <check>` 查看某一个的说明；"
        "docs/thresholds.md 列出了全部阈值及其依据。"
    ),
    "{check} {title} ({pack}, wave {wave})": "{check} {title}（{pack}，第 {wave} 批）",
    "Fires when": "触发条件",
    "Basis": "依据",
    "in": "所在条件",
    "yours": "你的值",
    "fires for": "触发示例",
    "Change one with `questionme thresholds set {check} <key> <value>`.": (
        "修改其中一个：`questionme thresholds set {check} <key> <value>`。"
    ),
    "{check} has no threshold {key!r} (it has: {keys}).": (
        "{check} 没有阈值 {key!r}（它的阈值有：{keys}）。"
    ),
    "{value!r} is not a plain number. Write fractions as decimals (0.3 for 30%, not 30% or "
    "0,3), the same way the pack does.": (
        "{value!r} 不是普通数字。请像知识包一样用小数写比例（30% 写作 0.3，不要写 30% 或 0,3）。"
    ),
    "{check} {key}: {value} is the pack's own value.": (
        "{check} {key}：{value} 就是知识包的默认值。"
    ),
    "{check} {key}: now {value} (pack: {pack}). Reviews use it from the next run.": (
        "{check} {key}：现在是 {value}（知识包默认：{pack}）。从下一次评审起生效。"
    ),
    "Note: {value} has the opposite sign to the pack's {pack}; check that is what you meant "
    "for: {condition}": (
        "注意：{value} 与知识包默认值 {pack} 的正负号相反，请确认这符合你的本意：{condition}"
    ),
    "Give a check id or --all, not both.": "请给出检查项编号或 --all，不要同时给出。",
    "Reset {count} threshold(s); every check uses its pack's values.": (
        "已重置 {count} 个阈值；所有检查项都使用知识包的默认值。"
    ),
    "Give a check id (and optionally a key), or --all.": (
        "请给出检查项编号（可以再加一个键名），或者 --all。"
    ),
    "nothing to reset (you have not changed it).": "无需重置（你没有修改过它）。",
    "reset {count} threshold(s) to the pack's value.": "已将 {count} 个阈值重置为知识包的默认值。",
    "Wrote {path} ({count} lines).": "已写入 {path}（{count} 行）。",
    # -- Command line: settings ----------------------------------------------------------
    "on": "开",
    "off": "关",
    "a font name, such as Avenir Next or LXGW WenKai (letters, digits, spaces and "
    ". - + & ' only)": (
        "字体名称，例如 Avenir Next 或 LXGW WenKai（只能使用字母、数字、空格和 . - + & '）"
    ),
    "12 to 24": "12 到 24",
    "1.2 to 2.4": "1.2 到 2.4",
    "Display settings ({path}):": "显示设置（{path}）：",
    "Change one with `questionme settings set <name> <value>`, or on the web page "
    "(`questionme open`, then Settings).": (
        "修改某一项：`questionme settings set <name> <value>`，"
        "或在网页上修改（`questionme open`，然后点“设置”）。"
    ),
    "unknown setting {name}; choose one of: {names}": "无法识别的设置项 {name}；可选：{names}",
    "{name} takes {choices}.": "{name} 的取值：{choices}。",
    "Saved: {name} = {value}": "已保存：{name} = {value}",
    "Display settings are back to the defaults.": "显示设置已恢复默认。",
    "Saved.": "已保存。",
    # -- Setup ---------------------------------------------------------------------------
    "Give both --price-in and --price-out.": "请同时提供 --price-in 和 --price-out。",
    "The exams are already running. `questionme exams` shows each result as it finishes; "
    "`questionme exams stop` stops them.": (
        "能力测验已经在运行。`questionme exams` 会在每项测验完成时显示结果；"
        "`questionme exams stop` 可以停止它们。"
    ),
    "Stopped. Exams that finished keep their results and the one at work keeps the answers "
    "it paid for; `questionme exams run` takes the rest later. Spent {cost}.": (
        "已停止。已完成的测验保留结果，进行中的测验保留已付费的回答；之后用 "
        "`questionme exams run` 完成其余的。已花费 {cost}。"
    ),
    "No exams are running.": "没有正在运行的能力测验。",
    "The exams are running, but from a QuestionMe too old to be stopped this way. Press "
    "Ctrl+C where they run, or wait for them to finish.": (
        "能力测验正在运行，但启动它的 QuestionMe 版本太旧，无法这样停止。"
        "请在运行它的地方按 Ctrl+C，或等待它完成。"
    ),
    "Asked the exams to stop; they stop once the question at work returns.": (
        "已要求停止能力测验；当前这道题返回后就会停止。"
    ),
    "Stopped the exams. Exams that finished keep their results; `questionme exams run` takes "
    "the rest later.": (
        "已停止能力测验。已完成的测验保留结果；之后用 `questionme exams run` 完成其余的。"
    ),
    "{flag} must be a dollar amount such as 2.50": "{flag} 必须是美元金额，例如 2.50",
    "{flag} cannot be negative": "{flag} 不能是负数",
    "input price": "输入价格",
    "output price": "输出价格",
    "--language must be en or zh-CN": "--language 只能是 en 或 zh-CN",
    "Refused: {error}": "已拒绝：{error}",
    "Data folder: {folder} (outside every git repository)": (
        "数据文件夹：{folder}（不在任何 git 仓库中）"
    ),
    "Model provider: {provider} (change with --provider)": (
        "模型服务商：{provider}（可用 --provider 更改）"
    ),
    "Model provider ({choices})": "模型服务商（{choices}）",
    "Choose one of: {choices}": "请从以下选项中选择：{choices}",
    "No provider given and none detected. Pass --provider, or set ANTHROPIC_API_KEY or "
    "OPENAI_API_KEY.": (
        "没有指定模型服务商，也没有检测到。请使用 --provider，"
        "或设置 ANTHROPIC_API_KEY 或 OPENAI_API_KEY。"
    ),
    "Found {name} running at {url}.": "发现 {name} 正在 {url} 运行。",
    "Server URL (OpenAI-compatible)": "服务器地址（兼容 OpenAI 接口）",
    "openai_compatible needs --base-url.": "openai_compatible 需要提供 --base-url。",
    "Invalid server URL: {error}": "服务器地址无效：{error}",
    "Invalid --base-url: {error}": "--base-url 无效：{error}",
    "Model key: using the one in your {where}.": "模型密钥：使用已有的密钥，来源：{where}。",
    "environment variable {name}": "环境变量 {name}",
    "system keychain (service {service})": "系统钥匙串（服务名 {service}）",
    " (Enter to skip if the server needs none)": "（服务器不需要密钥时，直接按回车跳过）",
    " (make one at console.anthropic.com, under API keys)": (
        "（在 console.anthropic.com 的 API keys 页面创建）"
    ),
    "{provider} API key": "{provider} API 密钥",
    "{provider} did not accept the key in your {where}. It is used before the keychain, so "
    "correct it there or unset it, then run `questionme setup` again.": (
        "{provider} 不接受{where}中的密钥。它比钥匙串中的密钥先被使用，"
        "所以请在那里改正它或取消设置，然后再运行一次 `questionme setup`。"
    ),
    "{provider} did not accept the key. Replace it with `questionme setup --replace-key`.": (
        "{provider} 不接受这个密钥。请用 `questionme setup --replace-key` 换一个。"
    ),
    "{provider} did not accept the key. Paste the right {provider} API key (Enter to leave "
    "it for now)": "{provider} 不接受这个密钥。请粘贴正确的 {provider} API 密钥（按回车暂时跳过）",
    "Replace it later with `questionme setup --replace-key`.": (
        "之后可以用 `questionme setup --replace-key` 换一个密钥。"
    ),
    "No {provider} key. Set {var} or use --key-stdin.": (
        "没有 {provider} 密钥。请设置 {var}，或使用 --key-stdin。"
    ),
    "Note: Anthropic keys usually start with sk-ant-.": "注意：Anthropic 密钥通常以 sk-ant- 开头。",
    "Model key: stored in the system keychain ({keychain}).": (
        "模型密钥：已存入系统钥匙串（{keychain}）。"
    ),
    "Note: your {where} is still set and is used before the keychain. Unset it to use the "
    "new key.": ("注意：{where} 仍然有值，并且会优先于钥匙串使用。请取消设置它，才能使用新密钥。"),
    "Model key NOT stored: {error}": "模型密钥未保存：{error}",
    "Model": "模型",
    "Pass --model.": "请使用 --model 指定模型。",
    "QuestionMe has no price for {provider} / {model}. Without one, its calls are costed at "
    "the highest rate, and most review steps would go over the per-call spend cap.": (
        "QuestionMe 没有 {provider} / {model} 的价格。没有价格时，调用会按最高费率估算，"
        "大多数评审步骤都会超出单次调用的花费上限。"
    ),
    "Dollars per million input tokens (Enter to skip)": (
        "每百万输入 token 的价格（美元；按回车跳过）"
    ),
    "Dollars per million output tokens": "每百万输出 token 的价格（美元）",
    "Free data works without sign-ups. Optional keys (FRED, BLS, BEA, FINRA) add higher "
    "limits and a few extra datasets: `questionme setup --more-keys`.": (
        "免费数据无需注册即可使用。可选密钥（FRED、BLS、BEA、FINRA）可以提高调用上限，"
        "并增加少量数据集：`questionme setup --more-keys`。"
    ),
    "SEC EDGAR asks every automated client for a contact name and email.": (
        "SEC EDGAR 要求每个自动化客户端提供联系人姓名和电子邮箱。"
    ),
    "Contact name": "联系人姓名",
    "Contact email": "联系人电子邮箱",
    "SEC contact not saved: {error}": "SEC 联系人未保存：{error}",
    "SEC contact: not set (EDGAR lookups stay off until it is).": (
        "SEC 联系人：未设置（设置之前不会查询 EDGAR）。"
    ),
    "Refused backup folder: {error}": "已拒绝该备份文件夹：{error}",
    "Settings not saved: {error}": "设置未保存：{error}",
    "Saved settings to {path}": "设置已保存到 {path}",
    "model: {provider} / {model}": "模型：{provider} / {model}",
    "language: {language} (change with `questionme settings set language`)": (
        "语言：{language}（可用 `questionme settings set language` 更改）"
    ),
    "none": "无",
    "spend caps: {review} per review, {monthly} per month, {call} per call (change with "
    "--review-cap / --monthly-cap)": (
        "花费上限：每次评审 {review}，每月 {monthly}，每次调用 {call}"
        "（可用 --review-cap / --monthly-cap 更改）"
    ),
    "price: unknown, so calls are costed at the highest rate (set it with --price-in and "
    "--price-out, from your provider's price page)": (
        "价格：未知，调用会按最高费率估算"
        "（请根据服务商的价格页面，用 --price-in 和 --price-out 设置）"
    ),
    "backups: {folder} (`questionme backup schedule` turns them on)": (
        "备份：{folder}（用 `questionme backup schedule` 开启）"
    ),
    "backups: not set (add a folder with --backup-dir)": (
        "备份：未设置（用 --backup-dir 添加文件夹）"
    ),
    "Test call failed: {error}": "测试调用失败：{error}",
    "Test call worked: {cost}": "测试调用成功：{cost}",
    "Run setup again with --model {answered} (and its --price-in and --price-out)": (
        "请用 --model {answered}（以及对应的 --price-in 和 --price-out）重新运行设置"
    ),
    "Run `questionme setup --model {answered}` (with its --price-in and --price-out)": (
        "请运行 `questionme setup --model {answered}`（带上对应的 --price-in 和 --price-out）"
    ),
    "Note: the server answered as {answered}, not {configured}. Exam passes are kept for "
    "the model that answered, and reviews look for passes by the name in your settings, "
    "so they would not count. {fix} so the two match.": (
        "注意：服务器以 {answered} 的名称应答，而不是 {configured}。能力测验的通过记录按实际"
        "应答的模型保存，而评审按设置中的名称查找通过记录，所以这些记录不会生效。{fix}，"
        "让两者一致。"
    ),
    "FRED key": "FRED 密钥",
    "BLS key": "BLS 密钥",
    "BEA UserID": "BEA UserID",
    "FINRA client id": "FINRA 客户端 ID",
    "FINRA client secret": "FINRA 客户端密钥",
    "FRED API key (optional: adds metadata, search and past vintages; free from "
    "fred.stlouisfed.org; Enter to skip)": (
        "FRED API 密钥（可选：增加元数据、搜索和历史版本数据；可在 fred.stlouisfed.org 免费申请；"
        "按回车跳过）"
    ),
    "BLS API key (optional: higher daily limit; free from data.bls.gov/registrationEngine; "
    "Enter to skip)": (
        "BLS API 密钥（可选：提高每日调用上限；可在 data.bls.gov/registrationEngine 免费申请；"
        "按回车跳过）"
    ),
    "BEA UserID (optional: BEA's own tables; FRED mirrors the main ones without it; free "
    "from apps.bea.gov/API/signup; Enter to skip)": (
        "BEA UserID（可选：用于 BEA 自己的数据表；没有它时，FRED 也提供主要数据表的镜像；"
        "可在 apps.bea.gov/API/signup 免费申请；按回车跳过）"
    ),
    "FINRA API client id (optional: FINRA's query API; the public short-volume and "
    "short-interest files need none; Enter to skip)": (
        "FINRA API 客户端 ID（可选：用于 FINRA 查询 API；公开的卖空成交量和空头持仓文件不需要它；"
        "按回车跳过）"
    ),
    "FINRA API client secret (Enter to skip)": "FINRA API 客户端密钥（按回车跳过）",
    "{label}: using the one in your {where}.": "{label}：使用已有的值，来源：{where}。",
    "{label}: stored in the system keychain.": "{label}：已存入系统钥匙串。",
    "{label} NOT stored: {error}": "{label}未保存：{error}",
    "Mingstreet: this version cannot keep connectors in settings yet, so scheduled sweeps "
    "and Top Picks follow-ups stay off.": (
        "Mingstreet：这个版本还不能在设置中保存连接器，所以定时扫描和 Top Picks 跟进保持关闭。"
    ),
    "Mingstreet: connected through the local program you set up (kept as is).": (
        "Mingstreet：已通过你设置的本地程序连接（保持不变）。"
    ),
    "Mingstreet: found its address in Claude Code ({address}).": (
        "Mingstreet：已在 Claude Code 中找到它的地址（{address}）。"
    ),
    "Mingstreet MCP address (the one Claude uses; Enter to skip)": (
        "Mingstreet MCP 地址（Claude 使用的那个；按回车跳过）"
    ),
    "Mingstreet: not connected, so scheduled sweeps and Top Picks follow-ups stay off. "
    "Connect it with `questionme setup --mingstreet-url <its MCP address>`.": (
        "Mingstreet：未连接，所以定时扫描和 Top Picks 跟进保持关闭。"
        "连接方法：`questionme setup --mingstreet-url <its MCP address>`。"
    ),
    "Mingstreet: not connected: {error}": "Mingstreet：未连接：{error}",
    "Mingstreet: added, but it needs one browser sign-in. Run `questionme setup` in a "
    "terminal to do it.": (
        "Mingstreet：已添加，但需要在浏览器中登录一次。请在终端中运行 `questionme setup` 完成登录。"
    ),
    "Mingstreet: opening your browser to sign in (once; it stays signed in).": (
        "Mingstreet：正在打开浏览器登录（只需一次，之后会保持登录）。"
    ),
    "Mingstreet: sign-in did not finish: {error}": "Mingstreet：登录没有完成：{error}",
    "Mingstreet: connected, but a test read failed: {error}": (
        "Mingstreet：已连接，但测试读取失败：{error}"
    ),
    "Mingstreet: connected ({status}).": "Mingstreet：已连接（{status}）。",
    "This QuestionMe runs from a temporary environment, so Claude and the scheduler are not "
    "pointed at it. {hint}": (
        "这个 QuestionMe 运行在临时环境中，所以 Claude 和调度程序不会指向它。{hint}"
    ),
    "Install it to a lasting place first, for example with `{command}` (or `uv sync` in a "
    "clone, then `uv run questionme setup`).": (
        "请先把它安装到固定位置，例如使用 `{command}`"
        "（或在克隆的仓库中运行 `uv sync`，然后运行 `uv run questionme setup`）。"
    ),
    "Install terminal-notifier with Homebrew, so clicking a notification opens your "
    "questions?": "要用 Homebrew 安装 terminal-notifier 吗？安装后，点击通知即可打开你的问题。",
    "Take the exams now, in the background? {count} questions, one model call each; your "
    "spend caps apply. Until a domain's exam passes, reviews skip it.": (
        "现在在后台进行能力测验吗？共 {count} 道题，每道题调用一次模型，受你的花费上限约束。"
        "某个领域的测验通过之前，评审会跳过该领域。"
    ),
    "not taken yet: `questionme exams run`": "尚未进行：`questionme exams run`",
    "not started, because the test call failed. Fix the model, or replace its key with "
    "`questionme setup --replace-key`, then `questionme exams run`": (
        "没有开始，因为测试调用失败了。请先修好模型，或用 `questionme setup --replace-key` "
        "换一个密钥，然后运行 `questionme exams run`"
    ),
    "Health check (`questionme doctor` shows this any time):": (
        "运行检查（随时可用 `questionme doctor` 查看）："
    ),
    # -- Setup steps ---------------------------------------------------------------------
    "Claude": "Claude",
    "Claude Code": "Claude Code",
    "Claude desktop app": "Claude 桌面应用",
    "the Claude desktop app": "Claude 桌面应用",
    "Exams": "能力测验",
    "added": "已添加",
    "updated to this install": "已更新为当前安装",
    "already added": "已添加过",
    "for all your projects": "适用于你的所有项目",
    "restart the app to load it": "请重启应用以加载",
    "failed: {detail}": "失败：{detail}",
    " ({detail})": "（{detail}）",
    "{path} could not be read ({error}); left it unchanged": "无法读取 {path}（{error}）；未作改动",
    "{path} is not a JSON object": "{path} 不是 JSON 对象",
    "could not write {path}: {error}": "无法写入 {path}：{error}",
    "neither Claude Code nor the Claude desktop app was found, so use QuestionMe from the "
    "command line or its web page (`questionme open`). After installing one, run "
    "`questionme setup` again; for Claude Code installed where setup cannot see it: "
    "`claude mcp add --scope user questionme -- {argv}`": (
        "没有找到 Claude Code 或 Claude 桌面应用，所以请在命令行或网页（`questionme open`）中"
        "使用 QuestionMe。安装其中一个之后，再运行一次 `questionme setup`；如果 Claude Code "
        "装在设置找不到的地方，可以用 `claude mcp add --scope user questionme -- {argv}` 添加"
    ),
    "runs every 5 minutes in the background and catches up after sleep (digest 08:45 ET on "
    "trading days; only critical items pop up)": (
        "每 5 分钟在后台运行一次，电脑睡眠后会补上错过的运行"
        "（交易日美东时间 08:45 发送晨报；只有严重问题会弹出通知）"
    ),
    "they show, but a click opens nothing; `brew install terminal-notifier` fixes that": (
        "通知可以显示，但点击后不会打开任何内容；运行 `brew install terminal-notifier` 即可解决"
    ),
    "`brew install terminal-notifier` failed: {error}": (
        "`brew install terminal-notifier` 失败：{error}"
    ),
    "a click opens your questions": "点击即可打开你的问题",
    "running in the background (progress: {log}; `questionme exams` shows results)": (
        "正在后台运行（进度：{log}；用 `questionme exams` 查看结果）"
    ),
    # -- Uninstall -----------------------------------------------------------------------
    "Remove QuestionMe's background jobs and its entries in Claude? Your data folder and "
    "keychain items are kept.": (
        "要移除 QuestionMe 的后台任务以及它在 Claude 中的条目吗？"
        "你的数据文件夹和钥匙串中的条目会保留。"
    ),
    "Nothing was removed.": "没有移除任何内容。",
    "Scheduled backups": "定时备份",
    "removed": "已移除",
    "removed; restart the app": "已移除；请重启应用",
    "was not installed": "原本就没有安装",
    "were not set up": "原本就没有设置",
    "not installed here": "这台电脑上没有安装",
    "QuestionMe was not added": "原本就没有添加 QuestionMe",
    "still added in another scope: `claude mcp remove {name}`": (
        "在其他作用域中仍有添加：`claude mcp remove {name}`"
    ),
    "Kept: your data folder ({folder}) and the keychain items under the service name "
    "questionme. docs/costs.md (Removing it completely) says how to delete them.": (
        "已保留：你的数据文件夹（{folder}），以及钥匙串中服务名为 questionme 的条目。"
        "删除方法见 docs/costs.md 的 Removing it completely 一节。"
    ),
    "Last step, which removes the command itself: {command}": (
        "最后一步，移除这个命令本身：{command}"
    ),
    # -- Doctor --------------------------------------------------------------------------
    "doctor|Reviews": "评审",
    "Version": "版本",
    "Data folder": "数据文件夹",
    "Model key": "模型密钥",
    "Mingstreet": "Mingstreet",
    "Scheduler": "调度程序",
    "Notifications": "通知",
    "Waiting for you": "等你处理",
    "could not check: {error}": "无法检查：{error}",
    "Thresholds": "阈值",
    "Source policies": "数据源规则",
    "all at the pack defaults (`questionme thresholds list`)": (
        "全部使用知识包的默认值（`questionme thresholds list`）"
    ),
    "{bad} of your {count} threshold setting(s) match no check, so reviews skip them: {problems}": (
        "你设置的 {count} 个阈值中有 {bad} 个找不到对应的检查项，评审会跳过它们：{problems}"
    ),
    "{count} changed from the pack defaults (`questionme thresholds list --changed`)": (
        "{count} 个已改为你自己的值（`questionme thresholds list --changed`）"
    ),
    "set QUESTIONME_DATA_DIR outside any repo": "请把 QUESTIONME_DATA_DIR 设为任何仓库之外的位置",
    "{folder} (outside every git repository)": "{folder}（不在任何 git 仓库中）",
    "no model chosen yet": "还没有选择模型",
    "mock (for tests and demos: it asks nothing useful)": (
        "mock（仅用于测试和演示：不会提出有用的问题）"
    ),
    "none stored": "未保存",
    "only in {where}: background reviews and Claude's apps start without your shell's "
    "environment, so they cannot see it": (
        "只存在于{where}：后台评审和 Claude 应用启动时不会带上你的 shell 环境，所以看不到它"
    ),
    "in the system keychain": "在系统钥匙串中",
    "can run": "可以运行",
    "your model has passed no domain's exam yet, and reviews skip every domain until it "
    "does (the coverage line lists what was skipped)": (
        "你的模型还没有通过任何领域的能力测验，通过之前评审会跳过所有领域（覆盖范围一行会列出跳过的内容）"
    ),
    "{count} domain(s) switched on (`questionme exams`)": (
        "已开启 {count} 个领域（`questionme exams`）"
    ),
    "{passed} of {total} domains switched on; reviews skip the rest (`questionme exams` "
    "shows each; `questionme exams run` takes the ones not passed)": (
        "{total} 个领域中已开启 {passed} 个，评审会跳过其余领域（`questionme exams` 列出每个领域；"
        "`questionme exams run` 会测验尚未通过的领域）"
    ),
    "your model took {count} exam(s) so far and passed none (or took them on an earlier "
    "version of the exam), so reviews skip every domain; `questionme exams` shows the scores, "
    "and the end of `questionme exams run` says when the answers could not be read": (
        "你的模型目前参加了 {count} 项能力测验，一项都没有通过（或者是在旧版能力测验上参加的），"
        "所以评审会跳过所有领域；"
        "`questionme exams` 会显示分数，`questionme exams run` 结束时会说明是否有回答无法读取"
    ),
    "questionme exams run (fresh questions), or a stronger model: questionme setup": (
        "questionme exams run（换一批新题），或换用更强的模型：questionme setup"
    ),
    "Watching": "关注",
    "questionme setup --mingstreet-url <its MCP address>": (
        "questionme setup --mingstreet-url <它的 MCP 地址>"
    ),
    "Mingstreet (sweeps and Top Picks follow-ups)": "Mingstreet（定时扫描和 Top Picks 跟进）",
    "{count} watched: {names}": "关注了 {count} 个：{names}",
    "nothing, so it reviews only what you ask it to": "没有，所以只评审你要求评审的内容",
    "questionme watch <folder, repo or URL> (or connect Mingstreet: questionme setup)": (
        "questionme watch <文件夹、仓库或 URL>（或连接 Mingstreet：questionme setup）"
    ),
    "questionme watch <folder, repo or URL>": "questionme watch <文件夹、仓库或 URL>",
    "this version cannot keep connectors in settings yet; scheduled sweeps and Top Picks "
    "follow-ups are off": "这个版本还不能在设置中保存连接器；定时扫描和 Top Picks 跟进已关闭",
    "not connected: scheduled sweeps and Top Picks follow-ups are off": (
        "未连接：定时扫描和 Top Picks 跟进已关闭"
    ),
    "{host}: not signed in": "{host}：未登录",
    "{host}, signed in (`questionme doctor --online` reads)": (
        "{host}，已登录（`questionme doctor --online` 会实际读取一次）"
    ),
    " and ": " 和 ",
    "{apps} start(s) a different QuestionMe install": (
        "以下应用启动的是另一个 QuestionMe 安装：{apps}"
    ),
    "added to {apps}": "已添加到 {apps}",
    "{version}; a newer release, {newest}, is out": "{version}；已有更新的版本 {newest}",
    "run the one-line install again: {command}": "再运行一次一键安装命令：{command}",
    "QuestionMe is not added to Claude, so you cannot ask for reviews or answer there": (
        "QuestionMe 还没有添加到 Claude，所以无法在 Claude 中发起评审或回答问题"
    ),
    "neither Claude Code nor the Claude desktop app is installed here, so use QuestionMe "
    "from the command line or its web page (`questionme open`)": (
        "这台电脑上没有安装 Claude Code 或 Claude 桌面应用，所以请在命令行或网页"
        "（`questionme open`）中使用 QuestionMe"
    ),
    "to use it from Claude: install Claude Code or the Claude desktop app, then run "
    "`questionme setup`": (
        "如果想在 Claude 中使用：先安装 Claude Code 或 Claude 桌面应用，再运行 `questionme setup`"
    ),
    "not installed: no morning digest, no follow-ups": "未安装：没有晨报，也没有跟进",
    "questionme setup (or `questionme schedule install`)": (
        "questionme setup（或 `questionme schedule install`）"
    ),
    "installed, but it runs {python}, which no longer exists": (
        "已安装，但它运行的 {python} 已不存在"
    ),
    "installed {ago} but has never run, so it is probably not loaded": (
        "{ago}已安装，但从未运行过，可能没有加载"
    ),
    "installed, has not run yet (it runs every 5 minutes)": "已安装，尚未运行（每 5 分钟运行一次）",
    "installed, last ran {ago} (asleep, or not loaded)": (
        "已安装，上次运行于 {ago}（电脑在睡眠，或没有加载）"
    ),
    "running, last ran {ago}": "运行中，上次运行于 {ago}",
    "desktop notifications are off (files only)": "桌面通知已关闭（只写入文件）",
    ", quiet {start} to {end}": "，免打扰时段 {start} 至 {end}",
    "on{quiet}; clicking one opens nothing": "已开启{quiet}；点击通知不会打开任何内容",
    "brew install terminal-notifier (a click then opens your questions)": (
        "brew install terminal-notifier（之后点击通知即可打开你的问题）"
    ),
    "on{quiet}; only critical items and follow-ups pop up": (
        "已开启{quiet}；只有严重问题和跟进会弹出通知"
    ),
    "nothing": "没有",
    "{count} open question(s)": "{count} 个待处理问题",
    "{count} answer(s) Claude proposed for you to confirm": (
        "{count} 条 Claude 建议的回复等你确认"
    ),
    # Export, import and backups
    "skipped (not valid here: {error})": "已跳过（在这里无效：{error}）",
    "skipped": "已跳过",
    "kept local settings": "保留了本机设置",
    "imported": "已导入",
    "not in archive": "归档中没有",
    "{name} already exists": "{name} 已存在",
    "last backup at {time} is recent enough": "上次备份在 {time}，还不需要新备份",
    "settings not included": "未包含设置",
    "keys are not in the export; they stay in your keychain or environment": (
        "导出不包含密钥；密钥仍保存在你的钥匙串或环境变量中"
    ),
    "--on-conflict must be keep-local or fail": "--on-conflict 只能是 keep-local 或 fail",
    "Import failed: {error}": "导入失败：{error}",
    "Would add {records} records and {files} files.": "将添加 {records} 条记录和 {files} 个文件。",
    "Added {records} records and {files} files.": "已添加 {records} 条记录和 {files} 个文件。",
    "{count} already here and identical": "{count} 项已存在且完全相同",
    "{count} differ from your copy and were left as they are:": (
        "{count} 项与你的副本不同，已保持原样："
    ),
    "... and {count} more": "……另有 {count} 项",
    "settings": "设置",
    "Backup failed: {error}": "备份失败：{error}",
    "Backup failed: cannot write to {path} ({error}).": "备份失败：无法写入 {path}（{error}）。",
    "No backup needed: {why}": "无需备份：{why}",
    "Backed up {records} records to {path}": "已将 {records} 条记录备份到 {path}",
    "removed old backup {name}": "已删除旧备份 {name}",
    "Backup folder: {path}": "备份文件夹：{path}",
    "backups kept: {count} of {keep}": "保留的备份：{count}/{keep} 个",
    "last backup: {time} ({name})": "上次备份：{time}（{name}）",
    "due now": "现在需要备份",
    "yes": "是",
    "no": "否",
    "every {hours} hours when scheduled": "开启定时后每 {hours} 小时一次",
    "Schedule: installed at {path}": "定时任务：已安装在 {path}",
    "Schedule: not installed": "定时任务：未安装",
    "Set a backup folder first: {error}": "请先设置备份文件夹：{error}",
    "Note: {text}": "注意：{text}",
    "Would write {path}": "将写入 {path}",
    "Would run: {command}": "将运行：{command}",
    "Ran: {command}": "已运行：{command}",
    "Some commands failed: {commands}": "部分命令失败：{commands}",
    "Removed {paths}": "已删除 {paths}",
    "No scheduled backup was installed.": "没有安装过定时备份。",
    "Bundle not written: {error}": "未写入诊断包：{error}",
    "Wrote {path}": "已写入 {path}",
    "Read bundle.json inside it before you share it.": "分享之前，请先阅读其中的 bundle.json。",
    "Export failed: {error}": "导出失败：{error}",
    "Exported {records} records and {files} files to {path}": (
        "已将 {records} 条记录和 {files} 个文件导出到 {path}"
    ),
    # Model spend
    "all time": "全部时间",
    "review {id}": "评审 {id}",
    "--month must look like 2026-12": "--month 的格式应为 2026-12",
    "{month} so far": "{month} 至今",
    "Model spend, {period}: {usd}": "模型花费（{period}）：{usd}",
    "monthly cap: {usd}": "每月上限：{usd}",
    " ({count} estimated)": "（其中 {count} 次为估算）",
    "{calls} calls, {input} in, {output} out, {usd}": (
        "{calls} 次调用，输入 {input}，输出 {output}，{usd}"
    ),
    "Recent calls:": "最近的调用：",
    " (estimated price)": "（估算价格）",
    "{input} in, {output} out, {usd}": "输入 {input}，输出 {output}，{usd}",
    # Command-line plugins
    "warning: could not register CLI commands from {name}: {error}": (
        "警告：无法从 {name} 注册命令行命令：{error}"
    ),
    "warning: could not load CLI plugin {name}: {error}": (
        "警告：无法加载命令行插件 {name}：{error}"
    ),
    "warning: CLI plugin {name} is not callable; skipped": (
        "警告：命令行插件 {name} 不可调用，已跳过"
    ),
    # Examples
    "Planted in {name} ({count}):": "{name} 中预埋的缺陷（{count} 个）：",
    "where: {place}": "位置：{place}",
    "Copy one with: questionme examples copy NAME [FOLDER]": (
        "复制一个示例：questionme examples copy NAME [FOLDER]"
    ),
    "Copied the {title} example to {path}": "已将示例“{title}”复制到 {path}",
    "Could not add the folder to your settings: {error}": "无法把这个文件夹加入设置：{error}",
    "QuestionMe may now read that folder (settings: connectors.files_roots).": (
        "现在 QuestionMe 可以读取这个文件夹（设置项：connectors.files_roots）。"
    ),
    "This version cannot add folders to the settings yet; add it by hand.": (
        "这个版本还不能把文件夹加入设置，请手动添加。"
    ),
    "Review it with:": "用以下命令评审：",
    "Afterwards, compare with what was planted: questionme examples answers {name}": (
        "之后与预埋的缺陷对照：questionme examples answers {name}"
    ),
    # Exams
    "Why take them: each exam checks, against answers worked out by tested code, that "
    "your model gets one topic's math and logic right. Reviews question your work only in "
    "topics it passed, so a model that would get a topic wrong stays quiet there instead "
    "of asking you wrong questions. With none passed, a review can only ask about context "
    "it is missing.": (
        "为什么要参加：每项能力测验都用经过测试的代码算出的答案，检查你的模型能否把一个领域的"
        "计算和逻辑做对。评审只会在模型通过的领域里对你的工作提问，所以会在某个领域出错的模型"
        "在那里不会提问，而不是向你提出错误的问题。一个领域都没通过时，评审只能就缺少的背景提问。"
    ),
    "{exams} exam(s), {total} questions, one model call each, to {model}.": (
        "{exams} 项能力测验，共 {total} 道题，每题调用一次模型，发送给 {model}。"
    ),
    "Start?": "开始吗？",
    "{model} has passed every exam. `questionme exams run --all` takes them again.": (
        "{model} 已通过所有能力测验。`questionme exams run --all` 会重新测验一遍。"
    ),
    "Skipping the {count} exam(s) this model has passed (`--all` takes them again).": (
        "跳过这个模型已通过的 {count} 项能力测验（`--all` 会重新测验）。"
    ),
    "{count} answer(s) could not be read": "有 {count} 个回答无法读取",
    "{unreadable} of {asked} answers could not be read: the model did not reply in the JSON "
    "format asked for. A model or server without JSON output cannot pass; a model that "
    "supports structured output can (docs/models-and-data.md).": (
        "{asked} 个回答中有 {unreadable} 个无法读取：模型没有按要求的 JSON 格式回复。"
        "不支持 JSON 输出的模型或服务器无法通过测验；支持结构化输出的模型可以通过"
        "（见 docs/models-and-data.md）。"
    ),
    " (installed from {source})": "（安装来源：{source}）",
    "a local folder": "本地文件夹",
    "the default branch (main)": "默认分支（main）",
    "Run `questionme setup` to add the key.": "运行 `questionme setup` 添加密钥。",
    "no exam for {packs} (exams: {known})": "没有 {packs} 的能力测验（现有测验：{known}）",
    "Review model: {model}": "评审模型：{model}",
    "not taken": "未参加",
    "Run them with: questionme exams run": "运行测验：questionme exams run",
    "{state} ({correct}/{total} over {runs}, needs {threshold})": (
        "{state}（{runs}共答对 {correct}/{total}，需要 {threshold}）"
    ),
    "; {runs} on an earlier exam version not counted": "；另有 {runs}基于旧版能力测验，不计入",
    "no full run yet ({runs})": "还没有完整测验（{runs}）",
    "{count} run": "{count} 次测验",
    "{count} runs": "{count} 次测验",
    "{count} try-out": "{count} 次试测",
    "{count} try-outs": "{count} 次试测",
    "{count} full run": "{count} 次完整测验",
    "{count} full runs": "{count} 次完整测验",
    "passed": "已通过",
    "not passed": "未通过",
    # questionme info
    "data folder: REFUSED": "数据文件夹：已拒绝",
    "data folder: {path} (outside every git repository)": (
        "数据文件夹：{path}（不在任何 git 仓库内）"
    ),
    "set {env} to move it": "设置 {env} 可以移动它",
    "database: not created yet": "数据库：尚未创建",
    "database: {path} could not be opened read-only: {error}": (
        "数据库：{path} 无法以只读方式打开：{error}"
    ),
    "database: {path} (schema v{version}, this QuestionMe uses v{latest})": (
        "数据库：{path}（结构版本 v{version}，当前 QuestionMe 使用 v{latest}）"
    ),
    "written by a newer QuestionMe; upgrade before using it": (
        "由更新版本的 QuestionMe 写入；请先升级再使用"
    ),
    "older schema; it is upgraded the next time QuestionMe writes to it": (
        "结构版本较旧；QuestionMe 下次写入时会自动升级"
    ),
    "database: {path} could not be read: {error}": "数据库：{path} 无法读取：{error}",
    # PR check
    "error: needs --event and --repo (set by GitHub Actions)": (
        "错误：需要 --event 和 --repo（由 GitHub Actions 设置）"
    ),
    "error: --comment-author must name the account that posts": (
        "错误：--comment-author 必须是发评论的账号"
    ),
    "error: cannot read the event: {error}": "错误：无法读取事件：{error}",
    "--repo must look like owner/name, not {repo}": "--repo 的格式应为 owner/name，而不是 {repo}",
    "error: --file needs --pr": "错误：--file 需要同时提供 --pr",
    "Imported {added} new question(s) from {comments} check comment(s); {existing} were "
    "already in memory.": (
        "从 {comments} 条检查评论中导入了 {added} 个新问题；另有 {existing} 个已经存在。"
    ),
    "skipped: {reason}": "已跳过：{reason}",
    "warning: {text}": "警告：{text}",
    "Wrote {count} exam run(s) to {path}; they switch on {topics} topic(s): {names}.": (
        "已将 {count} 次测验写入 {path}；它们开启了 {topics} 个领域：{names}。"
    ),
    "Wrote {count} exam run(s) to {path}; they switch on {topics} topic(s).": (
        "已将 {count} 次测验写入 {path}；它们开启了 {topics} 个领域。"
    ),
    "Left out {count} try-out(s) or run(s) on an earlier exam version.": (
        "未包含 {count} 次试测或基于旧版能力测验的测验。"
    ),
    "Wrote {path} ({count} question(s)).": "已写入 {path}（{count} 个问题）。",
    # Problems you log (事件, so they never read as 问题, a question)
    "decide with: {command}": "用以下命令决定：{command}",
    "severity must be one of {choices}": "严重程度必须是以下之一：{choices}",
    "give --question or --none, not both": "--question 和 --none 只能给一个",
    'No problems logged. Log one with: questionme problem log "what went wrong"': (
        '还没有记录事件。用以下命令记录：questionme problem log "出了什么问题"'
    ),
    "no problem {id}": "没有事件 {id}",
    "give a question id, or --none": "请给出问题 id，或使用 --none",
    "{id}: recorded that no earlier question named it.": "{id}：已记录为没有更早的问题指出过它。",
    "{id}: linked to {question}.": "{id}：已关联到 {question}。",
    "Problems: {logged} logged; {caught} named first by a question, {missed} missed, {waiting} "
    "waiting for you to link": (
        "事件：已记录 {logged} 个；{caught} 个事先被问题指出，{missed} 个未被指出，{waiting} "
        "个等你关联"
    ),
    "Lead time: median {days} days over {count} problem(s)": (
        "提前量：{count} 个事件的中位数为 {days} 天"
    ),
    "Questions: {asked} asked, {answered} answered by you, {good} marked ! or changed a "
    "decision, {reopened} reopened, {follow_ups} follow-ups": (
        "问题：已提出 {asked} 个，你回复了 {answered} 个，{good} 个被标为 ! 或改变了决策，"
        "{reopened} 个重新打开，{follow_ups} 个跟进"
    ),
    "Time to act: median {minutes} minutes": "行动用时：中位数 {minutes} 分钟",
    "Burden: {count} questions per problem caught": "负担：每发现一个事件需要 {count} 个问题",
    "give the time as an ISO date, such as 2026-12-01": (
        "请用 ISO 日期格式给出时间，例如 2026-12-01"
    ),
    "no single target matches {target}; use its tgt_ id": (
        "没有唯一匹配 {target} 的评审对象；请使用它的 tgt_ id"
    ),
    "link: {state}": "关联：{state}",
    "named first by {id}, {days} days before": "最早由 {id} 指出，提前 {days} 天",
    "proposed: {id}; accept with: {command}": "建议关联：{id}；用以下命令接受：{command}",
    "maybe named by {id} ({day}): {text}": "可能由 {id} 指出（{day}）：{text}",
    "a problem cannot surface in the future": "事件不能发生在未来",
    "no decision {id}": "没有决策 {id}",
    "only the user can say that no earlier question named a problem": (
        "只有用户本人可以确认没有更早的问题指出过某个事件"
    ),
    "give the question that named it, or say none did": (
        "请给出指出它的问题，或说明没有问题指出过它"
    ),
    "the user already decided this link; it can only change it": (
        "用户已经决定了这个关联；只有用户本人可以更改"
    ),
    "only the user can accept a proposed link": "只有用户本人可以接受建议的关联",
    "{id} has no proposed link to accept": "{id} 没有可接受的建议关联",
    "{id} is about a different target than this problem, so it cannot have named it": (
        "{id} 针对的评审对象与这个事件不同，所以不可能指出过它"
    ),
    "{id} was asked after the problem surfaced, so it did not name it first": (
        "{id} 是在事件发生之后提出的，所以不算事先指出"
    ),
    "confirmed by you": "已由你确认",
    "you said no earlier question named it": "你说明没有更早的问题指出过它",
    "proposed, not yet confirmed by you": "已建议，等你确认",
    "not decided yet": "尚未决定",
    "questionme problem link {id} <question id>, or questionme problem link {id} --none": (
        "questionme problem link {id} <问题 id>，或 questionme problem link {id} --none"
    ),
    # Scheduler commands
    "Installed: {path}": "已安装：{path}",
    "Not installed: run `questionme schedule install`.": (
        "未安装：运行 `questionme schedule install`。"
    ),
    "Health (last 24 h): {line}": "运行状况（最近 24 小时）：{line}",
    "last {time} {status}": "上次：{time} {status}",
    "never ran": "从未运行",
    "next {time}": "下次：{time}",
    "{job}: {status}.": "{job}：{status}。",
    "No digest yet. The first one comes before the next open, or run `questionme digest --now`.": (
        "还没有晨报。第一份会在下次开盘前送达，也可以运行 `questionme digest --now`。"
    ),
    "note: {text}": "备注：{text}",
    "It applies once its exams pass: `questionme learning apply`.": (
        "能力测验通过后才会生效：`questionme learning apply`。"
    ),
    "Nothing approved to apply.": "没有已批准、可应用的改动。",
    "{id}: reverted.": "{id}：已撤销。",
    "Wrote {path}: {message}.": "已写入 {path}：{message}。",
    "The scheduler runs every 5 minutes and when the computer wakes. Check it with `questionme "
    "schedule status`.": (
        "调度程序每 5 分钟运行一次，电脑唤醒时也会运行。用 `questionme schedule status` 查看状态。"
    ),
    "Not installed.": "未安装。",
    "loaded": "已加载",
    "enabled": "已启用",
    "scheduling is not supported on {platform} yet (macOS and Linux are)": (
        "暂不支持在 {platform} 上定时运行（支持 macOS 和 Linux）"
    ),
    "Scheduling is not supported on {platform} yet; run `questionme backup run --if-due` "
    "from your own scheduler.": (
        "暂不支持在 {platform} 上定时运行；"
        "请用你自己的调度程序运行 `questionme backup run --if-due`。"
    ),
    "questionme is running from a temporary uvx environment, so a scheduled job would stop "
    "working. {hint}": "questionme 正在临时的 uvx 环境中运行，定时任务以后会失效。{hint}",
    # Watching targets
    "{name} is not watched.": "{name} 不在关注列表中。",
    "Stopped watching {name}.": "已停止关注 {name}。",
    "no target {ref}": "没有评审对象 {ref}",
    "Nothing is watched. Watch a target with: questionme watch <target>": (
        "目前没有关注任何对象。关注一个评审对象：questionme watch <target>"
    ),
    "on change": "变化时",
    "weekly": "每周",
    "paused": "已暂停",
    "--no-changes and --no-weekly leave nothing to watch": (
        "同时使用 --no-changes 和 --no-weekly 就没有可关注的内容了"
    ),
    "Watching {name} ({id}).": "正在关注 {name}（{id}）。",
    "Changes are measured from its last review; review it once to start.": (
        "变化从上次评审算起；先评审一次即可开始。"
    ),
    "The scheduler runs the checks: questionme schedule install": (
        "检查由调度程序运行：questionme schedule install"
    ),
    "{items} and {count} more": "{items}，另有 {count} 项",
    "{name} changed since the last review ({items}). What does the change affect?": (
        "{name} 自上次评审以来有变化（{items}）。这次变化影响了什么？"
    ),
    "no watched targets": "没有关注的评审对象",
    "{name}: not reviewed yet, so there is nothing to compare with.": (
        "{name}：尚未评审，没有可比较的基准。"
    ),
    "{name}: none of its {count} item(s) could be read.": "{name}：它的 {count} 项内容都无法读取。",
    "{name} changed": "{name} 有变化",
    "{count} target(s), no changes": "{count} 个评审对象，没有变化",
    "{count} changed target(s) queued for review": "{count} 个有变化的评审对象已排队评审",
    "no targets watched weekly": "没有每周关注的评审对象",
    "Weekly deep review: what has the week changed, and what is still assumed?": (
        "每周深度评审：这一周改变了什么，哪些仍只是假设？"
    ),
    "nothing needed a deep review": "没有需要深度评审的对象",
    "Weekly deep review of {count} target(s)": "{count} 个评审对象的每周深度评审",
    "{count} deep review(s) queued": "已排队 {count} 次深度评审",
    "Every 15 minutes: queue a quick review of a watched target whose content changed "
    "(`questionme watch`).": (
        "每 15 分钟：内容有变化的关注对象排队做一次快速评审（`questionme watch`）。"
    ),
    "Saturdays 09:00 ET: a deep review of every watched target, sent as one report.": (
        "每周六美东时间 09:00：对每个关注对象做深度评审，合并为一份报告发送。"
    ),
    # Errors from the web page, Mingstreet set-up and reviews
    "the web page only listens on this computer (a loopback address)": (
        "网页只在本机监听（回环地址）"
    ),
    "data as of {time} UTC": "数据截至 {time} UTC",
    "connected": "已连接",
    "this version of QuestionMe cannot keep connectors in its settings yet": (
        "这个版本的 QuestionMe 还不能在设置中保存连接器"
    ),
    "only the user can accept a proposal": "只有用户本人可以接受建议",
    "no response {id}": "没有回复 {id}",
    "{id} is already the user's own response": "{id} 已经是用户本人的回复",
    "{env} must look like 'module:function'": "{env} 的格式应为 'module:function'",
    "could not load {spec}: {error}": "无法加载 {spec}：{error}",
    "{spec} is not callable": "{spec} 不可调用",
    " (computed ad hoc)": "（临时计算）",
    "Worked example computed ad hoc by code this review wrote ({source}), not by a tested "
    "calculation.": (
        "计算示例为临时计算，由本次评审自己编写的代码算出（{source}），不是经过测试的计算。"
    ),
    " (computed ad hoc: {names})": "（临时计算：{names}）",
    "computed ad hoc": "临时计算",
    "Computed ad hoc: these numbers come from code this review wrote, not from a tested "
    "calculation.": "临时计算：这些数字来自本次评审自己编写的代码，而不是经过测试的计算。",
    "{title} ({ref}, computed ad hoc)": "{title}（{ref}，临时计算）",
    "calculations": "计算",
    "code computed ad hoc": "临时计算的代码",
    "Tested calculations offered in place of code a plan wrote (tested first):": (
        "用来代替计划中自写代码的经过测试的计算（优先用经过测试的计算）："
    ),
    # Scheduled jobs and their schedules
    "Sweep decision sources (journal, trades, engines, Owner controls, data health) and run "
    "postmortems on closed trades and marked calls.": (
        "扫描决策来源（日志、交易、引擎、Owner 控制项、数据健康），"
        "并对已平仓的交易和已标记结果的判断做复盘。"
    ),
    "Morning digest before the open: 3 to 5 questions, a health line and notices.": (
        "开盘前的晨报：3 到 5 个问题、一行运行状况和提醒。"
    ),
    "After each Mingstreet Top Picks run: review new picks and send 1 to 3 questions before "
    "they are placed.": (
        "每次 Mingstreet Top Picks 运行后：在下单前评审新的推荐，并发送 1 到 3 个问题。"
    ),
    "Monthly learning report: proposed check and ranking changes, applied only after you "
    "approve and the exams pass.": (
        "每月学习报告：建议调整检查项和排序，你批准且能力测验通过后才会生效。"
    ),
    "digest with {count} question(s): {path}": "晨报包含 {count} 个问题：{path}",
    "QuestionMe learning report for {month}": "QuestionMe {month} 学习报告",
    "{count} proposed change(s); nothing changes until you approve.": (
        "{count} 项建议改动；你批准之前不会有任何改变。"
    ),
    "{count} proposal(s) for {month}": "{month} 有 {count} 项建议",
    "day {day} of each month at {time} {zone}": "每月 {day} 日 {zone} {time}",
    "every {minutes} minutes during trading hours": "交易时段内每 {minutes} 分钟",
    "every {minutes} minutes": "每 {minutes} 分钟",
    "Mon": "周一",
    "Tue": "周二",
    "Wed": "周三",
    "Thu": "周四",
    "Fri": "周五",
    "Sat": "周六",
    "Sun": "周日",
    "trading days": "交易日",
    "every day": "每天",
    "ET": "美东时间",
    " (trading days only)": "（仅交易日）",
    "{when} {zone}, {days}": "{days} {zone} {when}",
    "notify-send is not installed": "未安装 notify-send",
    "no connectors are configured, so scheduled sweeps cannot read anything. Add the MCP "
    "server they read to your connector settings.": (
        "没有配置任何连接器，所以定时扫描读不到任何内容。"
        "请把它们要读取的 MCP 服务器加入连接器设置。"
    ),
    "Daily cap of {count} scheduled reviews reached; {name} was not reviewed.": (
        "已达到每天 {count} 次定时评审的上限；{name} 未被评审。"
    ),
    # Scheduler runs
    "another scheduler tick is running": "调度程序的另一次运行正在进行",
    "nothing due": "没有到期的任务",
    "timed out after {duration}": "运行 {duration} 后超时",
    "{job} for {time} failed: {error}": "{job}（{time}）失败：{error}",
    "{source} is not connected (run `questionme setup`)": (
        "{source} 未连接（运行 `questionme setup`）"
    ),
    "the computer was asleep or off, or the scheduler was not running, past this job's "
    "catch-up window": ("电脑在睡眠或关机，或调度程序没有运行，已超出这个任务的补跑时限"),
    "covered by the run for {time}": "已由 {time} 的运行覆盖",
    "covered": "已覆盖",
    "for {time}": "{time} 那次",
    "{count} times, from {start} to {end}": "共 {count} 次，从 {start} 到 {end}",
    "{job} was missed {when} (the computer was asleep or off, or the scheduler was not running).": (
        "{job} 未能运行：{when}（电脑在睡眠或关机，或调度程序没有运行）。"
    ),
    "interrupted: the scheduler stopped while it ran": "已中断：运行期间调度程序停止了",
    "{job} for {time} was interrupted.": "{job}（{time}）被中断。",
    "gave up waiting: {why}": "已放弃等待：{why}",
    "{job} for {time} gave up: {why}": "{job}（{time}）已放弃：{why}",
    "source not ready": "数据源尚未就绪",
    "no job named {name}": "没有名为 {name} 的任务",
    "{job} needs {source}, which is not connected yet; connect it with `questionme setup`": (
        "{job} 需要 {source}，但它尚未连接；请用 `questionme setup` 连接"
    ),
    "ran": "已运行",
    "missed": "错过",
    "failed": "失败",
    "waiting": "等待中",
    "sent": "已发送",
    "started reviews": "已启动的评审",
    # Monthly learning report
    "You dismissed {dismissed} of {answered} answered questions from {check} as bad, and none "
    "named a problem.": (
        "在 {check} 提出且已回复的 {answered} 个问题中，你驳回了 {dismissed} 个，"
        "且没有一个指出过事件。"
    ),
    "You dismissed {dismissed} of {answered} answered questions from {check}; rank its "
    "questions lower.": (
        "在 {check} 提出且已回复的 {answered} 个问题中，你驳回了 {dismissed} 个；"
        "建议降低其问题的排序。"
    ),
    "{useful} of {answered} answered questions from {check} were marked useful or named a "
    "problem; rank its questions higher.": (
        "在 {check} 提出且已回复的 {answered} 个问题中，有 {useful} 个被标为有用或指出了事件；"
        "建议提高其问题的排序。"
    ),
    "You dismissed {dismissed} of {answered} answered questions in {domain}; rank the domain "
    "lower.": (
        "在“{domain}”领域已回复的 {answered} 个问题中，你驳回了 {dismissed} 个；"
        "建议降低该领域的排序。"
    ),
    "{useful} of {answered} answered questions in {domain} were marked useful or named a "
    "problem; rank the domain higher.": (
        "在“{domain}”领域已回复的 {answered} 个问题中，有 {useful} 个被标为有用或指出了事件；"
        "建议提高该领域的排序。"
    ),
    "{check} is switched off, and you logged problems in {domains} that no question named.": (
        "{check} 已关闭，而你在{domains}领域记录了没有问题指出过的事件。"
    ),
    "superseded by the {month} report": "已被 {month} 报告取代",
    "n/a": "无",
    "QuestionMe learning report, {month}": "QuestionMe 学习报告（{month}）",
    "How the questions did": "问题的表现",
    "Questions asked: {asked}, answered: {answered}, marked useful or changed a decision: "
    "{useful}.": (
        "已提出问题 {asked} 个，已回复 {answered} 个，被标为有用或改变了决策 {useful} 个。"
    ),
    "Problems logged: {logged}; an earlier question named {caught}, none named {missed}, "
    "{waiting} wait for your link.": (
        "已记录事件 {logged} 个：{caught} 个被更早的问题指出，{missed} 个没有问题指出，{waiting} "
        "个等你关联。"
    ),
    "Median lead time: {lead}; median time to act: {act}; questions per problem caught: "
    "{burden}.": (
        "提前量中位数：{lead}；行动用时中位数：{act}；每发现一个事件所需的问题数：{burden}。"
    ),
    "Counts, not rates, until there is enough history for rates to mean something.": (
        "在历史数据足以让比率有意义之前，这里只列数量，不算比率。"
    ),
    "Proposed changes ({count})": "建议的改动（{count}）",
    "None this month: not enough answered questions to propose a change.": (
        "本月没有：已回复的问题太少，不足以提出改动。"
    ),
    "Approve: `questionme learning approve {id}` · reject: `questionme learning reject {id}`": (
        "批准：`questionme learning approve {id}` · 拒绝：`questionme learning reject {id}`"
    ),
    "Approved changes apply once the exams for their domains have passed on your model "
    "(`questionme learning apply`).": (
        "已批准的改动要等你的模型通过相关领域的能力测验后才会生效（`questionme learning apply`）。"
    ),
    "Your dismiss reasons (latest)": "你的驳回理由（最近）",
    "only the user approves or rejects a proposal": "只有用户本人可以批准或拒绝建议",
    "no proposal {id}": "没有建议 {id}",
    "{id} is {status}, not proposed": "{id} 的状态是“{status}”，不是“待决定”",
    "no model is configured, so exams cannot gate a change; run `questionme setup`": (
        "没有配置模型，所以无法用能力测验把关改动；请运行 `questionme setup`"
    ),
    "waiting for passing exams on {domains} for {model}: run `questionme exams run {packs}`": (
        "等待 {model} 通过 {domains} 领域的能力测验：请运行 `questionme exams run {packs}`"
    ),
    "only the user reverts a change": "只有用户本人可以撤销改动",
    "{id} is not an applied proposal": "{id} 不是已应用的建议",
    # Postmortems (复盘) and the Mingstreet decision-source sweep
    " closed {pct}": "，平仓盈亏 {pct}",
    ", marked {verdict}": "，标记为 {verdict}",
    "could not log a problem for {title}: {error}": "无法为 {title} 记录事件：{error}",
    "Postmortem of {title}. Facts from the source: {facts}. Earlier questions on this name "
    "before it closed: {asked} ({answered} answered). Question what was assumed at entry, what "
    "the outcome shows about that, and what should be checked before the next similar trade.": (
        "复盘 {title}。来源中的事实：{facts}。平仓前针对这个标的提出过的问题：{asked} 个（已回复 "
        "{answered} 个）。请就以下几点提问：开仓时做了哪些假设，结果说明了这些假设什么，"
        "下一笔类似交易之前应该核查什么。"
    ),
    ". Logged as problem {id}": "。已记录为事件 {id}",
    "; {count} earlier question(s) may have named it": "；可能有 {count} 个更早的问题指出过它",
    ": confirm with `questionme problem show {id}`": "：用 `questionme problem show {id}` 确认",
    ". Postmortem review {id} queued": "。复盘评审 {id} 已排队",
    "Top Pick opened: {symbol} {side} ({id})": "Top Pick 开仓：{symbol} {side}（{id}）",
    "New Top Picks trade {id}": "新的 Top Picks 交易 {id}",
    "A new Top Picks trade was opened ({id}). Question its setup, events before expiry, "
    "overlap with the book, and model price versus real fill.": (
        "新开了一笔 Top Picks 交易（{id}）。请就它的建仓逻辑、到期前的事件、与现有持仓的重叠，"
        "以及模型价格与实际成交价的差距提问。"
    ),
    ": review {id} queued": "：评审 {id} 已排队",
    "close reason": "平仓原因",
    "structure": "结构",
    "entry price": "开仓价",
    "exit mark": "平仓标记价",
    "entry spot": "开仓时标的价格",
    "exit spot": "平仓时标的价格",
    "opened": "开仓时间",
    "closed": "平仓时间",
    "engine": "引擎",
    "status": "状态",
    "{count} new engine trade(s) opened": "引擎新开了 {count} 笔交易",
    "Owner control changed: {change}": "Owner 控制项已更改：{change}",
    "An Owner control on Mingstreet changed (a stop on new trades, avoided names or the risk "
    "dial). Question what it assumes and what it affects.": (
        "Mingstreet 上的 Owner 控制项发生了变化（暂停新交易、回避的标的或风险档位）。"
        "请就它的假设和影响提问。"
    ),
    "Owner control changed": "Owner 控制项已更改",
    "(no text)": "（无文字）",
    "Journal entry {id}: {text}": "日志条目 {id}：{text}",
    "Postmortems": "复盘",
    "New journal entry {id}": "新的日志条目 {id}",
    "A new forward-looking call in the journal. Question its premises, what would prove it "
    "wrong, and the events before its by-date.": (
        "日志中有一条新的前瞻判断。请就它的前提、什么情况能证明它错了，以及截止日期前的事件提问。"
    ),
    "Data health": "数据健康",
    "Decision sources": "决策来源",
    "Journal call {id} on {symbol}": "日志判断 {id}（{symbol}）",
    "Journal call {id}": "日志判断 {id}",
    "direction": "方向",
    "target price": "目标价",
    "by date": "截止日期",
    "confidence": "置信度",
    "Newly failing on Mingstreet: {check} ({detail})": (
        "Mingstreet 上新出现的失败：{check}（{detail}）"
    ),
    "Audit checks newly failing: {names}. Question which open positions, picks and engine "
    "decisions today rest on what they cover.": (
        "新失败的审计检查：{names}。请就今天哪些持仓、推荐和引擎决策依赖它们所覆盖的内容提问。"
    ),
    "Review {id} queued on the newly failing audit checks": "已针对新失败的审计检查排队评审 {id}",
    "trades": "交易",
    "engines and controls": "引擎与控制项",
    "journal": "日志",
    "data health": "数据健康",
    "every source failed: {errors}": "所有来源都失败了：{errors}",
    "Decision-source sweep could not read {error}": "决策来源扫描无法读取 {error}",
    "{decisions} decision(s) and outcome(s) recorded, {problems} problem(s) logged": (
        "已记录 {decisions} 个决策和结果，{problems} 个事件"
    ),
    "nothing new": "没有新内容",
    "{group} pick": "{group} 推荐",
    "no new picks in the {run} run": "{run} 这次运行没有新的推荐",
    "New Top Pick from the {run} run ({what}), before it is placed. Question its setup, events "
    "before expiry, overlap with the book, and the gap between model prices and real fills.": (
        "{run} 运行产生了新的 Top Pick（{what}），尚未下单。请就它的建仓逻辑、到期前的事件、"
        "与现有持仓的重叠，以及模型价格与实际成交价的差距提问。"
    ),
    "{count} new pick(s) in the {run} run: {symbols}; {queued} review(s) queued": (
        "{run} 运行有 {count} 个新推荐：{symbols}；已排队 {queued} 次评审"
    ),
    "the {run} Top Picks run has not been published yet": "{run} 的 Top Picks 运行结果尚未发布",
    "the {run} Top Picks run was not published within {minutes} minutes (latest results built "
    "{built})": (
        "{run} 的 Top Picks 运行结果在 {minutes} 分钟内没有发布（最新结果生成于 {built}）"
    ),
    "at an unknown time": "未知时间",
    "trade {id} opened by this run": "本次运行开仓的交易 {id}",
    # The confirmation form the Claude app shows (MCP elicitation)
    "Dismiss: a bad question": "驳回：这个问题不好",
    "Open it again": "重新打开",
    "Yes, record this as my answer": "是的，记为我的回复",
    "Yes, dismiss it": "是的，驳回",
    "Why (optional)": "理由（可选）",
    "QuestionMe: record this as your answer?": "QuestionMe：要把这条记为你的回复吗？",
    "Question: {text}": "问题：{text}",
    "Your answer: {label}": "你的回复：{label}",
    "Your note: {text}": "你的备注：{text}",
    "{count} days": "{count} 天",
    "{count} minutes": "{count} 分钟",
    "No backup folder is set. Run `questionme setup` or pass --to <folder>.": (
        "还没有设置备份文件夹。请运行 `questionme setup`，或使用 --to <folder>。"
    ),
    "{folder} is inside the data folder; a backup there is lost with the data. Choose a "
    "folder elsewhere, ideally on another disk or a synced drive.": (
        "{folder} 在数据文件夹里面，数据丢失时备份也会一起丢失。请换一个文件夹，"
        "最好在另一块磁盘或同步盘上。"
    ),
    # Folder and file checks, settings file, keychain and model calls
    "data folder": "数据文件夹",
    "backup folder": "备份文件夹",
    "settings folder": "设置文件夹",
    "visuals folder": "图片文件夹",
    "sandbox scratch folder": "沙盒临时文件夹",
    "backup file": "备份文件",
    "export file": "导出文件",
    "bundle file": "诊断包文件",
    "Cannot use {path} as the data folder ({error}). Choose a folder you can write to, "
    "outside every git repository, and set {env} to it.": (
        "无法把 {path} 用作数据文件夹（{error}）。请选择一个可写入、"
        "且不在任何 git 仓库中的文件夹，并把 {env} 设为它。"
    ),
    "Refusing to use {path} as the {purpose}: it is inside the git working tree at "
    "{worktree}, so git could see private data. Choose a folder outside every git "
    "repository (for example the default, {default}), or set {env} to one.": (
        "拒绝把 {path} 用作{purpose}：它在 {worktree} 的 git 工作区内，git 可能看到私密数据。"
        "请选择一个不在任何 git 仓库中的文件夹（例如默认的 {default}），"
        "或把 {env} 设为这样的文件夹。"
    ),
    "No {name} found. Run `questionme setup` to store it in the keychain, or set {env}.": (
        "找不到 {name}。请运行 `questionme setup` 把它存入钥匙串，或设置 {env}。"
    ),
    "No system keychain is available here. Set {env} in your environment instead.": (
        "这里没有可用的系统钥匙串。请改为在环境变量中设置 {env}。"
    ),
    "The keychain refused to store {name}: {error}": "钥匙串拒绝保存 {name}：{error}",
    "No system keychain is available here, so the sign-in cannot be kept.": (
        "这里没有可用的系统钥匙串，因此无法保存登录状态。"
    ),
    "No model is configured. Run `questionme setup`.": (
        "还没有配置模型。请运行 `questionme setup`。"
    ),
    "Fix the file by hand, or move it aside (for example to {name}) and run "
    "`questionme setup` to write a new one.": (
        "请手动修正这个文件，或把它移到别处（例如改名为 {name}），"
        "再运行 `questionme setup` 写一个新的。"
    ),
    "{path} could not be read ({error}).": "无法读取 {path}（{error}）。",
    "{path} is not valid QuestionMe settings:": "{path} 不是有效的 QuestionMe 设置：",
    "Refusing to save settings: a value looks like a key or token. Keys go in the keychain "
    "(`questionme setup`) or an environment variable, never in settings.": (
        "拒绝保存设置：有一个值看起来像密钥或令牌。密钥应存入钥匙串（`questionme setup`）"
        "或环境变量，绝不能写进设置。"
    ),
    "Provider {name} is not set up. Run `questionme setup`.": (
        "模型服务商 {name} 还没有设置。请运行 `questionme setup`。"
    ),
    "Content from {source} may not be sent to any model.": (
        "来自 {source} 的内容不能发送给任何模型。"
    ),
    "Content from {source} may only go to a model on this machine; {name} is not local.": (
        "来自 {source} 的内容只能发送给本机上的模型；{name} 不在本机。"
    ),
    "per-call": "单次调用",
    "this month's": "本月",
    "this review's": "本次评审",
    "Refused: this call could cost up to {worst}, and {scope} spend is {spent} of a {cap} cap.": (
        "已拒绝：这次调用最多可能花费 {worst}，而{scope}的花费已达 {spent}，上限为 {cap}。"
    ),
    "Raise it with `questionme caps set call <dollars>`.": (
        "可用 `questionme caps set call <dollars>` 提高上限（单位为美元）。"
    ),
    "Raise it with `questionme caps set monthly <dollars>`, or wait for the next month (UTC).": (
        "可用 `questionme caps set monthly <dollars>` 提高上限（单位为美元），或等到下个月（UTC）。"
    ),
    "A review's budget comes from `questionme caps set review` (reviews you start), "
    "`questionme caps set scheduled-review`, or the PR check's `max_cost_usd`.": (
        "评审的预算来自 `questionme caps set review`（你自己发起的评审）、"
        "`questionme caps set scheduled-review`，或 PR 检查的 `max_cost_usd`。"
    ),
    "digest folder": "晨报文件夹",
    "learning folder": "学习报告文件夹",
    "snapshot folder": "快照文件夹",
    "empty value": "值为空",
    "value is too long to be a key": "这个值太长，不像是密钥",
    "value contains a line break; paste the key on one line": "值里有换行；请把密钥粘贴成一行",
    "MCP server {name} needs you to sign in again: run `questionme setup`": (
        "MCP 服务器 {name} 需要你重新登录：请运行 `questionme setup`"
    ),
    "port {port} on this computer is busy, so the sign-in cannot return here ({error}); "
    "close what uses it and run setup again": (
        "这台电脑的端口 {port} 已被占用，登录结果无法返回（{error}）；"
        "请关闭占用它的程序，再运行一次 setup"
    ),
    "sign-in timed out: nothing came back from the browser": "登录超时：浏览器没有返回任何结果",
    "sign-in was refused: {error}": "登录被拒绝：{error}",
    "no example named {name} (examples: {names})": "没有名为 {name} 的示例（可用示例：{names}）",
    "{dest} already exists and is not an empty folder": "{dest} 已存在，且不是空文件夹",
    "No Anthropic credentials. Run `questionme setup`, set ANTHROPIC_API_KEY, or sign in "
    "with `ant auth login`.": (
        "没有 Anthropic 凭据。请运行 `questionme setup`、设置 ANTHROPIC_API_KEY，"
        "或用 `ant auth login` 登录。"
    ),
    "No OpenAI key. Run `questionme setup` or set OPENAI_API_KEY.": (
        "没有 OpenAI 密钥。请运行 `questionme setup`，或设置 OPENAI_API_KEY。"
    ),
    "review {id} is {status}; start a new one": "评审 {id} 的状态是“{status}”，请开始一次新的评审",
    "proposing concerns": "提出疑点",
    "investigating a concern": "调查疑点",
    "evaluating a concern": "评估疑点",
    "writing questions": "撰写问题",
    "the budget ran out first: {error}": "预算先用完了：{error}",
    "the model wrote no question for it": "模型没有为它写出问题",
    "the model wrote no question": "模型没有写出问题",
    "it could not read the target itself, so nothing it asks was checked against the "
    "target's own data": (
        "它没能读到评审对象本身，所以它提出的问题都没有对照评审对象自己的数据核实过"
    ),
    "nothing of the target could be read: every read failed, was refused or was too large "
    "(see the review's log)": (
        "评审对象的内容一项也没读到：每次读取都失败了、被拒绝了或内容太大（见这次评审的日志）"
    ),
    "proposing concerns failed, so parts of the target were not looked at": (
        "提出疑点这一步失败了，所以评审对象有部分内容没有检查到"
    ),
    "{count} concern(s) it found have no question because writing one failed: {concerns}": (
        "发现的 {count} 个疑点因为撰写问题失败，没有对应的问题：{concerns}"
    ),
    "{count} concern(s) it found have no question because the question showed numbers no "
    "calculation or source gave: {concerns}": (
        "发现的 {count} 个疑点没有对应的问题，因为问题中的数字不是来自任何计算或来源：{concerns}"
    ),
    "the numbers check refused the question's wording": "数字核对拒绝了问题的措辞",
    "some concerns were judged without the investigation or check they needed": (
        "部分疑点没有经过所需的调查或检查就做了判断"
    ),
    "Incomplete: {parts}. What failed: {failed}. Review again.": (
        "未完成：{parts}。失败的步骤：{failed}。请重新评审。"
    ),
    "{path} is not valid schedule settings:": "{path} 不是有效的定时任务设置：",
    "Refusing to save schedule settings: a value looks like a key or token.": (
        "拒绝保存定时任务设置：有一个值看起来像密钥或令牌。"
    ),
    "database schema v{current} is newer than this QuestionMe (v{latest}); upgrade QuestionMe": (
        "数据库结构版本 v{current} 比当前 QuestionMe 支持的版本（v{latest}）新；请升级 QuestionMe"
    ),
    # Merged from main: settings versions, exam costs, labels, keychain copy, scheduler fixes
    "This version of QuestionMe ({version}) does not know {keys}. If a guide told you to add "
    "it, it may describe a newer version than yours: update QuestionMe (docs/install.md says "
    "how), or remove the setting.": (
        "当前版本的 QuestionMe（{version}）不认识 {keys}。如果是某份指南让你添加的，"
        "它说的可能是比你更新的版本：请升级 QuestionMe（方法见 docs/install.md），或删除这项设置。"
    ),
    "This version of QuestionMe ({version}) does not know {keys}. If a guide told you to add "
    "them, it may describe a newer version than yours: update QuestionMe (docs/install.md "
    "says how), or remove the setting.": (
        "当前版本的 QuestionMe（{version}）不认识 {keys}。如果是某份指南让你添加的，"
        "它说的可能是比你更新的版本：请升级 QuestionMe（方法见 docs/install.md），或删除这些设置。"
    ),
    "unknown version": "未知版本",
    "no code": "没有返回授权码",
    "; a try-out: only a full run of {count} items can count": (
        "；这是试测：只有 {count} 道题的完整测验才计入"
    ),
    "{correct}/{total} right (needs {threshold})": "答对 {correct}/{total}（需要 {threshold}）",
    ": latest {result}": "：最近一次 {result}",
    "A topic is on while all its full runs on the current exam together score the pass mark; "
    "a run on an earlier version of the exam no longer counts.": (
        "一个领域在当前版本能力测验上的所有完整测验合计达到及格线时即为开启；"
        "在旧版能力测验上的测验不再计入。"
    ),
    "Topic on": "领域已开启",
    "Topic off": "领域未开启",
    "{state} ({correct}/{total} over {count} full runs)": (
        "{state}（{count} 次完整测验共答对 {correct}/{total}）"
    ),
    " Each exam's cost is shown as it finishes.": "每项测验完成时会显示它的花费。",
    "stopped: {error}. Cost {cost}": "已停止：{error}。花费 {cost}",
    "resuming a stopped run (seed {seed}): {count} answer(s) already paid for are kept": (
        "接着上次停下的测验继续（随机种子 {seed}）：已付费的 {count} 个回答会保留"
    ),
    "the model now answers as another version than the kept answers did, so they no longer "
    "count and this exam starts again": (
        "模型现在以另一个版本作答，与保留的回答不同，所以这些回答不再计入，这场测验重新开始"
    ),
    "Could not keep the answers so far ({error}); the run goes on.": (
        "无法保存目前的回答（{error}）；测验继续进行。"
    ),
    "{count} answer(s) kept: the next `questionme exams run` resumes this exam instead of "
    "asking them again.": (
        "已保留 {count} 个回答：下次运行 `questionme exams run` 会接着这场测验继续，不会重新提问。"
    ),
    "{count} answer(s) from stopped runs are kept and not asked again.": (
        "之前停下的测验中有 {count} 个回答已保留，不会再问一遍。"
    ),
    "The cost is not known: QuestionMe has no prices for this model. Check the provider's "
    "prices before you start.": (
        "费用未知：QuestionMe 没有这个模型的价格。开始前请先查看服务商的价格。"
    ),
    "{result}. Cost {cost}. {topic}": "{result}。花费 {cost}。{topic}",
    "Spent {cost}. Seed {seed}. Reviews inspect the topics marked on.": (
        "共花费 {cost}。随机种子 {seed}。评审会检查标为开启的领域。"
    ),
    "Model spend this month: {spent} (no monthly cap).": "本月模型花费：{spent}（未设每月上限）。",
    "Model spend this month: {spent} of your {cap} cap, which exams count toward; if they "
    "reach it, the rest stop and reviews wait for next month or a higher cap "
    "(`spend.monthly_usd` in settings).": (
        "本月模型花费：{spent}，每月上限 {cap}，能力测验也计入其中；达到上限后，"
        "其余测验会停止，评审要等到下个月或提高上限后才能继续（设置中的 `spend.monthly_usd`）。"
    ),
    "labels: {labels}": "标签：{labels}",
    "about {name}": "评审对象：{name}",
    "About: {name}": "评审对象：{name}",
    "your priority: {name}": "你的优先事项：{name}",
    "SEC contact: {name} <{email}>, from your git settings. SEC EDGAR receives it with every "
    "lookup (the SEC asks automated clients for one). Change it with --sec-name and "
    "--sec-email.": (
        "SEC 联系人：{name} <{email}>，取自你的 git 设置。每次查询 SEC EDGAR 都会附带它"
        "（SEC 要求自动化客户端提供联系人）。可用 --sec-name 和 --sec-email 更改。"
    ),
    "Note: Ollama gives models a 4k-token context on computers with less than 24 GiB of GPU "
    "memory, too small for a review step's prompt and answer. Raise it to at least 64000, "
    "Ollama's advice for agents and coding tools: start Ollama with `OLLAMA_CONTEXT_LENGTH="
    "64000 ollama serve`, or use the context length slider in the Ollama app's settings.": (
        "注意：在 GPU 显存小于 24 GiB 的电脑上，Ollama 只给模型 4k token 的上下文，"
        "装不下一个评审步骤的提示词和回答。请至少调到 64000（Ollama 对智能体和编程工具的建议）："
        "用 `OLLAMA_CONTEXT_LENGTH=64000 ollama serve` 启动 Ollama，"
        "或在 Ollama 应用的设置中拖动上下文长度滑块。"
    ),
    "the background scheduler and Claude's apps cannot see it": (
        "后台调度程序和 Claude 应用都看不到它"
    ),
    "Note: {unseen}. To fix: {command}": "注意：{unseen}。解决方法：{command}",
    "It is only in your shell, so {unseen}. Keep a copy in the system keychain?": (
        "它只存在于你的 shell 中，所以{unseen}。要在系统钥匙串中保存一份副本吗？"
    ),
    "Model key: copied to the system keychain ({keychain}).": (
        "模型密钥：已复制到系统钥匙串（{keychain}）。"
    ),
    "Model key NOT copied: {error}": "模型密钥未复制：{error}",
    "none stored, and {host} is not on this computer, so it most likely needs one": (
        "未保存，而 {host} 不在这台电脑上，所以很可能需要密钥"
    ),
    "none stored (a server on this computer usually needs none)": (
        "未保存（本机上的服务器通常不需要密钥）"
    ),
    " (fine if you signed in with `ant auth login`)": (
        "（如果你已用 `ant auth login` 登录，这样也可以）"
    ),
    "in the system keychain (your {where} is used first where it is set)": (
        "在系统钥匙串中（设置了{where}时会优先使用它）"
    ),
    "installed, but {agent} has not loaded it, so it does not run": (
        "已安装，但 {agent} 没有加载它，所以不会运行"
    ),
    "questionme schedule install (it shows why it could not load)": (
        "questionme schedule install（会显示无法加载的原因）"
    ),
    " Skipped until this model passes their exam: {domains}.": (
        "在这个模型通过相应能力测验之前跳过：{domains}。"
    ),
    " Looked at, but no check applied: {domains}.": "看过，但没有适用的检查项：{domains}。",
    "This model may ask only about topics whose exam it has passed. `questionme exams` shows "
    "where each stands (setup may still be running them); `questionme exams run` takes them.": (
        "这个模型只能就已通过能力测验的领域提问。`questionme exams` 显示各领域的进度"
        "（设置可能仍在后台运行测验）；`questionme exams run` 进行测验。"
    ),
    "launchctl bootstrap failed: {error}. {fix}": "launchctl bootstrap 失败：{error}。{fix}",
    "systemctl failed: {error}. {fix}": "systemctl 失败：{error}。{fix}",
    "Check that System Settings > General > Login Items & Extensions lets it run in the "
    "background (it may be listed as python3), then run `questionme schedule install`": (
        "请在“系统设置 > 通用 > 登录项与扩展”中确认允许它在后台运行（它可能显示为 python3），"
        "然后运行 `questionme schedule install`"
    ),
    "Then run `questionme schedule install`": "然后运行 `questionme schedule install`",
    "This system has no systemd user services, so run `questionme schedule tick` every 5 "
    "minutes another way (cron, for example)": (
        "这个系统没有 systemd 用户服务，请用其他方式（例如 cron）每 5 分钟运行一次 "
        "`questionme schedule tick`"
    ),
    "It needs a systemd user session: log in normally (not over plain SSH), or run "
    "`loginctl enable-linger $USER`, then run `questionme schedule install`": (
        "它需要 systemd 用户会话：请正常登录（不要只通过 SSH），或运行 "
        "`loginctl enable-linger $USER`，然后运行 `questionme schedule install`"
    ),
    "exit status {code}": "退出状态 {code}",
    # Text QuestionMe itself writes into a question (in the question's language)
    "You marked this as addressed, needs work on {when}: {text}": (
        "你在 {when} 把这个问题标为“已处理，仍需跟进”：{text}"
    ),
    " Your note: {note}": "你的备注：{note}",
    'What is the fix for "{original}", and what will show that it worked?': (
        "“{original}”的修复方案是什么？怎样能确认它奏效了？"
    ),
    "You marked the original question as needing work on {when}": (
        "你在 {when} 把原问题标为仍需跟进"
    ),
    "Only you know what fix is planned. QuestionMe rechecks the target once it changes.": (
        "只有你知道打算怎么修复。评审对象有变化后，QuestionMe 会重新检查。"
    ),
    "Found: {summary}": "已查明：{summary}",
    "Looked for a way to check it with its tools: {note}": ("尝试过用自己的工具核查：{note}"),
    "An answer from you.": "需要你的回答。",
    "If this holds: {statement}": "假如以下情况属实：{statement}",
    "Its tools established the problem (see what was checked); what to do about it is the "
    "user's judgement.": (
        "QuestionMe 的工具已经查明了这个隐患（见已核查的内容）；接下来怎么处理，需要你来判断。"
    ),
    "Its tools could not settle it.": "QuestionMe 的工具无法查明这一点。",
    "{note} Only the user can answer because: {reason}": "{note}只有你能回答：{reason}",
    "Looked for a way to check it with its tools, and found none.": (
        "尝试过用自己的工具核查，但没有找到办法。"
    ),
    "Computed ad hoc: ran code this review wrote, {name} (not a tested function).": (
        "临时计算：运行了本次评审自己编写的代码 {name}（不是经过测试的函数）。"
    ),
    "Ran the tested calculation {name}.": "运行了经过测试的计算 {name}。",
    "Listed {locator}.": "列出了 {locator} 的内容。",
    "Read {locator}.": "读取了 {locator}。",
    "A call it made failed (its log has the details).": "有一次调用失败了（详情见评审日志）。",
    "Not checked by its tools: this question rests on a concern they could not check.": (
        "未经工具核实：这个问题基于一个工具无法核查的疑点。"
    ),
    "It could change a decision that rests on it.": "它可能改变依赖于此的决定。",
    # A model per review step (`questionme models`)
    "reads the target and maps what it claims": "读取评审对象，梳理它的各项主张",
    "picks which knowledge-pack checks apply": "挑选适用的知识包检查项",
    "proposes what could be wrong or assumed": "提出可能出错或隐含假设的地方",
    "plans the read-only lookups that test each concern": "规划只读查询，逐一检验每个疑点",
    "pulls the numbers a pack check needs from what was read": "从读取的内容中提取检查项需要的数字",
    "judges whether the evidence settles a concern": "判断证据能否解决某个疑点",
    "writes the questions": "撰写问题",
    "checks whether QuestionMe could answer a question itself": (
        "检查 QuestionMe 能否自己回答某个问题"
    ),
    "rewrites a vague question to name what is involved": "改写含糊的问题，点明涉及的对象",
    "words a question when the target itself is unclear": "评审对象本身不清楚时，撰写澄清问题",
    "Steps (this month's spend in brackets):": "各步骤（方括号内为本月花费）：",
    "[{cost}, {calls} calls]": "[{cost}，{calls} 次调用]",
    "<- uses {model}": "<- 使用 {model}",
    "Exams this month: {cost}, {calls} calls.": "本月能力测验：{cost}，{calls} 次调用。",
    "Your reviews use {count} models. A review inspects a topic only when each of them has "
    "passed its exam (`questionme exams`).": (
        "你的评审使用了 {count} 个模型。只有每个模型都通过了某个领域的能力测验，"
        "评审才会检查该领域（`questionme exams`）。"
    ),
    "Give a step its own model: `questionme models set <step> <provider> <model>`": (
        "为某个步骤单独指定模型：`questionme models set <step> <provider> <model>`"
    ),
    "Back to the review model: `questionme models reset <step>`": (
        "改回使用评审模型：`questionme models reset <step>`"
    ),
    "The PR check picks its own model in questionme-pr-check.toml (docs/pr-check.md).": (
        "PR 检查在 questionme-pr-check.toml 中单独指定模型（见 docs/pr-check.md）。"
    ),
    "{step} is not a review step. Steps: {steps}": "{step} 不是评审步骤。可用步骤：{steps}",
    "unknown provider {provider}; use one of {providers}": (
        "未知的服务商 {provider}；请使用以下之一：{providers}"
    ),
    "Choose a model with `questionme setup` first.": "请先用 `questionme setup` 选择模型。",
    "Note: every step on {provider} now goes to {url} (it was {current}).": (
        "注意：所有使用 {provider} 的步骤现在都会发送到 {url}（原来是 {current}）。"
    ),
    "QuestionMe has no price for {model}, so its calls are costed at the provider's highest "
    "rate and most would go over the per-call spend cap. Add --price-in and --price-out.": (
        "QuestionMe 没有 {model} 的价格，所以它的调用会按该服务商的最高费率估算，"
        "大多数调用都会超出单次调用的花费上限。请加上 --price-in 和 --price-out。"
    ),
    "Saved: every review step uses {model}.": "已保存：所有评审步骤都使用 {model}。",
    "Saved: the {step} step uses {model}.": "已保存：{step} 步骤使用 {model}。",
    "Saved: every review step uses {model}, except {steps}, which keep their own model.": (
        "已保存：除 {steps} 保留各自的模型外，所有评审步骤都使用 {model}。"
    ),
    "name a step, or use --all": "请指定一个步骤，或使用 --all",
    "Nothing to reset: those steps already use the review model.": (
        "无需重置：这些步骤已经在使用评审模型。"
    ),
    "Reset: {steps}.": "已重置：{steps}。",
    "{provider} key: using the one in your {where}.": "{provider} 密钥：使用{where}中的密钥。",
    "{provider} API key (Enter to skip)": "{provider} API 密钥（按 Enter 跳过）",
    "No {provider} key, so this step would fail. Run this again with --key-stdin, or set "
    "{variable}.": (
        "没有 {provider} 密钥，这个步骤会失败。请加上 --key-stdin 重新运行，或设置 {variable}。"
    ),
    "{provider} key NOT stored: {error}": "{provider} 密钥未保存：{error}",
    "{provider} key: stored in the system keychain ({keychain}).": (
        "{provider} 密钥：已存入系统钥匙串（{keychain}）。"
    ),
    "Reviews inspect a topic only when every model they use has passed its exam: {model} "
    "still needs {missing} of {total}. Run: `questionme exams run`": (
        "只有评审使用的每个模型都通过了某个领域的能力测验，评审才会检查该领域："
        "{model} 在 {total} 项中还有 {missing} 项需要通过。请运行：`questionme exams run`"
    ),
    "by step: {steps} (`questionme models` gives a step a cheaper model)": (
        "按步骤：{steps}（`questionme models` 可以给某个步骤换用更便宜的模型）"
    ),
    "every step": "所有步骤",
    "Review model {n} of {count}: {model} ({steps})": "评审模型 {n}/{count}：{model}（{steps}）",
    "Reviews inspect a topic only when every model above has it on.": (
        "只有上面每个模型都开启了某个领域，评审才会检查该领域。"
    ),
    "Skipping the {count} exam(s) {model} has passed (`--all` takes them again).": (
        "跳过 {model} 已通过的 {count} 项能力测验（`--all` 会重新测验）。"
    ),
    "{model} ({count} exam(s))": "{model}（{count} 项能力测验）",
    "Exams for {model}:": "{model} 的能力测验：",
    "Spent {cost}. Seed {seed}. Reviews inspect the topics marked on for every model.": (
        "共花费 {cost}。随机种子 {seed}。评审会检查对每个模型都标为开启的领域。"
    ),
    "; review steps with their own model: {steps}": "；单独指定模型的评审步骤：{steps}",
    "{steps} on {model}": "{steps} 使用 {model}",
    "the {models} models your reviews use took {count} exam(s) so far, and no domain is on "
    "for all of them (or they took them on an earlier version of the exam), so reviews skip "
    "every domain; `questionme exams` shows each model's scores": (
        "你的评审使用的 {models} 个模型目前参加了 {count} 项能力测验，没有一个领域对所有模型都开启"
        "（或者是在旧版能力测验上参加的），所以评审会跳过所有领域；"
        "`questionme exams` 会显示每个模型的分数"
    ),
    "no domain's exam is passed by all {models} models your reviews use yet, and reviews skip "
    "every domain until one is (the coverage line lists what was skipped)": (
        "你的评审使用的 {models} 个模型还没有共同通过任何领域的能力测验，"
        "在此之前评审会跳过所有领域（覆盖范围一行会列出跳过的内容）"
    ),
    "{passed} of {total} domains switched on for all {models} models your reviews use; "
    "reviews skip the rest (`questionme exams` shows each; `questionme exams run` takes the "
    "ones not passed)": (
        "{total} 个领域中有 {passed} 个对你的评审使用的全部 {models} 个模型都已开启，"
        "评审会跳过其余领域（`questionme exams` 列出每个领域；"
        "`questionme exams run` 会测验尚未通过的领域）"
    ),
    # Pausing QuestionMe (`questionme pause` / `questionme resume`)
    "QuestionMe is {pause}, so no scheduled job runs, even by hand (`questionme resume` ends "
    "the pause). A review you start yourself (`questionme review`) still runs.": (
        "QuestionMe {pause}，因此不运行任何定时任务，手动运行也不行（`questionme resume` "
        "可结束暂停）。你自己发起的评审（`questionme review`）仍会运行。"
    ),
    # Source policies that name no source (questionme doctor)
    "source_policies has keys that name no source QuestionMe reads here, so they keep "
    "nothing from the model: {names}": (
        "source_policies 中有些键不对应 QuestionMe 在这里读取的任何数据源，"
        "因此不会对模型隐瞒任何内容：{names}"
    ),
    "Fix the names in settings.json: a source is file:, git:, github:, https:, mcp:<server> "
    "(one you set up) or a free-data source such as fred": (
        "请修改 settings.json 中的名称：数据源可以是 file:、git:、github:、https:、"
        "mcp:<服务器>（须是你已设置的）或免费数据源（如 fred）"
    ),
    # A misspelt job name under "enabled" in schedule.json
    "{name} (did you mean {match}?)": "{name}（是不是想写 {match}？）",
    "schedule.json switches a job that does not exist, so it changes nothing: {names}. "
    "`questionme schedule jobs` lists the names.": (
        "schedule.json 开关了不存在的任务，因此不起任何作用：{names}。"
        "`questionme schedule jobs` 会列出所有任务名。"
    ),
    "paused until you run `questionme resume`": "已暂停，直到你运行 `questionme resume`",
    "paused until {until}": "已暂停，直到 {until}",
    "paused: nothing runs until `questionme resume`, or the pause ends": (
        "已暂停：在你运行 `questionme resume` 或暂停到期之前，不会运行任何任务"
    ),
    "{pause}: no job runs and no scheduled review starts": (
        "{pause}：不运行任何任务，也不启动定时评审"
    ),
    "give --days or --hours, not both": "请只给出 --days 或 --hours 其中之一",
    "QuestionMe is now {pause}.": "QuestionMe 现在{pause}。",
    "Until then no sweep, digest, follow-up or scheduled review runs, so nothing calls a "
    "model in the background. Scheduled backups still run.": (
        "在此之前不会运行定时扫描、晨报、跟进或定时评审，因此后台不会调用模型。"
        "定时备份仍会照常运行。"
    ),
    "Cancelled {count} scheduled review(s) that had not started.": (
        "已取消 {count} 个尚未开始的定时评审。"
    ),
    "Told {count} running scheduled review(s) to stop at their next step.": (
        "已通知 {count} 个正在运行的定时评审在下一步停止。"
    ),
    "{count} review(s) still running; each finishes within its own budget. Stop one with "
    "`questionme reviews <id> --cancel`.": (
        "还有 {count} 个评审正在运行，每个都会在自己的预算内结束。"
        "要停止其中一个，请运行 `questionme reviews <id> --cancel`。"
    ),
    "Reviews you start yourself still run, and the PR check on GitHub runs on its own "
    "(docs/costs.md says how to turn each off).": (
        "你自己发起的评审仍会运行，GitHub 上的 PR 检查也会独立运行（关闭方法见 docs/costs.md）。"
    ),
    "The scheduler is not installed, so nothing was running on a schedule.": (
        "调度程序没有安装，所以本来就没有按计划运行的内容。"
    ),
    "Start again with: questionme resume": "恢复运行：questionme resume",
    "QuestionMe is not paused.": "QuestionMe 没有暂停。",
    "Resumed. Each job starts again from now; what it would have run while paused is "
    "skipped, not reported as missed.": (
        "已恢复。每个任务从现在起重新开始；暂停期间本该运行的内容会被跳过，不会记为错过。"
    ),
    # Spend limits in one place (`questionme caps`)
    "everything together, per calendar month (UTC)": "所有花费合计，按自然月（UTC）计",
    "each review you start": "你发起的每次评审",
    "each model call, at its worst case": "每次模型调用，按最坏情况估算",
    "each scheduled review": "每次定时评审",
    "scheduled reviews queued per day": "每天排队的定时评审数量",
    "Spend limits, each checked before a model call:": "花费上限（每次调用模型前都会检查）：",
    "; {spent} spent so far": "；本月已花 {spent}",
    "Change one: `questionme caps set monthly 20`": (
        "修改其中一项：`questionme caps set monthly 20`"
    ),
    "`none` turns the monthly or per-call cap off. docs/costs.md explains each.": (
        "`none` 可关闭每月或每次调用的花费上限。各项说明见 docs/costs.md。"
    ),
    "unknown limit {name}; choose one of: {names}": "未知的上限 {name}；请从以下选择：{names}",
    "Saved: {name} is now {value} ({what}).": "已保存：{name} 现在是 {value}（{what}）。",
    "{name} cannot be turned off; give an amount": "{name} 不能关闭，请给出一个金额",
    "{name} takes a whole number": "{name} 需要一个整数",
    "{name} takes 0 to 500": "{name} 的取值范围是 0 到 500",
    "{name} takes a dollar amount such as 2.50": "{name} 需要一个美元金额，例如 2.50",
    # Reviews a limit stopped early (`questionme caps`)
    "spend": "花费",
    "time": "时间",
    "tool calls": "工具调用",
    "rounds": "轮数",
    "{cause} {count}": "{cause} {count} 次",
    "In the last 30 days {stopped} of {finished} scheduled reviews stopped at a limit before "
    "checking everything ({causes}). They still wrote their questions.": (
        "过去 30 天里，{finished} 次定时评审中有 {stopped} 次在查完所有内容之前就达到了上限"
        "（{causes}）。这些评审仍然写出了问题。"
    ),
    "In the last 30 days {stopped} of {finished} reviews you started stopped at a limit before "
    "checking everything ({causes}). They still wrote their questions.": (
        "过去 30 天里，你发起的 {finished} 次评审中有 {stopped} 次在查完所有内容之前就达到了上限"
        "（{causes}）。这些评审仍然写出了问题。"
    ),
    "`questionme caps set scheduled-review <dollars>` gives each one more to spend, or "
    "`questionme models set investigate <provider> <model>` makes its busiest step cheaper.": (
        "`questionme caps set scheduled-review <dollars>` 可以给每次评审更多花费额度，"
        "`questionme models set investigate <provider> <model>` 可以让调用最多的步骤更便宜。"
    ),
    "`questionme caps set review <dollars>` gives each one more to spend, or "
    "`questionme models set investigate <provider> <model>` makes its busiest step cheaper.": (
        "`questionme caps set review <dollars>` 可以给每次评审更多花费额度，"
        "`questionme models set investigate <provider> <model>` 可以让调用最多的步骤更便宜。"
    ),
    "A review has {minutes} minutes and {calls} tool calls; those two are fixed. Fewer topics "
    "or files (`questionme review <target> --skip-domain` or `--only`) leave it less to do.": (
        "每次评审有 {minutes} 分钟和 {calls} 次工具调用，这两项是固定的。"
        "少查一些主题或文件（`questionme review <target> --skip-domain` 或 `--only`）"
        "能让它要做的事更少。"
    ),
    "A review takes at most {rounds} rounds of looking, whatever it may spend, so a larger "
    "cap does not change those.": (
        "每次评审最多查 {rounds} 轮，不论还能花多少钱，所以调高上限改变不了这些。"
    ),
    # Review scope and the preview before a review starts (`questionme review`, settings)
    "Start it? (`--yes` skips this; `questionme settings set preview off` stops asking)": (
        "开始吗？（`--yes` 跳过这一步；`questionme settings set preview off` 以后不再询问）"
    ),
    "Not started.": "未开始。",
    "topics, comma-separated (a slug, number or pack id), or none": (
        "领域，用逗号分隔（标识名、编号或知识包 id），或 none"
    ),
    "file patterns, comma-separated (such as node_modules/*), or none": (
        "文件模式，用逗号分隔（例如 node_modules/*），或 none"
    ),
    "Reviews you start:": "你发起的评审：",
    " Left out as you asked: {domains}.": " 按你的要求未纳入：{domains}。",
    "tested calculations in the sandbox": "沙箱中经过测试的计算",
    "tested calculations, and short calculations of its own when none fits (labelled "
    "computed ad hoc), in the sandbox": (
        "沙箱中经过测试的计算；没有合适的计算时，还有它自己写的简短计算（标注为“临时计算”）"
    ),
    "estimated cost: ${low} to ${high} ({basis}); this review stops at ${cap}": (
        "预计花费：${low} 至 ${high}（{basis}）；本次评审最多花费 ${cap}"
    ),
    "estimated cost: more than this review's ${cap} cap ({basis}), so it will likely stop at "
    "${cap} with some concerns left unchecked": (
        "预计花费：超过本次评审 ${cap} 的上限（{basis}），所以很可能在 ${cap} 处停下，"
        "部分疑点会来不及检查"
    ),
    "your last {count} reviews of this depth, about ${median} each": (
        "你最近 {count} 次同等深度的评审，每次约 ${median}"
    ),
    "typical use for a review, at a guessed price for an unknown model": (
        "按一次评审的典型用量估算，未知模型按估计价格计"
    ),
    "typical use for a review at your model's price": "按一次评审的典型用量和你的模型价格估算",
    "About to review {name} ({locator})": "即将评审 {name}（{locator}）",
    "topics it may question: {count} whose exams your model passed": (
        "可提问的领域：{count} 个（你的模型已通过其能力测验）"
    ),
    "topics it may question: none yet (no exam passed)": (
        "可提问的领域：暂无（尚未通过任何能力测验）"
    ),
    "; {count} more once their exams are passed (`questionme exams run`)": (
        "；通过能力测验后还有 {count} 个（`questionme exams run`）"
    ),
    "; ${spent} of ${cap} spent this month": "；本月已花费 ${spent}，上限 ${cap}",
    "free public data: {names}": "免费公开数据：{names}",
    "This month's spend cap is used up, so the review would stop at once.": (
        "本月的花费上限已用完，评审会立即停止。"
    ),
    "depth: {depth}, {low} to {high} questions": "深度：{depth}，{low} 至 {high} 个问题",
    "reads: {sources}": "读取：{sources}",
    "model: {models}": "模型：{models}",
    "the target through {name}": "通过 {name} 读取评审对象",
    "only what you typed (no connector may read the target)": (
        "只有你输入的内容（没有连接器可以读取评审对象）"
    ),
    "also allowed: {names}": "另外允许：{names}",
    "only these topics: {topics}": "只看这些领域：{topics}",
    "leaves out: {topics}": "不纳入：{topics}",
    "only files matching: {patterns}": "只读取匹配这些模式的文件：{patterns}",
    "never reads files matching: {patterns}": "从不读取匹配这些模式的文件：{patterns}",
    "looks things up at: {hosts}": "会查询：{hosts}",
    # Packs on or off, and your own pack folders (`questionme packs`, doctor)
    "Packs": "知识包",
    "built-in": "内置",
    "your folder {folder} (replaces the built-in pack)": "你的文件夹 {folder}（替换内置知识包）",
    "your folder {folder}": "你的文件夹 {folder}",
    "{count} checks": "{count} 个检查项",
    "{on} of {count} checks": "{count} 个检查项中开启 {on} 个",
    "{on} of {count} pack(s) on. `questionme packs off <pack or check>` turns one off; "
    "a topic whose pack is off can still be questioned by open reasoning.": (
        "{count} 个知识包中开启了 {on} 个。用 `questionme packs off <pack or check>` 关闭；"
        "知识包关闭后，它的领域仍可能通过开放推理被提问。"
    ),
    "Left out: {folder}: {why}": "未使用：{folder}：{why}",
    "Turned off but not installed (reviews skip these): {names}. "
    "`questionme packs on <name>` removes one.": (
        "已关闭但未安装（评审会跳过）：{names}。用 `questionme packs on <name>` 移除。"
    ),
    "No pack or check named {names} (`questionme packs list` shows the packs, "
    "`questionme thresholds list` the checks).": (
        "没有名为 {names} 的知识包或检查项（`questionme packs list` 列出知识包，"
        "`questionme thresholds list` 列出检查项）。"
    ),
    "Already off: {names}.": "已经是关闭状态：{names}。",
    "Turned off: {names}. Reviews leave them out from the next one.": (
        "已关闭：{names}。从下一次评审起不再使用。"
    ),
    "Their topics can still be questioned by open reasoning; to stop that too: "
    "`questionme settings set skip-domains <topics>`.": (
        "它们的领域仍可能通过开放推理被提问；如果也不想这样："
        "`questionme settings set skip-domains <topics>`。"
    ),
    "Turned back on: {names}.": "已重新开启：{names}。",
    "{checks} stay off while their pack is off (`questionme packs on {pack}`).": (
        "所属知识包关闭期间，{checks} 仍不会使用（`questionme packs on {pack}`）。"
    ),
    "Not turned off, nothing to do: {names}.": "没有关闭，无需操作：{names}。",
    "{folder} has no pack.toml, and no folder directly in it has one.": (
        "{folder} 中没有 pack.toml，其下一层的文件夹中也没有。"
    ),
    "{folder} is already one of your pack folders.": "{folder} 已经是你的知识包文件夹。",
    "Not added: {folder}: {why}": "未添加：{folder}：{why}",
    "Added your pack(s): {ids}.": "已添加你的知识包：{ids}。",
    "Replacing the built-in pack(s): {ids}. Their topics wait for a new exam run: "
    "`questionme exams run {ids_args}`.": (
        "已替换内置知识包：{ids}。它们的领域需要重新进行能力测验："
        "`questionme exams run {ids_args}`。"
    ),
    "{folder} is not one of your pack folders ({folders}).": (
        "{folder} 不是你的知识包文件夹（{folders}）。"
    ),
    "Removed {folder} from your pack folders (the folder itself is untouched). Reviews "
    "use the built-in pack again for any pack of yours that replaced one.": (
        "已从你的知识包文件夹中移除 {folder}（文件夹本身未改动）。"
        "你曾替换的内置知识包会重新用于评审。"
    ),
    "{count} of your packs or pack folders could not be used, so reviews leave them out: "
    "{problems}": "你的知识包或知识包文件夹中有 {count} 个无法使用，评审不会使用它们：{problems}",
    "you turned off {names}, but no installed pack or check has that name": (
        "你关闭了 {names}，但已安装的知识包和检查项中没有这个名称"
    ),
    "{on} of {count} packs on, {own} of your own, {checks} check(s) off "
    "(`questionme packs list`)": (
        "{count} 个知识包中开启 {on} 个，其中 {own} 个是你自己的，另有 {checks} 个检查项已关闭"
        "（`questionme packs list`）"
    ),
    # Sweeps: open positions with events ahead, Owner Lab tests coming due
    "Open positions with events ahead": "有事件临近的持仓",
    "Tests coming due": "即将到期的测试",
    "earnings {date} {session}": "财报 {date} {session}",
    " (options imply a {implied}% move; past reports moved {past}% on average)": (
        "（期权隐含波动 {implied}%；以往财报平均波动 {past}%）"
    ),
    "{title} on {date}": "{title}（日期 {date}）",
    "news the price may not have taken in: {title}": "股价可能尚未反映的新闻：{title}",
    "{symbol} (held by {held}): {events}": "{symbol}（持有方：{held}）：{events}",
    "You hold {symbol} ({held}) with events ahead: {events}. Question whether each "
    "position's plan accounts for them: its size, its exit, the implied move against past "
    "moves, and what each event could change before expiry.": (
        "你持有 {symbol}（{held}），近期有事件：{events}。"
        "请就每个持仓的计划是否考虑到这些事件提问：仓位大小、退出方式、"
        "隐含波动与以往波动的对比，以及每个事件在到期前可能带来的变化。"
    ),
    " ({have} of {need} {unit})": "（{need} {unit} 中已有 {have}）",
    "{name}: ready to read{count}": "{name}：可以读取结果了{count}",
    "{name}: due {due}, not read yet{count}; now projected for {projected}": (
        "{name}：原定 {due} 到期，尚未读取{count}；现在预计 {projected}"
    ),
    "no date": "无日期",
    "{name}: due {due}{count}": "{name}：{due} 到期{count}",
    "Owner Lab tests are coming due or are past due: {tests}. Their rules: {rules}. "
    "Question whether each can be read as planned: enough data, the rule fixed before the "
    "read, what decision follows from each result, and what an overdue read is waiting for.": (
        "Owner Lab 的测试即将到期或已经逾期：{tests}。它们的规则：{rules}。"
        "请就每个测试能否按计划读取提问：数据是否足够、规则是否在读取前就已固定、"
        "每种结果之后要做什么决定，以及逾期的读取还在等什么。"
    ),
    "none given": "未给出",
    "Review {id} queued on the tests coming due": "已针对即将到期的测试排队评审 {id}",
    "positions with events ahead": "有事件临近的持仓",
    "Owner Lab tests": "Owner Lab 测试",
    "Decision-source sweep could not read {error} (said once; it keeps trying)": (
        "决策来源扫描无法读取 {error}（只提醒一次；会继续尝试）"
    ),
    # What a review did (`questionme reviews <id> --log`, the review page, get_review)
    "Model calls: {count}, ${cost}": "模型调用：{count} 次，${cost}",
    "No run log for this review: it has not run yet, or it ran before logs were kept or in "
    "another data folder.": (
        "这次评审没有运行日志：它还没有运行，或者运行时还没有记录日志，或者日志在另一个数据文件夹中。"
    ),
    "Understanding gate": "理解关卡",
    # The open questions' order (the questions page)
    "Most serious first": "最严重的在前",
    "Newest first": "最新的在前",
    "By what it is about": "按评审对象",
    "By topic": "按主题",
    "Sort": "排序",
    "Sort:": "排序：",
    "Other": "其他",
    "Tool calls: {count} ({failed} failed); sources: {sources}": (
        "工具调用：{count} 次（{failed} 次失败）；来源：{sources}"
    ),
    "{count} of them asked again for something already read: the copy in hand was used, at "
    "no cost.": "其中 {count} 次是再次请求已读过的内容：直接用了手头的副本，没有花费。",
    "(asked for {name})": "（请求的是 {name}）",
    "(already read; copy reused)": "（已读过；沿用副本）",
    "(failed earlier; not tried again)": "（之前已失败；没有再试）",
    "{count} of them asked again for a read that had already failed: it was not tried again, "
    "at no cost.": "其中 {count} 次是再次请求已失败过的读取：没有再试，没有花费。",
    "Why each question was kept, reworked or dropped:": "每个问题被保留、修改或舍弃的原因：",
    "Held back by the attention budget ({count}):": "因注意力预算而暂缓的问题（{count} 个）：",
    "Could not be answered by any tool:": "没有工具能回答：",
    "No question could be written:": "无法写成问题：",
    "Chart, table or other format refused:": "未采用的图表、表格或其他形式：",
    "Model steps that failed:": "失败的模型步骤：",
    "What review {id} did:": "评审 {id} 做了什么：",
    "Every tool call, model call and why each question was kept: `questionme reviews {id} --log`": (
        "每次工具调用、模型调用以及每个问题被保留的原因：`questionme reviews {id} --log`"
    ),
    "What this review did: every tool call, model call and reason": (
        "这次评审做了什么：每次工具调用、模型调用及原因"
    ),
    # Deleting what QuestionMe stored (`questionme delete`)
    "targets": "评审对象",
    "snapshots": "快照",
    "decisions": "决策",
    "reviews": "评审",
    "review rounds": "评审轮次",
    "claims": "论断",
    "evidence": "证据",
    "hypotheses": "假设",
    "findings": "结论",
    "questions": "问题",
    "your answers": "你的回答",
    "problems you logged": "你记录的事件",
    "deliveries": "已发送的晨报",
    "scheduled runs": "定时运行记录",
    "learning proposals": "学习建议",
    "Give --target <id or locator>, or --everything.": (
        "请给出 --target <id 或位置>，或者 --everything。"
    ),
    "everything QuestionMe recorded from your sources": "QuestionMe 从你的来源记录的全部内容",
    "No target {target} (`questionme reviews` shows reviews and their targets; give the id "
    "or the exact locator).": (
        "没有评审对象 {target}（`questionme reviews` 会列出评审及其对象；请给出 id 或准确的位置）。"
    ),
    "{name} ({locator}) and everything recorded about it": "{name}（{locator}）及其全部记录",
    "This deletes {what}:": "这会删除{what}：",
    "no records": "没有记录",
    "{count} file(s): delivered digests, review logs and copies of what was read": (
        "{count} 个文件：已发送的晨报、评审日志和读取内容的副本"
    ),
    "what is in the folder {folder}": "文件夹 {folder} 中的内容",
    "{count} of these target(s) are watched; deleting them stops the watch.": (
        "其中 {count} 个评审对象正在关注中；删除后关注也会停止。"
    ),
    "the folder {folder}": "文件夹 {folder}",
    "{count} broker trade(s) you imported (your broker sign-in stays; "
    "`questionme trades forget` removes it)": (
        "你导入的 {count} 笔券商交易（券商登录会保留；`questionme trades forget` 可以删除它）"
    ),
    "{count} delivered digest(s) also quote other targets and are kept "
    "(`questionme delete --everything` removes them).": (
        "{count} 份已发送的晨报也引用了其他评审对象，因此会保留"
        "（`questionme delete --everything` 会删除它们）。"
    ),
    "Kept: your settings and keys, exam results, cost records{folders}, and any backup you "
    "made.": "保留：你的设置和密钥、能力测验结果、费用记录{folders}，以及你做过的备份。",
    "Nothing to delete.": "没有可删除的内容。",
    "Not deleted: {count} review(s) of it are queued or running ({ids}). Wait for them, or "
    "cancel each with `questionme reviews <id> --cancel`.": (
        "未删除：有 {count} 个相关评审正在排队或运行（{ids}）。请等它们结束，"
        "或用 `questionme reviews <id> --cancel` 逐个取消。"
    ),
    "Delete it? This cannot be undone.": "确定删除吗？删除后无法恢复。",
    "Nothing deleted.": "未删除任何内容。",
    "Deleted {count} record(s).": "已删除 {count} 条记录。",
    # The optional Claude Code hook (`questionme hook`)
    "{path} is not a folder.": "{path} 不是文件夹。",
    "Claude Code was not found here, so there is nothing to add the hook to.": (
        "这里没有找到 Claude Code，所以没有地方可以添加钩子。"
    ),
    "Claude Code's settings were not changed: {detail}": "未改动 Claude Code 的设置：{detail}",
    "Claude Code hook on ({path}).": "Claude Code 钩子已开启（{path}）。",
    "Claude Code hook already on ({path}).": "Claude Code 钩子已经是开启状态（{path}）。",
    "Repositories: {repos}": "仓库：{repos}",
    "Repositories: any repository Claude works in.": "仓库：Claude 工作的任何仓库。",
    "Each new change to engine or data code asks for one review, which shows its estimated "
    "cost first and stays within your spend limits. Start a new Claude Code session to load "
    "the hook. `questionme hook off` turns it off.": (
        "每次对引擎或数据代码的新改动都会请求一次评审，评审会先显示预计费用，并且不会超出你的花费上限。"
        "请新开一个 Claude Code 会话来加载钩子。`questionme hook off` 可以关闭它。"
    ),
    "Turned off in QuestionMe, so it stays quiet, but Claude Code's settings were not "
    "changed: {detail}": (
        "已在 QuestionMe 中关闭，因此它不会再提示，但未改动 Claude Code 的设置：{detail}"
    ),
    "Claude Code hook off.": "Claude Code 钩子已关闭。",
    "Claude Code hook: on ({path}).": "Claude Code 钩子：开启（{path}）。",
    "Claude Code hook: on in QuestionMe, but missing from {path}; run `questionme hook on` "
    "again.": (
        "Claude Code 钩子：在 QuestionMe 中已开启，但 {path} 中没有它；"
        "请再运行一次 `questionme hook on`。"
    ),
    "Claude Code hook: off (it is still in {path}, and stays quiet; `questionme hook off` "
    "removes it).": (
        "Claude Code 钩子：关闭（它仍在 {path} 中，但不会提示；`questionme hook off` 可以移除它）。"
    ),
    "Claude Code hook: off (`questionme hook on` turns it on).": (
        "Claude Code 钩子：关闭（`questionme hook on` 可以开启它）。"
    ),
    "Engine or data code: {patterns}": "引擎或数据代码：{patterns}",
    "off (still in {path}, and quiet)": "关闭（仍在 {path} 中，但不会提示）",
    "on, but missing from {path}, so Claude never runs it": (
        "已开启，但 {path} 中没有它，所以 Claude 从不运行它"
    ),
    "on, but it starts a different QuestionMe install": (
        "已开启，但它启动的是另一个 QuestionMe 安装"
    ),
    "on (`questionme hook status`)": "已开启（`questionme hook status`）",
    # Replaying a past review on the copies of what it read (`questionme replay`)
    "Review {id} has no log in the data folder, so it cannot be replayed.": (
        "评审 {id} 在数据文件夹中没有日志，所以无法重放。"
    ),
    "Review {id} ran before QuestionMe kept copies of what reviews read, so it cannot be "
    "replayed exactly.": (
        "评审 {id} 运行时 QuestionMe 还不保存评审读取内容的副本，所以无法准确重放。"
    ),
    "Review {id} read nothing, so there is nothing to replay.": (
        "评审 {id} 没有读取任何内容，所以没有可重放的。"
    ),
    "No review {id}.": "没有评审 {id}。",
    "Review {id} has not finished yet; replay it once it has.": (
        "评审 {id} 还没有结束；结束后再重放。"
    ),
    "The copies of what review {id} read are gone (deleted with `questionme delete`?), so it "
    "cannot be replayed.": (
        "评审 {id} 读取内容的副本已不存在（是否已用 `questionme delete` 删除？），所以无法重放。"
    ),
    "This runs review {id} again with your model on copies of the {count} item(s) it read. It "
    "cost ${cost}; a replay costs about the same and counts toward your spend limits.": (
        "这会用你的模型，在评审 {id} 读取过的 {count} 项内容的副本上再运行一次。"
        "原评审花费 ${cost}；重放的花费大致相同，并计入你的花费上限。"
    ),
    "{count} of those copies are gone; the replay goes without them.": (
        "其中 {count} 份副本已不存在；重放时不使用它们。"
    ),
    "Start it?": "开始吗？",
    "No model provider is set up yet, so QuestionMe cannot replay a review. Run "
    "`questionme setup`. ({error})": (
        "还没有设置模型提供方，所以 QuestionMe 无法重放评审。请运行 `questionme setup`。（{error}）"
    ),
    "Replaying review {id}...": "正在重放评审 {id}……",
    "Replay of review {id}: {status}, {served} read(s) served from copies, cost ${cost}.": (
        "评审 {id} 的重放：{status}，{served} 次读取由副本提供，花费 ${cost}。"
    ),
    "Error: {error}": "出错：{error}",
    "Questions now ({count}):": "现在的问题（{count}）：",
    "Questions then ({count}):": "当时的问题（{count}）：",
    "Asked for {count} item(s) the original review did not read (refused):": (
        "请求了原评审没有读取的 {count} 项内容（已拒绝）："
    ),
    "{count} copies were gone, so those reads were refused.": (
        "{count} 份副本已不存在，所以这些读取被拒绝。"
    ),
    "The replay's store is in {path}.": "重放的存储在 {path}。",
    # Reading your broker trades (`questionme trades`), the trade check and its questions
    "QuestionMe can see what was filled and what was planned, but not why the trade was made "
    "this way; only you know that.": (
        "QuestionMe 能看到成交了什么、计划了什么，但看不到这笔交易为什么这样做；只有你知道。"
    ),
    "The imported fills behind this question were deleted with `questionme trades forget`.": (
        "这个问题所依据的导入成交记录已用 `questionme trades forget` 删除。"
    ),
    "Calculation trades.compare_to_plan for this position; its inputs and outputs were deleted "
    "with `questionme trades forget`.": (
        "这个持仓的 trades.compare_to_plan 计算；其输入和输出已用 `questionme trades forget` 删除。"
    ),
    "{moment} ET": "美东时间 {moment}",
    "{count} minutes after": "晚 {count} 分钟",
    "{count} hours after": "晚 {count} 小时",
    "{count} day after": "晚 {count} 天",
    "{count} days after": "晚 {count} 天",
    "on a day after": "晚（在截止日之后）",
    "{count} contract is still open": "仍有 {count} 张合约未平仓",
    "{count} contracts are still open": "仍有 {count} 张合约未平仓",
    "{count} share is still open": "仍有 {count} 股未平仓",
    "{count} shares are still open": "仍有 {count} 股未平仓",
    "{count} contract": "{count} 张合约",
    "{count} contracts": "{count} 张合约",
    "{count} share": "{count} 股",
    "{count} shares": "{count} 股",
    "{count} contract of the {contract}": "{count} 张 {contract}",
    "{count} contracts of the {contract}": "{count} 张 {contract}",
    "{count} {symbol} shares": "{count} 股 {symbol}",
    "{items} and {last}": "{items} 和 {last}",
    "Imported fills for this position: {fills}": "这个持仓导入的成交记录：{fills}",
    "bought": "买入",
    "sold": "卖出",
    "added to the {contract} to hold {units}": "加仓 {contract}，使持仓达到 {units}",
    "added {sized}": "加仓 {sized}",
    "{what} in a multi-leg order": "{what}（多腿订单的一部分）",
    "the {source} plan": "{source} 计划",
    "the {source} exit plan": "{source} 平仓计划",
    "The {source} exit plan": "{source} 平仓计划",
    "{contract} with the plan's other legs": "{contract} 及计划中的其他腿",
    "entry": "建仓",
    "exit": "平仓",
    "size after an addition": "加仓后的规模",
    "addition": "加仓",
    "{position} opened {when}": "{position}，开仓于 {when}",
    "{file} row {row}": "{file} 第 {row} 行",
    "and {count} more": "另有 {count} 条",
    "open plan from {source}: {legs}": "来自 {source} 的建仓计划：{legs}",
    "close plan from {source}: {legs}": "来自 {source} 的平仓计划：{legs}",
    "quantity {quantity}": "数量 {quantity}",
    "price {low} to {high}": "价格 {low} 至 {high}",
    "maximum cost {cost}": "最高成本 {cost}",
    "made {when}": "制定于 {when}",
    "valid until {when}": "有效期至 {when}",
    "status blocked": "状态：已阻止",
    "status cancelled": "状态：已取消",
    "the {strike} strike": "行权价 {strike}",
    "the {expiry} expiry": "到期日 {expiry}",
    "a call": "看涨期权",
    "a put": "看跌期权",
    "shares": "股票",
    "a purchase": "买入",
    "a sale": "卖出",
    "bullish": "看涨",
    "bearish": "看跌",
    "neutral": "中性",
    "reached its expiry": "到期",
    "expired": "到期",
    "was assigned": "被指派",
    "was exercised": "行权",
    "ended": "结束",
    "The position differs from {plan}, which named {listed}.": (
        "这个持仓与 {plan}不同，计划写的是{listed}。"
    ),
    "On {when} you {what}, but {plan} named {listed}.": (
        "{when}，你{what}，但 {plan}写的是{listed}。"
    ),
    "On {when} you {what}, but {plan} named {listed}: was the change deliberate, and does the "
    "plan's reasoning still hold for the contract you hold?": (
        "{when}，你{what}，但 {plan}写的是{listed}：这个改动是有意的吗？计划的理由对你实际持有的"
        "合约还成立吗？"
    ),
    "A different strike, expiry or side changes the break-even, the odds and the time the trade "
    "has to work, so the plan's thesis and sizing may no longer describe the position you "
    "actually hold.": (
        "不同的行权价、到期日或方向，会改变盈亏平衡点、胜率和交易起作用所需的时间，所以计划的论点"
        "和仓位规模可能已经不再适用于你实际持有的持仓。"
    ),
    "Say whether the change was deliberate and why; if it was a slip, decide whether to fix the "
    "position or update the plan.": (
        "说明这个改动是否有意以及原因；如果是失误，决定是调整持仓还是更新计划。"
    ),
    "Strike filled": "成交行权价",
    "Strike planned": "计划行权价",
    "Expiry difference (days)": "到期日相差（天）",
    "The position's size differs from {plan}'s by more than the tolerance.": (
        "持仓规模与 {plan}相差超过容差。"
    ),
    "On {when} you {what}; {plan} sized it at {planned} ({pct}% more).": (
        "{when}，你{what}；{plan}定的规模是 {planned}（实际多出 {pct}%）。"
    ),
    "You {what} on {when} where {plan} sized it at {planned} ({pct}% more): what led to the "
    "larger size?": (
        "{when}，你{what}，而 {plan}定的规模是 {planned}（实际多出 {pct}%）：是什么让你用了更大的规"
        "模？"
    ),
    "Size sets how much the trade can lose; a larger position than planned puts more of the "
    "budget at risk than the plan accepted.": (
        "规模决定了这笔交易可能亏多少；持仓比计划大，意味着承受风险的预算超过了计划所接受的。"
    ),
    "On {when} you {what}; {plan} sized it at {planned} ({pct}% fewer).": (
        "{when}，你{what}；{plan}定的规模是 {planned}（实际少了 {pct}%）。"
    ),
    "You {what} on {when} where {plan} sized it at {planned} ({pct}% fewer): what led to the "
    "smaller size?": (
        "{when}，你{what}，而 {plan}定的规模是 {planned}（实际少了 {pct}%）：是什么让你用了更小的规"
        "模？"
    ),
    "A smaller position than planned limits what the trade can earn, so its result will not show "
    "whether the plan works at the size it was meant for.": (
        "持仓比计划小，限制了这笔交易能赚多少，所以它的结果无法说明计划在原定规模下是否有效。"
    ),
    " It cost {cost}.": "成本为 {cost}。",
    "Say why the size changed, and whether the plan's sizing rule should change or the position "
    "should be resized.": ("说明规模为什么变了，以及应该修改计划的仓位规则，还是调整持仓规模。"),
    "Planned quantity": "计划数量",
    "Size difference": "与计划的规模相差",
    "The position cost more than {plan}'s maximum.": "持仓成本超过了 {plan}的上限。",
    "The {contract} opened on {when} cost {cost}, {excess} over the {maximum} maximum of {plan}.": (
        "{when} 开仓的 {contract} 成本为 {cost}，比 {plan}的上限 {maximum} 多 {excess}。"
    ),
    "The {contract} you opened on {when} cost {cost}, {excess} over the {maximum} maximum of "
    "{plan}: was going over the budget a decision?": (
        "你在 {when} 开仓的 {contract} 成本为 {cost}，比 {plan}的上限 {maximum} 多 {excess}：超出"
        "预算是有意的决定吗？"
    ),
    "The maximum cost is the most the plan was willing to lose on this trade, so going over it "
    "means a full loss would cost more than your budget allowed.": (
        "最高成本是计划愿意在这笔交易上亏掉的最大金额，超过它意味着一旦全亏，损失会超过预算允许的"
        "范围。"
    ),
    "Say whether the extra cost was intended; if not, decide whether to trim the position back "
    "to the plan's budget.": ("说明额外的成本是否有意；如果不是，决定是否把持仓减回计划的预算。"),
    "Position cost": "持仓成本",
    "Plan's maximum cost": "计划的最高成本",
    "Over by": "超出金额",
    "The fill price is outside {plan}'s price range by more than the tolerance.": (
        "成交价格超出 {plan}的价格区间，且超过了容差。"
    ),
    "You {what} on {when} at {price}, {beyond} a share ({pct}%) above the top of {plan}'s range "
    "({edge}).": (
        "{when}，你以 {price} {what}，每股比 {plan}价格区间的上限（{edge}）高 {beyond}（{pct}%）。"
    ),
    "You {what} on {when} at {price}, {pct}% above the top of {plan}'s range at {edge}: what "
    "made it worth paying that price instead of waiting?": (
        "{when}，你以 {price} {what}，比 {plan}价格区间的上限 {edge} 高 {pct}%：是什么让你觉得值"
        "得付这个价，而不是等待？"
    ),
    "Paying more than the plan allowed gave up {given_up} on this trade and lowers its expected "
    "return; if it happens often, real results will trail the plan's record.": (
        "付出比计划允许的更高的价格，让这笔交易多付了 {given_up}，也降低了它的预期收益；如果经常"
        "这样，实际结果会落后于计划的历史记录。"
    ),
    "You {what} on {when} at {price}, {beyond} a share ({pct}%) below the bottom of {plan}'s "
    "range ({edge}).": (
        "{when}，你以 {price} {what}，每股比 {plan}价格区间的下限（{edge}）低 {beyond}（{pct}%）。"
    ),
    "You {what} on {when} at {price}, {pct}% below the bottom of {plan}'s range at {edge}: what "
    "made it worth accepting that price instead of waiting?": (
        "{when}，你以 {price} {what}，比 {plan}价格区间的下限 {edge} 低 {pct}%：是什么让你觉得值"
        "得接受这个价，而不是等待？"
    ),
    "Selling for less than the plan allowed gave up {given_up} on this trade and lowers its "
    "expected return; if it happens often, real results will trail the plan's record.": (
        "以低于计划允许的价格卖出，让这笔交易少收了 {given_up}，也降低了它的预期收益；如果经常"
        "这样，实际结果会落后于计划的历史记录。"
    ),
    "Say why the price was accepted, and whether the plan's range is too tight or the order "
    "should have waited.": ("说明为什么接受了这个价格，以及是计划的区间太窄，还是订单本应等待。"),
    "Fill price": "成交价格",
    "Beyond the plan's range (per share)": "超出计划区间（每股）",
    "Given up against the plan": "相对计划的损失",
    # Rows of the plan-and-fill comparison
    "Symbol": "标的",
    "Side": "方向",
    "Call or put": "看涨/看跌",
    "Strike": "行权价",
    "Expiry": "到期日",
    "Quantity": "数量",
    "Price": "价格",
    "Cost": "成本",
    "Buy": "买入",
    "Sell": "卖出",
    "Call": "看涨",
    "Put": "看跌",
    "The position was opened after {plan}'s deadline.": "持仓在 {plan}的截止时间之后才开仓。",
    "You {what} on {when}, {late} {plan}'s deadline of {deadline}.": (
        "{when}，你{what}，比 {plan}的截止时间 {deadline} {late}。"
    ),
    "You {what} on {when}, {late} {plan}'s deadline of {deadline}: had the setup the plan was "
    "based on changed by then?": (
        "{when}，你{what}，比 {plan}的截止时间 {deadline} {late}：到那时，计划所依据的情况是否已"
        "经变了？"
    ),
    "A plan's deadline marks when its prices and odds stop applying, so a late entry may rest on "
    "stale signals with a worse risk to reward than planned.": (
        "计划的截止时间标志着它的价格和胜率不再适用，所以晚建仓可能依据的是过时的信号，风险回报也"
        "比计划差。"
    ),
    "Say why the entry came late and whether the plan still held at that time; if not, decide "
    "whether to keep the position.": (
        "说明为什么建仓晚了，以及当时计划是否仍然成立；如果不成立，决定是否保留这个持仓。"
    ),
    "Minutes after the deadline": "晚于截止时间的分钟数",
    "Days after the deadline": "晚于截止时间的天数",
    "The position was opened before {plan} was valid.": "持仓在 {plan}生效之前就开仓了。",
    "You {what} on {when}, before {plan} became valid at {start}.": (
        "{when}，你{what}，早于 {plan}在 {start} 生效的时间。"
    ),
    "You {what} on {when}, before {plan} became valid at {start}: what made this trade worth "
    "entering before the plan's start?": (
        "{when}，你{what}，早于 {plan}在 {start} 生效的时间：是什么让这笔交易值得在计划开始之前就"
        "进场？"
    ),
    "A plan that is not yet valid may still be waiting on a check or an event, so entering early "
    "can take on risk the plan was waiting to rule out.": (
        "尚未生效的计划可能还在等一项检查或一个事件，所以提前进场可能承担计划正等着排除的风险。"
    ),
    "Say what you knew that made the early entry safe, or tighten the rule.": (
        "说明你知道什么让提前进场是安全的，或者收紧这条规则。"
    ),
    "Hours before the plan was valid": "早于计划生效的小时数",
    "The position was opened although {plan} was blocked.": (
        "尽管 {plan}已被阻止，仍然开了这个持仓。"
    ),
    "The position was opened although {plan} was cancelled.": (
        "尽管 {plan}已被取消，仍然开了这个持仓。"
    ),
    "You {what} on {when} although {plan} was marked blocked{because}.": (
        "{when}，你{what}，尽管 {plan}已标记为阻止{because}。"
    ),
    "You {what} on {when} although {plan} was marked cancelled{because}.": (
        "{when}，你{what}，尽管 {plan}已标记为取消{because}。"
    ),
    "You {what} on {when} although {plan} was marked blocked{because}: what told you the reason "
    "for the block no longer applied?": (
        "{when}，你{what}，尽管 {plan}已标记为阻止{because}：是什么让你认为阻止的理由已经不再适用？"
    ),
    "You {what} on {when} although {plan} was marked cancelled{because}: what told you the "
    "reason for the block no longer applied?": (
        "{when}，你{what}，尽管 {plan}已标记为取消{because}：是什么让你认为取消的理由已经不再适用？"
    ),
    "A blocked plan means its own checks said not to trade it, so this position may carry the "
    "very risk the block was there to avoid.": (
        "计划被阻止，说明它自己的检查认为不该交易，所以这个持仓可能恰恰带着阻止本想避开的风险。"
    ),
    "A cancelled plan means its own checks said not to trade it, so this position may carry the "
    "very risk the block was there to avoid.": (
        "计划被取消，说明它自己的检查认为不该交易，所以这个持仓可能恰恰带着取消本想避开的风险。"
    ),
    "Say why you traded it anyway; if the block was wrong, fix what set it.": (
        "说明你为什么仍然交易了；如果阻止是错的，修正设置它的地方。"
    ),
    "The position matches no plan, pick or instruction from any plan source.": (
        "这个持仓与任何计划来源中的计划、选股或指令都不匹配。"
    ),
    "You {what} on {when}, and no plan source has a plan for {symbol} around then.": (
        "{when}，你{what}，而那段时间前后，没有任何计划来源有 {symbol} 的计划。"
    ),
    "You {what} on {when} with no plan for {symbol} in any plan source: what was the reason for "
    "this trade, and should it be written down as a plan?": (
        "{when}，你{what}，但任何计划来源中都没有 {symbol} 的计划：做这笔交易的理由是什么？要不要"
        "把它写成一个计划？"
    ),
    "A trade without a plan has no target, exit or size rule to hold it to, so its result cannot "
    "be judged and the same impulse may repeat unnoticed.": (
        "没有计划的交易，没有目标、平仓或规模规则来约束，所以它的结果无法评判，同样的冲动也可能在"
        "不知不觉中重复。"
    ),
    "Say why you took the trade; add it as a plan (with an exit) if you mean to keep it.": (
        "说明你为什么做这笔交易；如果打算继续持有，把它加为一个计划（包括平仓）。"
    ),
    "You {what} on {when}, a {bet} bet, {hours} hours after a {direction} signal on {symbol} "
    "from {source}.": (
        "{when}，你{what}，这是{bet}押注，而在 {hours} 小时前，{source} 刚对 {symbol} 发出"
        "{direction}信号。"
    ),
    "You {what} on {when}, a {bet} bet, {hours} hours after a {direction} signal on {symbol} "
    "from {source}: what did you see that outweighed the signal?": (
        "{when}，你{what}，这是{bet}押注，而在 {hours} 小时前，{source} 刚对 {symbol} 发出"
        "{direction}信号：你看到了什么，让你认为它比这个信号更重要？"
    ),
    "You {what} on {when}, a {bet} bet, on a day when the latest signal ({signal_day}) was a "
    "{direction} signal on {symbol} from {source}.": (
        "{when}，你{what}，这是{bet}押注，而当天最新的信号（{signal_day}）是 {source} 对 {symbol}"
        " 发出的{direction}信号。"
    ),
    "You {what} on {when}, a {bet} bet, on a day when the latest signal ({signal_day}) was a "
    "{direction} signal on {symbol} from {source}: what did you see that outweighed the signal?": (
        "{when}，你{what}，这是{bet}押注，而当天最新的信号（{signal_day}）是 {source} 对 {symbol}"
        " 发出的{direction}信号：你看到了什么，让你认为它比这个信号更重要？"
    ),
    "The position bets {bet} against the latest {direction} signal on {symbol}.": (
        "这个持仓押注{bet}，与 {symbol} 最新的{direction}信号相反。"
    ),
    "Trading against your own signal means either the signal is wrong and should be fixed, or "
    "this position bets on something the signal says will not happen; either way money is at "
    "risk on one of them.": (
        "与自己的信号反向交易，意味着要么信号错了、应该修正，要么这个持仓押注的正是信号认为不会发"
        "生的事；无论哪种情况，都有钱押在其中一方上，承担着风险。"
    ),
    "Say why you went against the signal; if the signal was wrong, note what it missed.": (
        "说明你为什么与信号反向操作；如果信号错了，记下它漏掉了什么。"
    ),
    "Hours after the signal": "信号后的小时数",
    "Filled quantity": "成交数量",
    "There is no journal note on {symbol} around the entry.": (
        "建仓前后没有关于 {symbol} 的日志记录。"
    ),
    "No journal note mentions {symbol} near {when}, when you {what}.": (
        "{when} 前后没有日志记录提到 {symbol}，而你在那时{what}。"
    ),
    "No journal note mentions {symbol} around {when}, when you {what}: what was the reasoning, "
    "so it can be checked against the result later?": (
        "{when} 前后没有日志记录提到 {symbol}，而你在那时{what}：当时的理由是什么？写下来，以后可"
        "以和结果对照。"
    ),
    "Without a note written at the time, the reasoning behind this trade cannot be compared with "
    "its outcome later, which hides whether the edge is real.": (
        "没有当时写下的记录，这笔交易背后的理由以后就无法与结果对照，也就看不出优势是否真实存在。"
    ),
    "Write a short note on why you took the trade and what would prove it wrong.": (
        "写一条简短记录：你为什么做这笔交易，什么情况能证明它是错的。"
    ),
    "{Plan}'s deadline passed and the position is still open.": (
        "{Plan}的截止时间已过，持仓仍未平。"
    ),
    "{Plan} said to close the {contract} by {deadline}; {still_open}, {late} it.": (
        "{Plan}要求在 {deadline} 前平掉 {contract}；{still_open}，已比截止时间{late}。"
    ),
    "{Plan} said to close the {contract} by {deadline}, and {still_open} {late} it: is holding "
    "it a decision, or was the exit missed?": (
        "{Plan}要求在 {deadline} 前平掉 {contract}，而{still_open}，已比截止时间{late}：继续持有"
        "是有意的决定，还是错过了平仓？"
    ),
    "An exit plan exists to cap a loss or take a gain at a set time, so holding past it leaves "
    "the position exposed to the moves the plan meant to step away from.": (
        "平仓计划是为了在设定的时间止损或止盈，超过时间继续持有，会让持仓暴露在计划本想避开的波动"
        "中。"
    ),
    "Close the position, or say why holding it is better than the plan's exit.": (
        "平掉这个持仓，或者说明为什么继续持有比计划的平仓更好。"
    ),
    "Still open": "仍未平仓",
    "Minutes past the deadline": "超过截止时间的分钟数",
    "{Plan}'s deadline passed and the position was held until it {how}.": (
        "{Plan}的截止时间已过，持仓一直持有，直至{how}。"
    ),
    "{Plan} said to close the {contract} by {deadline}; it was held until it {how} on {ended}, "
    "{late} the deadline.": (
        "{Plan}要求在 {deadline} 前平掉 {contract}；它一直持有，直至 {ended} {how}，比截止时间"
        "{late}。"
    ),
    "{Plan} said to close the {contract} by {deadline}, but it was held until it {how} on "
    "{ended}: was holding it a decision, or was the exit missed?": (
        "{Plan}要求在 {deadline} 前平掉 {contract}，但它一直持有，直至 {ended} {how}：继续持有是"
        "有意的决定，还是错过了平仓？"
    ),
    "An exit plan that closes before expiry steps away from the last days, when an option's "
    "value can swing to nothing or into an assignment; holding through them took on the risk the "
    "plan meant to avoid.": (
        "在到期前平仓的计划，是为了避开最后几天：这时期权的价值可能跌到零，也可能被指派；持有到最"
        "后，承担了计划本想避开的风险。"
    ),
    "Say whether holding to the end was a decision; if the exit was missed, note what would have "
    "caught it.": ("说明持有到最后是否是有意的决定；如果错过了平仓，记下怎样本可以发现它。"),
    "Held at the end": "最后仍持有",
    "Days past the deadline": "超过截止时间的天数",
    "The exit price is outside {plan}'s range by more than the tolerance.": (
        "平仓价格超出 {plan}的价格区间，且超过了容差。"
    ),
    "The {contract} was closed at {price}, {pct}% above {plan}'s {edge}.": (
        "{contract} 以 {price} 平仓，比 {plan}的 {edge} 高 {pct}%。"
    ),
    "You closed the {contract} at {price}, {pct}% above {plan}'s {edge}: what made that exit "
    "price acceptable?": (
        "你以 {price} 平掉了 {contract}，比 {plan}的 {edge} 高 {pct}%：是什么让你接受了这个平仓价"
        "格？"
    ),
    "The {contract} was closed at {price}, {pct}% below {plan}'s {edge}.": (
        "{contract} 以 {price} 平仓，比 {plan}的 {edge} 低 {pct}%。"
    ),
    "You closed the {contract} at {price}, {pct}% below {plan}'s {edge}: what made that exit "
    "price acceptable?": (
        "你以 {price} 平掉了 {contract}，比 {plan}的 {edge} 低 {pct}%：是什么让你接受了这个平仓价"
        "格？"
    ),
    "Exiting outside the planned range gave up {given_up} against the plan, and repeated exits "
    "like this make the plan's record look better than real trading.": (
        "在计划区间之外平仓，相对计划损失了 {given_up}；反复这样平仓，会让计划的历史记录看起来"
        "比实际交易更好。"
    ),
    "Say why the exit price was accepted, and whether the exit rule needs changing.": (
        "说明为什么接受了这个平仓价格，以及平仓规则是否需要修改。"
    ),
    "Exit price": "平仓价格",
    "{direction} signal on {symbol} from {source} at {when}": (
        "{source} 于 {when} 对 {symbol} 发出的{direction}信号"
    ),
    "Trade check: the {position} opened {when} against its plan, signals and journal (no model).": (
        "交易检查：将 {when} 开仓的{position}与其计划、信号和日志对照（不使用模型）。"
    ),
    "Read the imported fills for this position ({sources})": (
        "读取了这个持仓导入的成交记录（{sources}）"
    ),
    "Compared the position with its plan using the tested calculation trades.compare_to_plan": (
        "用经过测试的计算 trades.compare_to_plan 将持仓与计划对照"
    ),
    "Matched it to the {source} plan made around the trade": (
        "将它与交易前后制定的 {source} 计划匹配"
    ),
    "Looked for a plan for {symbol} in every plan source": (
        "在每个计划来源中查找了 {symbol} 的计划"
    ),
    "Read the latest signal on {symbol} before the trade": "读取了交易前 {symbol} 的最新信号",
    "Looked for a journal note on {symbol} around the entry": (
        "查找了建仓前后关于 {symbol} 的日志记录"
    ),
    "Calculation trades.compare_to_plan (in-process tested function) for the {label} of this "
    "position. Inputs {inputs}; outputs {outputs}.": (
        "这个持仓{label}部分的 trades.compare_to_plan 计算（进程内经过测试的函数）。输入 {inputs}"
        "；输出 {outputs}。"
    ),
    "imported fills (deleted)": "导入的成交记录（已删除）",
    "imported fills": "导入的成交记录",
    "Plan and fill side by side": "计划与成交对照",
    "Planned": "计划",
    "Filled": "成交",
    "{added} new fill(s); {positions} position(s) checked against {plans}: {asked} question(s) "
    "asked, {already} already asked, {held} held for a later run": (
        "新成交 {added} 笔；对照 {plans} 检查了 {positions} 个持仓：提出 {asked} 个问题，"
        "{already} 个之前已问过，{held} 个留到之后的运行"
    ),
    "Read new trades from the broker sources you turned on and ask about trades that differ from "
    "their plans. Skipped until you turn trade reading on.": (
        "从你开启的券商来源读取新交易，并就与计划不符的交易提问。在你开启读取交易之前会跳过。"
    ),
    "trade reading is off": "读取交易已关闭",
    "no trade source is on": "没有开启任何交易来源",
    "Could not read trades from {source}: {error}": "无法从 {source} 读取交易：{error}",
    "{count} new fill(s) read; no plan source is on, so nothing was compared": (
        "读取了 {count} 笔新成交；没有开启任何计划来源，所以没有做对照"
    ),
    "Trades that differ from their plans": "与计划不符的交易",
    "no plans": "无计划",
    "long {instrument}": "多头 {instrument}",
    "short {instrument}": "空头 {instrument}",
    "{symbol} {expiry} {strike} call": "{symbol} {expiry} {strike} 看涨期权",
    "{symbol} {expiry} {strike} put": "{symbol} {expiry} {strike} 看跌期权",
    "{symbol} shares": "{symbol} 股票",
    "bought {quantity} {instrument}": "买入 {quantity} {instrument}",
    "sold {quantity} {instrument}": "卖出 {quantity} {instrument}",
    "bought {quantity} {instrument} at {price}": "以 {price} 买入 {quantity} {instrument}",
    "sold {quantity} {instrument} at {price}": "以 {price} 卖出 {quantity} {instrument}",
    "expired {quantity} {instrument}": "{quantity} {instrument} 到期",
    "assigned {quantity} {instrument}": "{quantity} {instrument} 被指派",
    "exercised {quantity} {instrument}": "{quantity} {instrument} 行权",
    "{source}: not checked this run (its trades could not be read)": (
        "{source}：本次未检查（无法读取它的交易）"
    ),
    "Trade reading is off. Turn it on for a source with `questionme trades enable` (nothing is "
    "read until you agree to what it reads).": (
        "读取交易已关闭。用 `questionme trades enable` 为某个来源开启（在你同意它读取的内容之前，"
        "不会读取任何东西）。"
    ),
    "There is no trade source named {name}. Add it with `questionme trades enable`.": (
        "没有名为 {name} 的交易来源。用 `questionme trades enable` 添加。"
    ),
    "The trade source {name} is turned off.": "交易来源 {name} 已关闭。",
    "Not turned on: reading trades needs your agreement.": "未开启：读取交易需要你的同意。",
    "{source} reads from {kind}; use `questionme trades sync`": (
        "{source} 从 {kind} 读取；请用 `questionme trades sync`"
    ),
    "nothing to read at {path}": "{path} 没有可读取的内容",
    "{count} fill(s) read by more than one source were counted once": (
        "有 {count} 笔成交被多个来源读取，只计了一次"
    ),
    "There is no trade source named {name}.": "没有名为 {name} 的交易来源。",
    "{file} is over {size} MB; skipped": "{file} 超过 {size} MB，已跳过",
    "QuestionMe keeps the trades it reads in its own data folder on this computer (never in a "
    "repository), uses them only to compare your trades with your plans, and never places, "
    "changes or cancels an order. Turn it off with `questionme trades disable`; delete what it "
    "read with `questionme trades forget`.": (
        "QuestionMe 会把读取的交易保存在这台电脑上它自己的数据文件夹里（绝不放进代码仓库），只用"
        "来对照你的交易和计划，绝不会下单、改单或撤单。用 `questionme trades disable` 关闭；用 "
        "`questionme trades forget` 删除已读取的内容。"
    ),
    "Webull app key": "Webull 应用密钥（app key）",
    "Webull app secret": "Webull 应用密钥口令（app secret）",
    "Alpaca API key id": "Alpaca API 密钥 ID",
    "Alpaca API secret key": "Alpaca API 私钥",
    "IBKR Flex Web Service token": "IBKR Flex Web Service 令牌",
    "Allow QuestionMe to read the broker exports at {path} (trades, prices, sizes, times and a "
    "masked account number)?": (
        "允许 QuestionMe 读取 {path} 中的券商导出文件（交易、价格、数量、时间和打码后的账号）吗？"
    ),
    "Allow QuestionMe to read the broker exports you import (trades, prices, sizes, times and a "
    "masked account number)?": (
        "允许 QuestionMe 读取你导入的券商导出文件（交易、价格、数量、时间和打码后的账号）吗？"
    ),
    "Allow QuestionMe to read your Webull order history, open orders, positions and balances, "
    "through Webull's official MCP server, using only its read tools?": (
        "允许 QuestionMe 通过 Webull 官方 MCP 服务器、只用其读取工具，读取你的 Webull 订单历史、"
        "未成交订单、持仓和余额吗？"
    ),
    "Allow QuestionMe to read your Alpaca fills and option expirations, assignments and "
    "exercises (GET /v2/account/activities), with read-only requests?": (
        "允许 QuestionMe 用只读请求（GET /v2/account/activities）读取你的 Alpaca 成交记录，以及期"
        "权到期、指派和行权记录吗？"
    ),
    "Allow QuestionMe to read the Interactive Brokers Flex Query you name, through IBKR's "
    "read-only Flex Web Service?": (
        "允许 QuestionMe 通过 IBKR 只读的 Flex Web Service，读取你指定的 Interactive Brokers Flex"
        " Query 吗？"
    ),
    "open": "开仓",
    "close": "平仓",
    "How": "获取方式",
    "Checked against": "核对依据",
    "API sources (`questionme trades enable --kind ...`): {kinds}.": (
        "API 来源（`questionme trades enable --kind ...`）：{kinds}。"
    ),
    "--kind must be one of {kinds}": "--kind 必须是以下之一：{kinds}",
    "{path} does not exist": "{path} 不存在",
    "Not turned on: {reason}": "未开启：{reason}",
    "Turn it on?": "要开启吗？",
    "Not turned on. Nothing was read.": "未开启。没有读取任何内容。",
    "Trade reading is on for {name} ({kind}).": "已为 {name}（{kind}）开启读取交易。",
    "Read it now with `questionme trades sync`, then `questionme trades check`.": (
        "现在用 `questionme trades sync` 读取，然后运行 `questionme trades check`。"
    ),
    "Next, sign in once with `questionme trades webull-signin {name}` and approve it in the "
    "Webull app; then `questionme trades sync`.": (
        "下一步，用 `questionme trades webull-signin {name}` 登录一次，并在 Webull App 中批准；然"
        "后运行 `questionme trades sync`。"
    ),
    "Paper trading keys: next, sign in once with `questionme trades webull-signin "
    "{name}` (no approval in the Webull app is needed); then `questionme trades sync`.": (
        "模拟交易密钥：下一步，用 `questionme trades webull-signin {name}` 登录一次（无需在 "
        "Webull App 中批准）；然后运行 `questionme trades sync`。"
    ),
    "found ({name}).": "已找到（{name}）。",
    "kept the stored one.": "保留已存的那一个。",
    "For {name}: kept in your keychain as {secret}, never shown again.": (
        "用于 {name}：以 {secret} 的名称存进钥匙串，之后不再显示。"
    ),
    "{name} is not a source with a key.": "{name} 不是需要密钥的来源。",
    "Run it in a terminal: it asks for the key, hidden as you type.": (
        "请在终端里运行：它会询问密钥，输入时不显示。"
    ),
    "Store the right ones with `questionme trades keys {name}` (or in the Mac app, "
    "Settings, Trade reading), then run `questionme trades webull-signin {name}` again.": (
        "用 `questionme trades keys {name}` 存入正确的密钥和口令（也可以在 Mac 应用的“设置”›"
        "“读取交易”里修改），然后再运行一次 `questionme trades webull-signin {name}`。"
    ),
    "Webull knows the app key but not the secret that came with it: the app secret is wrong, "
    "has a space in it, or belongs to an older key (Webull shows a secret only once, when the "
    "key is made; Reset Key makes a new pair).": (
        "Webull 认得这个应用密钥，但不认得和它配对的口令：口令有误、带了空格，或者属于旧的密钥"
        "（Webull 只在生成密钥时显示一次口令；Reset Key 会生成一对新的）。"
    ),
    "Webull refused the time on this computer: set the clock to update automatically (System "
    "Settings, General, Date & Time), then sign in again.": (
        "Webull 拒绝了这台电脑的时间：请把时钟设为自动更新（“系统设置”›“通用”›“日期与时间”），"
        "然后重新登录。"
    ),
    "Webull does not know this app key in its test environment, the one this source reads "
    "because Paper is on. Each key works only in its own environment: a live key needs Paper "
    "off (`questionme trades enable {name} --kind webull_mcp --live`, or turn off Paper "
    "trading keys in the Mac app). Otherwise the key was typed with a mistake, or it was reset "
    "since it was stored. This source's region: {region}.": (
        "Webull 的测试环境不认得这个应用密钥；这个来源开着“模拟交易”，所以读取的是测试环境。"
        "每个密钥只能在它自己的环境里用：实盘密钥需要关掉“模拟交易”（`questionme trades enable "
        "{name} --kind webull_mcp --live`，或在 Mac 应用里关掉“模拟交易密钥”）。否则就是密钥"
        "输错了，或者存入之后被重置过。这个来源的地区：{region}。"
    ),
    "Webull does not know this app key in its live environment, the one this source reads "
    "(Paper is off). Each key works only in its own environment: a paper trading key (from "
    "the paperTrade part of Webull's Developer Console) needs Paper on (`questionme trades "
    "enable {name} --kind webull_mcp --paper`, or Paper trading keys in the Mac app). "
    "Otherwise: your API application is not approved yet (Webull says 1 to 2 business days), "
    "so there is no live key; the key was typed with a mistake; or Reset Key was pressed since "
    "it was stored, which stops the old key at once. This source's region: {region}.": (
        "Webull 的实盘环境不认得这个应用密钥；这个来源没有开“模拟交易”，读取的是实盘环境。每个"
        "密钥只能在它自己的环境里用：模拟交易密钥（在 Webull 开发者控制台的 paperTrade 部分）"
        "需要打开“模拟交易”（`questionme trades enable {name} --kind webull_mcp --paper`，或在 "
        "Mac 应用里打开“模拟交易密钥”）。否则可能是：你的 API 申请还没有通过（Webull 说需要 1 "
        "到 2 个工作日），所以还没有实盘密钥；密钥输错了；或者存入之后在 Webull 上点了 Reset "
        "Key，旧密钥会立即失效。这个来源的地区：{region}。"
    ),
    "Log in to the Webull mobile app with the account the API key belongs to, finish its "
    "device registration, then run `questionme trades webull-signin {name}` again.": (
        "用 API 密钥所属的账户登录 Webull 手机应用，完成设备注册，然后再运行一次 "
        "`questionme trades webull-signin {name}`。"
    ),
    "not set. Set the environment variable {name}, or run `questionme trades enable` again in a "
    "terminal to store it in the keychain.": (
        "未设置。请设置环境变量 {name}，或在终端中再次运行 `questionme trades enable`，把它存入钥"
        "匙串。"
    ),
    "{label} (stored in the keychain as {name})": "{label}（以 {name} 存入钥匙串）",
    "not stored; set {name} before `questionme trades sync`.": (
        "未保存；请在运行 `questionme trades sync` 之前设置 {name}。"
    ),
    "stored in the keychain.": "已存入钥匙串。",
    "Removed the source {name}.": "已移除来源 {name}。",
    "Turned off {name}.": "已关闭 {name}。",
    "Trade reading is off; nothing is read.": "读取交易已关闭；不会读取任何内容。",
    "Delete what was read with `questionme trades forget`.": (
        "用 `questionme trades forget` 删除已读取的内容。"
    ),
    "Delete the trades read from {source}?": "删除从 {source} 读取的交易吗？",
    "Delete every trade QuestionMe has read?": "删除 QuestionMe 读取过的所有交易吗？",
    "Deleted {count} stored fill(s).": "已删除 {count} 笔保存的成交。",
    "{count} earlier backup(s) in {folder} still hold the fills of earlier trade checks "
    "(backups now leave them out; `forget` cannot reach into old ones). Delete them if no "
    "copy may remain: {names}": (
        "{folder} 中有 {count} 个较早的备份仍保存着以前交易检查的成交记录（现在的备份不再包含它们；"
        "`forget` 无法改动旧备份）。如果不能留下任何副本，请删除这些备份：{names}"
    ),
    "Still turned on: {names}, so the next sync reads them again. Turn them off with `questionme "
    "trades disable`.": (
        "仍在开启：{names}，下次同步会再次读取。用 `questionme trades disable` 关闭。"
    ),
    "{name} is not a webull_mcp source.": "{name} 不是 webull_mcp 来源。",
    "Add a webull_mcp source first.": "请先添加一个 webull_mcp 来源。",
    "Name the Webull source to sign in for: {names}.": "请指明要登录哪个 Webull 来源：{names}。",
    "The Webull app key or secret is not set (secrets {key} and {secret}). Run `questionme "
    "trades enable {name} --kind webull_mcp` again in a terminal to store them in the "
    "keychain, or set them as environment variables.": (
        "Webull 应用密钥或口令未设置（密钥名 {key} 和 {secret}）。请在终端中再次运行 "
        "`questionme trades enable {name} --kind webull_mcp` 把它们存入钥匙串，"
        "或把它们设为环境变量。"
    ),
    "Starting Webull's sign-in. When it asks, approve the request in the Webull app (it waits up "
    "to {minutes} minutes). The token is kept in QuestionMe's data folder.": (
        "正在启动 Webull 登录。提示时，请在 Webull App 中批准请求（最多等待 {minutes} 分钟）。令"
        "牌保存在 QuestionMe 的数据文件夹中。"
    ),
    "Could not start {program}: {error}. Install uv (it provides uvx).": (
        "无法启动 {program}：{error}。请安装 uv（它提供 uvx）。"
    ),
    "Signed in. Read your trades with `questionme trades sync --source {name}`.": (
        "已登录。用 `questionme trades sync --source {name}` 读取你的交易。"
    ),
    "Trade reading": "读取交易",
    "{name} ({kind}): {state}, {stored} fill(s) stored, agreed {day}": (
        "{name}（{kind}）：{state}，已保存 {stored} 笔成交，同意于 {day}"
    ),
    "plans: {name} ({kind}): {state}": "计划：{name}（{kind}）：{state}",
    "Stored: {count} fill(s), {first} to {last}": "已保存：{count} 笔成交，{first} 至 {last}",
    "Stored: {count} fill(s)": "已保存：{count} 笔成交",
    "Format: {importer}. {fills} fill(s), {ignored} row(s) that are not trades, {skipped} row(s) "
    "skipped.": ("格式：{importer}。{fills} 笔成交，{ignored} 行不是交易，跳过 {skipped} 行。"),
    "From {first} to {last}.": "从 {first} 到 {last}。",
    "skipped row {row}: {reason}": "跳过第 {row} 行：{reason}",
    "and {count} more skipped rows": "另有 {count} 行被跳过",
    "note": "注意",
    "Stored {added} new fill(s); {already} were already stored.": (
        "保存了 {added} 笔新成交；{already} 笔之前已保存。"
    ),
    "Dry run: nothing was stored.": "试运行：没有保存任何内容。",
    "Name the source to store it under (--source), or use --dry-run.": (
        "请指定保存到哪个来源（--source），或使用 --dry-run。"
    ),
    "No source is turned on.": "没有开启任何来源。",
    "{source}: could not read: {error}": "{source}：无法读取：{error}",
    "{source}: {added} new fill(s), {already} already stored, {files} file(s) read": (
        "{source}：{added} 笔新成交，{already} 笔已保存，读取了 {files} 个文件"
    ),
    "{source}: {added} new fill(s), {already} already stored": (
        "{source}：{added} 笔新成交，{already} 笔已保存"
    ),
    "{count} fill(s).": "{count} 笔成交。",
    "Checked {positions} position(s) from {fills} stored fill(s) against {sources}.": (
        "根据 {fills} 笔已保存的成交，对照 {sources} 检查了 {positions} 个持仓。"
    ),
    "Checked {positions} position(s) from {fills} stored fill(s) against no plan sources.": (
        "根据 {fills} 笔已保存的成交检查了 {positions} 个持仓，没有可对照的计划来源。"
    ),
    "No new questions. ({count} asked before.)": "没有新问题。（{count} 个之前已问过。）",
    "{count} more difference(s) will be asked in a later run.": (
        "另有 {count} 处差异会在之后的运行中提问。"
    ),
    "Answer them with `questionme open` or `questionme respond`.": (
        "用 `questionme open` 或 `questionme respond` 回答。"
    ),
    "{path} is not a file.": "{path} 不是文件。",
    "Not added: {reason}": "未添加：{reason}",
    "Plan source {name} ({kind}) added.": "已添加计划来源 {name}（{kind}）。",
    "Trade reading is off, so it is not read until you run `questionme trades enable`.": (
        "读取交易已关闭，在你运行 `questionme trades enable` 之前不会读取它。"
    ),
    "Removed {name}.": "已移除 {name}。",
    "{plans} plan(s), {signals} signal(s), {notes} note(s).": (
        "{plans} 个计划，{signals} 个信号，{notes} 条记录。"
    ),
    "off: no trades are read": "关闭：不读取任何交易",
    "off: no trades are read; {count} trade(s) read earlier are still stored": (
        "关闭：不读取任何交易；之前读取的 {count} 笔交易仍有保存"
    ),
    "on, but every source is turned off": "已开启，但所有来源都已关闭",
    "on for {names}; plan source {missing} is not installed in QuestionMe's environment, so its "
    "plans are not compared (an update made without the one-line install removes added "
    "packages)": (
        "已为 {names} 开启；计划来源 {missing} 未安装在 QuestionMe 的环境中，所以不会对照它的计划"
        "（不用一键安装命令更新 QuestionMe 时，会移除额外安装的包）"
    ),
    "install the package that provides it (docs/brokers.md, Plan sources)": (
        "安装提供它的包（见 docs/brokers.md 的 Plan sources 一节）"
    ),
    "on for {names}; plan sources: {plans}. Read-only; turn off with `questionme trades disable`": (
        "已为 {names} 开启；计划来源：{plans}。只读；用 `questionme trades disable` 关闭"
    ),
    "{path} is not a file": "{path} 不是文件",
    "{file} is over {size} MB": "{file} 超过 {size} MB",
    "{file} could not be read: {error}": "无法读取 {file}：{error}",
    "{file} must hold [[plan]], [[signal]] and [[note]] tables": (
        "{file} 必须包含 [[plan]]、[[signal]] 和 [[note]] 表"
    ),
    "{file}: plan {number} skipped: {error}": "{file}：跳过第 {number} 个计划：{error}",
    "{file}: signal {number} skipped: {error}": "{file}：跳过第 {number} 个信号：{error}",
    "{file}: note {number} skipped: {error}": "{file}：跳过第 {number} 条记录：{error}",
    "plan source {name}: no installed plan source is called {kind}": (
        "计划来源 {name}：没有已安装的计划来源叫 {kind}"
    ),
    "plan source {name}: {error}": "计划来源 {name}：{error}",
    "plan source {name} could not be read: {error}": "无法读取计划来源 {name}：{error}",
    "Webull order history (CSV)": "Webull 订单历史（CSV）",
    "Desktop: Account > Orders > Order History > Export. Mobile: Account > History > filter "
    "Fully Filled > download (Webull emails the CSVs; use the Orders Records file).": (
        "桌面版：Account > Orders > Order History > Export。手机版：Account > History > 筛选 Full"
        "y Filled > 下载（Webull 会把 CSV 发到你的邮箱；用 Orders Records 文件）。"
    ),
    "Column names from Webull exports as third-party journal importers describe them (no "
    "official specification); check your first import with --dry-run.": (
        "列名依据第三方交易日志导入工具对 Webull 导出文件的描述（没有官方规范）；第一次导入请先用"
        " --dry-run 核对。"
    ),
    "Interactive Brokers Activity Flex Query (XML)": "Interactive Brokers 活动 Flex Query（XML）",
    "Client Portal > Performance & Reports > Flex Queries: an Activity Flex Query with the "
    "Trades section at Execution level, format XML. Run it and save the file.": (
        "Client Portal > Performance & Reports > Flex Queries：创建一个 Activity Flex Query，Trad"
        "es 部分选 Execution 级别，格式选 XML。运行后保存文件。"
    ),
    "Flex Web Service and Flex Query documentation (interactivebrokers.com).": (
        "Flex Web Service 和 Flex Query 文档（interactivebrokers.com）。"
    ),
    "Interactive Brokers Activity Flex Query (CSV)": "Interactive Brokers 活动 Flex Query（CSV）",
    "As for the XML Flex Query, with the format set to CSV (include column headers).": (
        "与 XML 版 Flex Query 相同，只是格式设为 CSV（包含列标题）。"
    ),
    "Interactive Brokers Activity Statement (CSV)": "Interactive Brokers 活动报表（CSV）",
    "Client Portal > Performance & Reports > Statements > Activity > Download CSV.": (
        "在 Client Portal > Performance & Reports > Statements > Activity 中选择 Download CSV。"
    ),
    "The Activity Statement's section layout (Trades,Header / Trades,Data rows).": (
        "活动报表的分段格式（Trades,Header / Trades,Data 行）。"
    ),
    "Charles Schwab transaction history (CSV)": "Charles Schwab 交易历史（CSV）",
    "schwab.com > Accounts > History > Transactions: pick the account and dates, then Export > "
    "CSV. Exports stop at 1,500 rows, so split long ranges by quarter.": (
        "在 schwab.com > Accounts > History > Transactions 中选择账户和日期，然后 Export > CSV。"
        "每次导出最多 1,500 行，时间段较长时请按季度拆分。"
    ),
    "Column layout from public descriptions of Schwab's export (banner line, Transactions Total "
    "footer, 'as of' dates); check your first import with --dry-run.": (
        "列布局依据公开资料对 Schwab 导出文件的描述（标题行、Transactions Total 汇总行、'as of' "
        "日期）；第一次导入请先用 --dry-run 核对。"
    ),
    "Charles Schwab transaction history (JSON)": "Charles Schwab 交易历史（JSON）",
    "As for the CSV, choosing JSON in the Export dialog.": (
        "与 CSV 相同，只是在 Export 对话框中选择 JSON。"
    ),
    "The JSON export carries the same fields as the CSV, in BrokerageTransactions.": (
        "JSON 导出文件与 CSV 字段相同，位于 BrokerageTransactions 中。"
    ),
    "Fidelity account history (CSV)": "Fidelity 账户历史（CSV）",
    "fidelity.com > Accounts & Trade > Activity & Orders > History: pick the range, then "
    "Download (Accounts_History.csv).": (
        "在 fidelity.com > Accounts & Trade > Activity & Orders > History 中选择时间段，然后 Down"
        "load（Accounts_History.csv）。"
    ),
    "Column and action names from public descriptions of Fidelity's export (no official "
    "specification); check your first import with --dry-run.": (
        "列名和操作名依据公开资料对 Fidelity 导出文件的描述（没有官方规范）；第一次导入请先用 --d"
        "ry-run 核对。"
    ),
    "Robinhood account activity report (CSV)": "Robinhood 账户活动报告（CSV）",
    "App: Account > Menu > Reports and statements > Reports > Generate new report, then download "
    "the CSV when it is ready.": (
        "App：Account > Menu > Reports and statements > Reports > Generate new report，报告生成后"
        "下载 CSV。"
    ),
    "Column names and trans codes from public descriptions of the report (Robinhood publishes no "
    "column list); check your first import with --dry-run.": (
        "列名和交易代码依据公开资料对该报告的描述（Robinhood 没有公布列清单）；第一次导入请先用 -"
        "-dry-run 核对。"
    ),
    "E*TRADE transaction history (CSV)": "E*TRADE 交易历史（CSV）",
    "etrade.com > Accounts > Transactions: pick the range, then Download (CSV).": (
        "在 etrade.com > Accounts > Transactions 中选择时间段，然后 Download（CSV）。"
    ),
    "Column names from public descriptions of E*TRADE's download (no official specification); "
    "check your first import with --dry-run.": (
        "列名依据公开资料对 E*TRADE 下载文件的描述（没有官方规范）；第一次导入请先用 --dry-run 核"
        "对。"
    ),
    "tastytrade transaction history (CSV)": "tastytrade 交易历史（CSV）",
    "tastytrade app: History > Transactions, pick the range, then the CSV button.": (
        "在 tastytrade App 中进入 History > Transactions，选择时间段，然后点 CSV 按钮。"
    ),
    "Column names and BUY_TO_OPEN-style actions from public descriptions of the export; check "
    "your first import with --dry-run.": (
        "列名和 BUY_TO_OPEN 这类操作名依据公开资料对导出文件的描述；第一次导入请先用 --dry-run 核"
        "对。"
    ),
    "Alpaca trade activities (JSON)": "Alpaca 交易活动（JSON）",
    "Use the read-only Alpaca source (questionme trades enable --kind alpaca_api), or save the "
    "answer of GET /v2/account/activities/FILL as a .json file.": (
        "使用只读的 Alpaca 来源（questionme trades enable --kind alpaca_api），或者把 GET /v2/acc"
        "ount/activities/FILL 的返回结果保存为 .json 文件。"
    ),
    "Alpaca's Account Activities API reference (docs.alpaca.markets).": (
        "Alpaca 的 Account Activities API 参考文档（docs.alpaca.markets）。"
    ),
    "OFX / QFX / QBO investment statement (most US brokers)": (
        "OFX / QFX / QBO 投资对账单（大多数美国券商）"
    ),
    "Look for 'Download for Quicken', 'Export to Quicken' or 'OFX' on your broker's history page "
    "and save the .ofx or .qfx file.": (
        "在券商的历史记录页面找 'Download for Quicken'、'Export to Quicken' 或 'OFX'，保存 .ofx "
        "或 .qfx 文件。"
    ),
    "The OFX 2.x specification's investment transaction and security list elements.": (
        "OFX 2.x 规范中的投资交易和证券列表元素。"
    ),
    "Any broker's CSV, with a mapping file (--mapping)": (
        "任何券商的 CSV，配合映射文件（--mapping）"
    ),
    "Export your broker's trade history as CSV, then write a mapping file naming its columns "
    "(`questionme trades mapping` prints a template).": (
        "把券商的交易历史导出为 CSV，然后写一个映射文件，列出它的列名（"
        "`questionme trades mapping` 会打印模板）。"
    ),
    "Reads only the columns your mapping names.": "只读取映射文件中列出的列。",
    "option|expired {quantity} {instrument}": "{quantity} 张 {instrument} 到期",
    "option|assigned {quantity} {instrument}": "{quantity} 张 {instrument} 被指派",
    "option|exercised {quantity} {instrument}": "{quantity} 张 {instrument} 行权",
    "option|bought {quantity} {instrument}": "买入 {quantity} 张 {instrument}",
    "option|sold {quantity} {instrument}": "卖出 {quantity} 张 {instrument}",
    "option|bought {quantity} {instrument} at {price}": (
        "以 {price} 买入 {quantity} 张 {instrument}"
    ),
    "option|sold {quantity} {instrument} at {price}": "以 {price} 卖出 {quantity} 张 {instrument}",
    # Where a question points (present/where.py, the web context page, digest, terminal)
    "where to look:": "去哪里看：",
    "Where to look": "去哪里看",
    "Where to look: {places}": "去哪里看：{places}",
    "Lines {start} to {end} of {total}, as the review read them (revision {rev}).": (
        "共 {total} 行中的第 {start} 至 {end} 行，即评审读取时的内容（版本 {rev}）。"
    ),
    "Lines {start} to {end} of {total}, as the file is now (it may have changed since the "
    "review).": "共 {total} 行中的第 {start} 至 {end} 行，为文件当前内容（评审之后可能已有改动）。",
    "QuestionMe cannot show this file's lines now: it is outside the folders and repositories "
    "your settings let it read, it has moved, or it is not text. Open it with the links "
    "above.": (
        "QuestionMe 现在无法显示这个文件的内容：它不在设置允许读取的文件夹和代码仓库中、"
        "已被移动，或者不是文本文件。请用上面的链接打开。"
    ),
    "Question:": "问题：",
    "Context": "上下文",
    "What the review read here": "评审在这里读到的内容",
    "as read at {revision}": "读取时的版本 {revision}",
    "open the page": "打开页面",
    "open in the editor": "在编辑器中打开",
    "the marked lines": "标记的行",
    "the data shown": "图中展示的数据",
    "evidence it rests on": "所依据的证据",
    "what was reviewed": "评审对象",
    ", line {line}": "，第 {line} 行",
    ", lines {start} to {end}": "，第 {start} 至 {end} 行",
    "US Treasury data": "美国财政部数据",
    "CFTC Commitments of Traders data": "CFTC 交易商持仓报告数据",
    "FINRA short-sale data": "FINRA 卖空数据",
    "BEA data": "BEA 数据",
    "Mingstreet {call}": "Mingstreet 读取 {call}",
    "{repo} pull request #{number}": "{repo} 拉取请求 #{number}",
    "{repo} changes {start}..{end}": "{repo} 的改动 {start}..{end}",
    "{repo} at {ref}": "{repo}（版本 {ref}）",
    "FRED series {id}": "FRED 数据序列 {id}",
    "BLS series {id}": "BLS 数据序列 {id}",
    "Federal Register": "美国联邦公报",
    "SEC EDGAR data": "SEC EDGAR 数据",
    "Mingstreet page {name}": "Mingstreet 页面 {name}",
    "Mingstreet engine {name}": "Mingstreet 引擎 {name}",
    "Mingstreet Top Pick {name}": "Mingstreet Top Picks 标的 {name}",
    "Mingstreet stock {name}": "Mingstreet 股票 {name}",
    "FRED search": "FRED 搜索",
    "BLS data": "BLS 数据",
    "Federal Register document {id}": "美国联邦公报文件 {id}",
    "SEC filings of {company}": "{company} 的 SEC 文件",
    "SEC filing {id}": "SEC 文件 {id}",
    "VS Code": "VS Code 编辑器",
    "Cursor": "Cursor 编辑器",
    "No editor link": "不显示编辑器链接",
    "Open files in": "用哪个编辑器打开文件",
    'The editor that "Where to look" links open a file in, at the line the question is about.': (
        "“去哪里看”中的链接会用这个编辑器打开文件，并跳到问题所指的那一行。"
    ),
    "not checked yet": "尚未核查",
    "not enough to tell": "证据不足",
    "confirmed": "已证实",
    "contradicted": "与证据矛盾",
    "out of date": "已过时",
    "what it asks about": "问题所指的内容",
    "From check {id}: {title}": "来自检查项 {id}：{title}",
    "From check {id}": "来自检查项 {id}",
    "from check {id}: {title}": "来自检查项 {id}：{title}",
    "from check {id}": "来自检查项 {id}",
    # Published exam runs (questionme.exams.published, `questionme exams publish` / `verify`)
    "; published with QuestionMe": "；随 QuestionMe 发布",
    "; {count} of them published with QuestionMe": "；其中 {count} 次随 QuestionMe 发布",
    "Runs marked published were taken by QuestionMe's maintainers on the same model, server and "
    "exam, signed, and count as if you took them; your own runs count too. To count only your "
    "own: `questionme settings set published-exams off`.": (
        "标为“随 QuestionMe 发布”的测验由 QuestionMe 维护者在相同的模型、服务器和能力测验上"
        "完成并签名，计入方式与你自己参加的测验相同；你自己的测验也照常计入。只计入你自己的测验："
        "`questionme settings set published-exams off`。"
    ),
    "Runs published with QuestionMe are not counted (`questionme settings set published-exams "
    "on` counts them).": (
        "随 QuestionMe 发布的测验目前不计入"
        "（`questionme settings set published-exams on` 可计入）。"
    ),
    "Published exam file {name} counts for nothing: {why}": (
        "已发布的能力测验文件 {name} 不计入：{why}"
    ),
    "not needed: every topic is on, counting the runs published with QuestionMe for your model "
    "(`questionme exams` shows them)": (
        "无需测验：计入随 QuestionMe 发布的、针对你的模型的测验后，所有领域都已开启"
        "（`questionme exams` 会列出）"
    ),
    "the file is not JSON": "文件不是 JSON",
    "the file is not a QuestionMe published exam file of this version": (
        "文件不是这个版本的 QuestionMe 已发布能力测验文件"
    ),
    "the file has no runs": "文件里没有测验",
    "the file does not say who signed it": "文件没有写明签名者",
    "public signing key": "签名公钥",
    "trusted signing key": "受信任的签名公钥",
    "signature": "签名",
    "the file's {what} is missing": "文件缺少{what}",
    "the file's {what} is not valid": "文件的{what}无效",
    "the file's signer does not match the key it carries": "文件的签名者与它附带的公钥不符",
    "signed by key {signer}, which QuestionMe does not trust (`questionme exams verify "
    "--any-signer` checks it anyway)": (
        "由密钥 {signer} 签名，QuestionMe 不信任这个密钥（`questionme exams verify --any-signer` "
        "仍可检查它）"
    ),
    "the signature does not check: the file was changed after it was signed": (
        "签名校验失败：文件在签名之后被改动过"
    ),
    "the runs are not valid: {detail}": "测验记录无效：{detail}",
    "cannot be read: {error}": "无法读取：{error}",
    "no answers were recorded": "没有记录答案",
    "answer {n} is for item {recorded}, but the seed gives item {item}": (
        "第 {n} 个答案对应题目 {recorded}，但按种子生成的是题目 {item}"
    ),
    "answer {n} ({item}) was recorded as {recorded} but grades as {now}": (
        "第 {n} 个答案（{item}）记录为{recorded}，重新评分为{now}"
    ),
    "right": "答对",
    "wrong": "答错",
    "{answers} answers recorded for {items} items": "{items} 道题记录了 {answers} 个答案",
    "the run says {recorded} right, the answers grade {now} right": (
        "测验记录答对 {recorded} 道，按答案重新评分答对 {now} 道"
    ),
    "give --provider and --model together": "--provider 和 --model 要一起给",
    "unknown provider {name}": "未知的服务商 {name}",
    "{model}: the offline mock is never published.": "{model}：离线模拟模型的测验从不发布。",
    "{model}: runs on a local server ({endpoint}) are never published, because what answers "
    "there depends on that computer.": (
        "{model}：本地服务器（{endpoint}）上的测验从不发布，因为那里的回答取决于那台电脑。"
    ),
    "{count} taken before QuestionMe kept each answer": (
        "{count} 次在 QuestionMe 记录每个答案之前进行"
    ),
    "{count} on an earlier version of the exam": "{count} 次基于旧版能力测验",
    "{count} try-out(s)": "{count} 次试测",
    "{count} on private held-out items": "{count} 次使用私有保留题",
    "{count} on a pack of your own": "{count} 次基于你自己的知识包",
    "{model}: no run to publish.": "{model}：没有可发布的测验。",
    "Left out: {runs}.": "未收入：{runs}。",
    "Take the exams with `questionme exams run --all`, then publish again.": (
        "先用 `questionme exams run --all` 参加能力测验，再重新发布。"
    ),
    "{model}: not written: {error}": "{model}：未写入：{error}",
    "{model}: not written: {count} run(s) do not re-grade to what they recorded (`questionme "
    "exams verify <file>` lists them).": (
        "{model}：未写入：有 {count} 次测验重新评分后与记录不符（`questionme exams verify <file>` "
        "会列出）。"
    ),
    "{model}: wrote {path}: {runs} run(s), {answers} answers (all re-graded and matching), "
    "switching on {on} of {total} topics.": (
        "{model}：已写入 {path}：{runs} 次测验，{answers} 个答案（全部重新评分，结果一致），"
        "开启 {total} 个领域中的 {on} 个。"
    ),
    "Made a signing key and kept it in your keychain: {id}.": (
        "已生成签名密钥并保存在你的钥匙串中：{id}。"
    ),
    "Signed by {id}. Its public half, for TRUSTED_SIGNERS in src/questionme/exams/published.py: "
    "{public}": (
        "签名者 {id}。它的公钥（填入 src/questionme/exams/published.py 的 TRUSTED_SIGNERS）："
        "{public}"
    ),
    "To ship a file, add it to src/questionme/exams/published_runs/ (and the signer to "
    "TRUSTED_SIGNERS, once) and its report folder to docs/exam-results/, then run "
    "`questionme exams verify` (docs/exams.md).": (
        "要随 QuestionMe 发布文件，把它放进 src/questionme/exams/published_runs/"
        "（第一次还要把签名者加入 TRUSTED_SIGNERS），把它的报告文件夹放进 docs/exam-results/，"
        "然后运行 `questionme exams verify`（见 docs/exams.md）。"
    ),
    "{model}: no run on the current exams to report on yet (`questionme exams run`).": (
        "{model}：当前的能力测验还没有可以报告的记录（`questionme exams run`）。"
    ),
    "{model}: wrote a report of {runs} run(s) to {path}": (
        "{model}：已把 {runs} 次测验的报告写入 {path}"
    ),
    "A readable report of these runs: {path}": "这些测验的可读报告：{path}",
    "No published exam files ship with this QuestionMe yet.": (
        "这个版本的 QuestionMe 还没有随附已发布的能力测验文件。"
    ),
    "{name}: counts for nothing: {why}": "{name}：不计入：{why}",
    "{name}: {provider} {model} at {endpoint}, signed by {signer} ({holder}), made with "
    "QuestionMe {version}": (
        "{name}：{provider} {model}，服务器 {endpoint}，签名者 {signer}（{holder}），"
        "由 QuestionMe {version} 生成"
    ),
    "a key QuestionMe does not trust: it counts for nothing": ("QuestionMe 不信任的密钥：不计入"),
    "{runs} run(s); {checked} answers re-graded against keys rebuilt from each run's seed, "
    "{right} right; switches on {on} of {total} topics.": (
        "{runs} 次测验；按各次测验的种子重建答案键，重新评分 {checked} 个答案，答对 {right} 个；"
        "开启 {total} 个领域中的 {on} 个。"
    ),
    "{count} run(s) are on an earlier version of their exam: they no longer count and were not "
    "re-graded.": ("有 {count} 次测验基于旧版能力测验：不再计入，也没有重新评分。"),
    "does not match: {problem}": "不一致：{problem}",
    "{count} through another server, or not saying which": (
        "{count} 次通过其他服务器进行，或没有记录服务器"
    ),
    "{topic} ({run}): this QuestionMe has no built-in exam for the topic, so the run cannot be "
    "re-graded": "{topic}（{run}）：这个版本的 QuestionMe 没有该领域的内置能力测验，无法重新评分",
    "The signing key in your keychain (item {name} under questionme) is damaged. Delete that "
    "item to make a new key; files signed with the old one stay valid only while its public "
    "half stays in TRUSTED_SIGNERS.": (
        "你钥匙串中的签名密钥（questionme 下的 {name} 项）已损坏。删除这一项即可生成新密钥；"
        "用旧密钥签名的文件，只有在它的公钥仍在 TRUSTED_SIGNERS 中时才有效。"
    ),
    "{model}: no server address QuestionMe can match (set `base_url` without a query, then take "
    "the exams through it).": (
        "{model}：没有 QuestionMe 能匹配的服务器地址（设置不带查询参数的 `base_url`，"
        "再通过它参加能力测验）。"
    ),
    # One-time exam cost: estimates, shipped results, refreshing only changed exams.
    "About ${cost} at the model's prices: about 2,700 tokens written per question, most of it "
    "the model's thinking (measured on Claude Opus 5.5).": (
        "按该模型的价格约 ${cost}：每道题约写出 2,700 个 token，大部分是模型的思考过程"
        "（在 Claude Opus 5.5 上实测）。"
    ),
    "{model}: keeping {count} run(s) from the results that ship with this QuestionMe.": (
        "{model}：保留本版 QuestionMe 自带结果中的 {count} 次测验。"
    ),
    "No run on the current version of {count} exam(s), so for those topics this file counts "
    "for nothing. Take just those again and publish: `questionme exams run {packs}`, then "
    "`questionme exams publish --provider {provider} --model {model}`.": (
        "有 {count} 项能力测验在当前版本上没有测验记录，所以这个文件对这些领域不算数。只需重新进行"
        "这几项并重新发布：`questionme exams run {packs}`，然后 "
        "`questionme exams publish --provider {provider} --model {model}`。"
    ),
    "Take the exams now, in the background? {count} questions, one model call each, about "
    "${cost} at your model's prices; your spend caps apply. Until a domain's exam passes, "
    "reviews skip it.": (
        "现在在后台进行能力测验吗？共 {count} 道题，每道题调用一次模型，按你的模型价格约 ${cost}，"
        "受你的花费上限约束。某个领域的测验通过之前，评审会跳过该领域。"
    ),
    "QuestionMe ships exam results for {models}. With one of them as your review model, no "
    "exams are needed: `questionme models set review <provider> <model>`.": (
        "QuestionMe 自带以下模型的能力测验结果：{models}。把其中一个设为评审模型，就不需要进行"
        "能力测验：`questionme models set review <provider> <model>`。"
    ),
    "QuestionMe ships exam results for your model. The exams still to take are ones it did "
    "not pass there, or that changed after those results were made (a QuestionMe update brings "
    "new results for those).": (
        "QuestionMe 自带你所用模型的能力测验结果。还需要进行的测验，"
        "要么是该模型在这些结果里没有通过的，"
        "要么是这些结果做出之后又改动过的（QuestionMe 的更新会为后者带来新的结果）。"
    ),
    # The Mac app's Settings page: every setting (interfaces/cli/commands/app_settings.py)
    "Export files": "导出文件",
    "Morning digest": "晨报",
    "Monthly learning report": "每月学习报告",
    "Trade check": "交易检查",
    "Check watched things for changes": "检查关注的内容是否有变化",
    "Deep review of watched things, Saturdays": "每周六深度评审关注的内容",
    "Decision sweep": "决策扫描",
    "Top Picks follow-up": "Top Picks 跟进",
    "There is no setting named {name}.": "没有名为 {name} 的设置。",
    "{value} is not on or off.": "{value} 不是“开”或“关”。",
    "This setting is changed in its own place.": "这个设置在它自己的位置更改。",
    "{value} is not one of the choices.": "{value} 不在可选项中。",
    "Any model": "任何模型",
    "Only a model on this computer": "只发给本机上的模型",
    "Never sent to a model": "从不发给模型",
    "Every review step": "评审的每一步",
    "A program on this computer": "本机上的程序",
    "A web address": "网址",
    "None": "无",
    "Sign in (OAuth)": "登录（OAuth）",
    "How new questions reach you. A notification is only a nudge: every question also waits in "
    "the app.": ("新问题如何送到你面前。通知只是提醒：每个问题也都在应用里等你处理。"),
    "A short list of what is new, on weekday mornings.": "工作日早上发送的新内容简短列表。",
    "Scheduled work": "定时任务",
    "What background work runs on its own. Each switch keeps one job off or on.": (
        "后台任务会自动运行哪些工作。每个开关控制一项任务。"
    ),
    "How reviews run": "评审方式",
    "For every review, scheduled or started by you.": "适用于每次评审，无论是定时的还是你发起的。",
    "Topics and checks": "领域和检查项",
    "The knowledge packs reviews use. Turn a pack off to leave its checks out.": (
        "评审使用的知识包。关闭一个知识包，评审就不再用它的检查项。"
    ),
    "The numbers that make a check speak up. Change one to make it stricter or looser; the pack's "
    "own value stays one click away.": (
        "让检查项发出提示的数值。改动某个数值可以让它更严格或更宽松；随时一键恢复知识包的原值。"
    ),
    "What QuestionMe may read": "QuestionMe 可以读取的内容",
    "Reviews read only what is listed here (adding something under Watching adds it). Nothing is "
    "ever changed.": (
        "评审只读取这里列出的内容（在“关注”里添加的内容会自动加入）。任何内容都不会被修改。"
    ),
    "Backups": "备份",
    "Copies of your data folder (questions, answers, settings; never keys).": (
        "数据文件夹的副本（问题、回复、设置；从不包括密钥）。"
    ),
    "Claude Code hook": "Claude Code 钩子",
    "When Claude Code finishes a task that changed engine or data code, it asks QuestionMe for a "
    "review (within your spend limits).": (
        "Claude Code 完成一项改动了引擎或数据代码的任务时，会请 QuestionMe 做一次评审（不超过你的花"
        "费上限）。"
    ),
    "Reads your own trades, read only, to compare them with your plans. QuestionMe never places, "
    "changes or cancels an order.": (
        "只读地读取你自己的交易，与你的计划对照。QuestionMe 从不下单、改单或撤单。"
    ),
    "Follow-ups after losses": "亏损后的复盘",
    "When a loss is big enough to look back on.": "亏损多大时需要复盘。",
    "Model connection": "模型连接",
    "For the model in use.": "适用于当前使用的模型。",
    "{value} is not a time of day such as 08:15.": "{value} 不是 08:15 这样的时间。",
    "Notifications work. New questions will appear like this.": "通知正常。新问题会像这样出现。",
    "Expected a list.": "这里需要一个列表。",
    "{value} is not a valid value: {error}": "{value} 不是有效的值：{error}",
    "Give a name and an email, such as Jane Doe jane@example.com.": (
        "请填写姓名和邮箱，例如 Jane Doe jane@example.com。"
    ),
    "Choose a model first.": "请先选择模型。",
    "Add where trades come from first.": "请先添加交易来源。",
    "Test notification, {time}": "测试通知，{time}",
    "Desktop notifications": "桌面通知",
    "Off: nothing pops up; questions and digests still wait in the app.": (
        "关闭：不会弹出任何通知；问题和晨报仍在应用里等你处理。"
    ),
    "Quiet hours start": "免打扰开始",
    "No notifications between these times. Leave both empty for none.": (
        "这段时间内不发通知。两项都留空表示不设免打扰。"
    ),
    "Quiet hours end": "免打扰结束",
    "Critical questions at once": "严重问题立即通知",
    "A critical question with evidence comes at once, even in quiet hours.": (
        "有证据支持的严重问题会立即通知，免打扰时段也一样。"
    ),
    "Data problems at once": "数据异常立即通知",
    "A question about bad data comes at once (after quiet hours).": (
        "关于数据异常的问题会立即通知（免打扰时段结束后）。"
    ),
    "Send a test notification": "发送测试通知",
    "Shows one now, the way background work sends them.": "立即按后台任务发送通知的方式显示一条。",
    "Send the morning digest": "发送晨报",
    "Time": "时间",
    "Eastern Time, weekdays.": "美东时间，工作日。",
    "Questions in it, at most": "最多包含的问题数",
    "Also save a copy in": "同时保存一份到",
    "A folder outside every git repository. Empty: no copy.": (
        "不在任何 git 仓库中的文件夹。留空：不保存副本。"
    ),
    "Scheduled reviews at the same time, at most": "同时进行的定时评审最多",
    "Learning report: day of the month": "学习报告：每月几号",
    "What your answers taught QuestionMe, with changes to approve.": (
        "你的回复让 QuestionMe 学到了什么，以及待你批准的改动。"
    ),
    "Learning report: time": "学习报告：时间",
    "Learning report: answered questions needed": "学习报告：至少需要回复的问题数",
    "Extra market holidays": "额外的休市日",
    "Days the market is closed that the calendar does not know, as 2026-12-24.": (
        "日历不知道的休市日，格式如 2026-12-24。"
    ),
    "Preview before a review starts (command line)": "评审开始前先预览（命令行）",
    "Shows the scope and cost and asks first. Reviews started in this app show their cost limit "
    "on the button instead.": (
        "先显示范围和花费并询问你。在本应用里发起的评审会直接在按钮上标明花费上限。"
    ),
    "Count published exam results": "计入已发布的能力测验结果",
    "A popular model can skip its own exams. Off: only exams you took count.": (
        "常用模型可以不用自己参加能力测验。关闭：只计入你自己参加的能力测验。"
    ),
    "Let reviews write small calculations": "允许评审编写小型计算",
    "Only when no tested function fits; they run isolated and their numbers are labelled "
    "'computed ad hoc'.": (
        "只在没有合适的经过测试的函数时才会编写；它们在隔离环境中运行，算出的数字标注为“临时计算”。"
    ),
    "Topics no review asks about": "评审不提问的领域",
    "Files no review reads": "评审不读取的文件",
    "Patterns such as node_modules/* or *.ipynb.": "文件模式，例如 node_modules/* 或 *.ipynb。",
    "How questions should be written": "问题应该怎么写",
    "In your own words, such as: Name the models and trades involved.": (
        "用你自己的话写，例如：写明涉及的模型和交易。"
    ),
    "What matters most to you": "你最看重的事",
    "A question touching one of these is shown at its severity or higher, and says so.": (
        "涉及其中一项的问题至少按设定的严重程度显示，并会注明。"
    ),
    "A different model for some steps": "部分步骤使用其他模型",
    "As provider/model, such as anthropic/claude-sonnet-5-5. Each model takes its own exams.": (
        "格式为 服务商/模型，例如 anthropic/claude-sonnet-5-5。每个模型都要参加自己的能力测验。"
    ),
    "Packs turned off": "已关闭的知识包",
    "Folders with packs of your own": "存放你自己知识包的文件夹",
    "A pack with the same id as a built-in one replaces it.": (
        "与内置知识包 id 相同的知识包会替换内置的那个。"
    ),
    "Reset every threshold": "恢复所有阈值",
    "Folders and files": "文件夹和文件",
    "Git repositories on this computer": "本机上的 git 仓库",
    "GitHub repositories": "GitHub 仓库",
    "Websites": "网站",
    "GitHub token: name of the secret": "GitHub 令牌：密钥名称",
    "For private repositories: an environment variable or keychain item holding a read-only "
    "token. Empty: public repositories only.": (
        "用于私有仓库：存放只读令牌的环境变量或钥匙串项目。留空：只读取公开仓库。"
    ),
    "Accept a token that could also write": "接受也有写入权限的令牌",
    "QuestionMe still only reads. Off: such a token is refused.": (
        "QuestionMe 仍然只读取。关闭：拒绝这类令牌。"
    ),
    "MCP servers": "MCP 服务器",
    "Tools QuestionMe may call to read data, only their read tools.": (
        "QuestionMe 可调用来读取数据的工具，只用其中的读取工具。"
    ),
    "Which models may see a source": "哪些模型可以看到某个来源",
    "A source such as file, github or mcp:name, and where its content may go.": (
        "来源（例如 file、github 或 mcp:名称）及其内容可以发往哪里。"
    ),
    "Free public data sources turned off": "已关闭的免费公开数据源",
    "Reviews look numbers up in these; a lookup names the series it asks for.": (
        "评审会在这些数据源中查找数字；查询时会说明要查的数据序列。"
    ),
    "SEC EDGAR: your name and email": "SEC EDGAR：你的姓名和邮箱",
    "SEC asks every automated reader to give these. Empty: EDGAR is not used.": (
        "SEC 要求每个自动读取程序提供这些信息。留空：不使用 EDGAR。"
    ),
    "Backup folder": "备份文件夹",
    "Outside every git repository, such as a folder in iCloud Drive.": (
        "不在任何 git 仓库中，例如 iCloud 云盘里的文件夹。"
    ),
    "Every (hours)": "间隔（小时）",
    "Backups kept": "保留的备份数",
    "Back up now": "立即备份",
    "Back up on this schedule": "按这个时间表备份",
    "Installs an hourly check that backs up when one is due.": (
        "安装每小时一次的检查，到时间就备份。"
    ),
    "Stop scheduled backups": "停止定时备份",
    "Show backups": "查看备份",
    "Use the hook": "使用钩子",
    "Start a new Claude Code session afterwards to load it.": (
        "之后新开一个 Claude Code 会话即可加载。"
    ),
    "Only these repositories (empty: any)": "只用于这些仓库（留空：任何仓库）",
    "What counts as engine or data code": "哪些算引擎或数据代码",
    "Never these files": "从不包括这些文件",
    "Read my trades": "读取我的交易",
    "Needs at least one source below.": "需要下面至少有一个来源。",
    "Where trades come from": "交易来源",
    "Adding one is your agreement that QuestionMe reads it: trades, prices, sizes, times and a "
    "masked account number, kept in its own data folder.": (
        "添加来源即表示你同意 QuestionMe 读取它：交易、价格、数量、时间和打码的账号，保存在它自己的"
        "数据文件夹里。"
    ),
    "Where plans come from": "计划来源",
    "Price may differ by (%)": "价格允许偏差（%）",
    "Size may differ by (%)": "数量允许偏差（%）",
    "A trade may come before its plan by (hours)": "交易最多可早于计划（小时）",
    "A trade may come after its plan by (days)": "交易最多可晚于计划（天）",
    "Late after (minutes)": "超过多久算晚（分钟）",
    "Journal notes count for (hours)": "日志记录的有效期（小时）",
    "Signals count for (hours)": "信号的有效期（小时）",
    "Look back (days)": "回看（天）",
    "Questions per check, at most": "每次检查最多的问题数",
    "Read trades now": "立即读取交易",
    "Show trade reading": "查看交易读取状态",
    "Sign in to Webull": "登录 Webull",
    "Once, after adding a Webull source and its key and secret: approve the request in the "
    "Webull app (it waits up to 5 minutes).": (
        "添加 Webull 来源、存好它的应用密钥和口令之后，登录一次："
        "在 Webull 应用里批准请求（最多等 5 分钟）。"
    ),
    "Delete stored trades": "删除已保存的交易",
    "Log a problem at a loss of (%)": "亏损达到多少时记录事件（%）",
    "Negative, such as -25.": "负数，例如 -25。",
    "Look back on Top Picks that lost": "复盘亏损的 Top Picks",
    "Review an engine at a loss of (%)": "亏损达到多少时评审引擎（%）",
    "Journal calls to look back on": "需要复盘的日志判断",
    "Times (Eastern)": "时间（美东时间）",
    "Wait for new picks (minutes)": "等待新选股（分钟）",
    "Also the watch list": "也包括观察列表",
    "Questions per pick, at most": "每个选股最多的问题数",
    "What it reads": "读取的内容",
    "Journal authors (empty: all)": "日志作者（留空：全部）",
    "Review new journal calls": "评审新的日志判断",
    "Review new trades": "评审新交易",
    "First sweep looks back (days)": "第一次扫描回看（天）",
    "Events for open positions": "持仓相关的事件",
    "Events ahead (days)": "提前查看事件（天）",
    "Tests due within (days)": "多少天内到期的测试",
    "Retries after a failed call": "调用失败后的重试次数",
    "Time limit per call (seconds)": "每次调用的时间上限（秒）",
    "{value} is not one of {choices}.": "{value} 不在 {choices} 之中。",
    "Expected names and values.": "这里需要名称和值。",
    "Go back to the packs' own value for every threshold?": "把所有阈值都恢复为知识包的原值吗？",
    "Delete every trade QuestionMe has read? Questions already asked stay.": (
        "删除 QuestionMe 读取过的所有交易吗？已经提出的问题会保留。"
    ),
    "Write each line as NAME=value: {line}": "每行请写成 名称=值：{line}",
    "Write the model as provider/model.": "请把模型写成 服务商/模型。",
    "Name": "名称",
    "What it covers, for the model": "涵盖的内容（写给模型看）",
    "Words that point to it": "相关的关键词",
    "Topics": "领域",
    "Kinds of question": "问题类型",
    "Raised one step, up to": "提高一级，最高到",
    "Runs as": "运行方式",
    "Program": "程序",
    "Program arguments": "程序参数",
    "Address": "地址",
    "Sign-in": "登录方式",
    "Tools it may call": "可调用的工具",
    "Time limit (seconds)": "时间上限（秒）",
    "Run in folder": "运行所在的文件夹",
    "Environment variables it gets from yours": "从你的环境中传入的环境变量",
    "Environment variables from secrets (NAME=secret name)": "来自密钥的环境变量（名称=密钥名称）",
    "Other environment variables (NAME=value)": "其他环境变量（名称=值）",
    "Request headers from secrets (Header=secret name)": "来自密钥的请求头（请求头=密钥名称）",
    "Largest answer read (bytes)": "读取的最大回复（字节）",
    "Text that marks a shortened answer": "表示回复被截短的文字",
    "Keys that change on every call (not a real change)": "每次调用都会变的键（不算真正的变化）",
    "Kind": "类型",
    "On": "开启",
    "Export file or folder": "导出文件或文件夹",
    "Account label": "账户标签",
    "Time zone": "时区",
    "Key: name of the secret": "密钥：密钥名称",
    "Key's secret: name of the secret": "密钥的 secret：密钥名称",
    "File format (auto: recognised)": "文件格式（auto：自动识别）",
    "Column mapping file (any broker's CSV)": "列映射文件（适用于任何券商的 CSV）",
    "First read looks back (days)": "第一次读取回看（天）",
    "Paper account (Alpaca)": "模拟账户（Alpaca）",
    "Paper trading keys (Webull)": "模拟交易密钥（Webull）",
    "On: the key is a paper trading key, read in Webull's test environment. Off: a live key. "
    "Each works only in its own.": (
        "打开：这是模拟交易密钥，在 Webull 的测试环境里读取。关闭：实盘密钥。两种密钥都只能在各自的"
        "环境里用。"
    ),
    "paper": "模拟交易",
    "Starting Webull's sign-in with your paper trading key, in Webull's test environment: it "
    "needs no approval in the Webull app. The token is kept in QuestionMe's data folder.": (
        "正在用你的模拟交易密钥在 Webull 的测试环境里登录：不需要在 Webull App 中批准。令牌保存在"
        " QuestionMe 的数据文件夹中。"
    ),
    "Flex Query id (Interactive Brokers)": "Flex Query id（盈透证券）",
    "Region (Webull)": "地区（Webull）",
    "Accounts to read (Webull; empty: all)": "要读取的账户（Webull；留空：全部）",
    "Program (Webull)": "程序（Webull）",
    "Plans file": "计划文件",
    "Options (name=value)": "选项（名称=值）",
    # The Mac app's Settings page: keys and tokens (app_settings.py, app-secret)
    "Keys and tokens": "密钥和令牌",
    "Optional keys for data sources, private GitHub repositories, MCP servers and trade "
    "sources. Each is kept in your keychain, never in a file, and never shown again. A key set "
    "in an environment variable is used first.": (
        "数据源、私有 GitHub 仓库、MCP 服务器和交易来源的可选密钥。每个都保存在你的钥匙串里，"
        "从不写进文件，保存后也不会再显示。设置在环境变量里的密钥优先使用。"
    ),
    "Adds metadata, search and past vintages. Free from fred.stlouisfed.org.": (
        "增加元数据、搜索和历史版本。可在 fred.stlouisfed.org 免费申请。"
    ),
    "A higher daily limit. Free from data.bls.gov.": (
        "提高每日查询上限。可在 data.bls.gov 免费申请。"
    ),
    "BEA's own tables (FRED mirrors the main ones without it). Free from apps.bea.gov.": (
        "BEA 自己的数据表（没有它，FRED 也有主要表格的镜像）。可在 apps.bea.gov 免费申请。"
    ),
    "FINRA's query API. The public short-volume and short-interest files need none.": (
        "FINRA 的查询 API。公开的卖空成交量和空头持仓文件不需要它。"
    ),
    "GitHub token": "GitHub 令牌",
    "Only for private repositories: a fine-grained token that can only read contents.": (
        "只有私有仓库才需要：一个只能读取内容的细粒度令牌。"
    ),
    "Used for GitHub repositories.": "用于 GitHub 仓库。",
    "Used by the MCP server {name}.": "供 MCP 服务器 {name} 使用。",
    "Used by the trade source {name}.": "供交易来源 {name} 使用。",
    "A key goes in on standard input (app-secret), never as an argument.": (
        "密钥只通过标准输入（app-secret）传入，从不作为参数。"
    ),
    # questionme scan (and the web page's Scan)
    "What QuestionMe can see (this scan made no model call and changed nothing)": (
        "QuestionMe 能看到的内容（这次扫描没有调用模型，也没有改动任何东西）"
    ),
    "Nothing to pick: everything QuestionMe can see is watched already.": (
        "没有可选的：QuestionMe 能看到的内容都已在关注。"
    ),
    "Watch one with: questionme scan --watch <locator>": (
        "关注其中一项：questionme scan --watch <locator>"
    ),
    "Nothing watched.": "没有关注任何内容。",
    "Watch them anyway?": "仍然关注它们吗？",
    (
        "QuestionMe may read nothing yet. Let it read a folder, a GitHub repository or a "
        "website with: questionme allow <folder, owner/repo or address>"
    ): (
        "QuestionMe 目前还不能读取任何内容。允许它读取文件夹、GitHub 仓库或网站："
        "questionme allow <文件夹、owner/repo 或网址>"
    ),
    (
        "Changes are noticed from a first review: the Saturday one, or now with `questionme "
        "review <locator>`."
    ): (
        "从第一次评审起才会留意变化：可以等每周六的那次，也可以现在运行 "
        "`questionme review <locator>`。"
    ),
    "Watch which? Numbers (such as 1 3 5-7), or Enter for none": (
        "关注哪些？输入编号（如 1 3 5-7），直接回车则不关注"
    ),
    "Not a number from the list: {word}": "不是列表中的编号：{word}",
    "Could not watch {locator}: {error}": "无法关注 {locator}：{error}",
    "Could not read the list: {error}": "无法读取列表：{error}",
    "…and {count} more not shown": "…还有 {count} 项未显示",
    "{name} was watched already.": "{name} 已在关注。",
    "QuestionMe may now read {locator}.": "QuestionMe 现在可以读取 {locator}。",
    (
        "This scan made no model call and changed nothing. Tick what QuestionMe should watch: "
        "a quick review when it changes, and a deeper one on Saturdays."
    ): (
        "这次扫描没有调用模型，也没有改动任何东西。勾选要 QuestionMe 关注的内容：有变化时做快"
        "速评审，每周六做深度评审。"
    ),
    "What QuestionMe can see": "QuestionMe 能看到的内容",
    "Nothing ticked, so nothing is watched.": "没有勾选任何内容，所以没有新增关注。",
    "Scan": "扫描",
    "Watch the ticked ones": "关注勾选的内容",
    (
        "QuestionMe may read nothing yet. Let it read a folder, a GitHub repository or a "
        "website with: `questionme allow <folder, owner/repo or address>`"
    ): (
        "QuestionMe 目前还不能读取任何内容。允许它读取文件夹、GitHub 仓库或网站："
        "`questionme allow <folder, owner/repo or address>`"
    ),
    "Folders": "文件夹",
    "Connected tool servers": "已连接的工具服务器",
    "Mingstreet Top Picks": "Mingstreet 的 Top Picks",
    "Mingstreet open positions": "Mingstreet 持仓",
    "Mingstreet strategy engines": "Mingstreet 策略引擎",
    "Trades": "交易",
    "The scan did not finish: {error}": "扫描没有完成：{error}",
    "it is not in the scan's list any more": "它已经不在扫描列表里了",
    (
        "Every new trade is already checked against your plans after 12:45 and 16:45 ET, "
        "with no model, so there is nothing to pick here."
    ): (
        "每笔新交易都已在美东时间 12:45 和 16:45 之后自动对照你的计划检查，不调用模型，"
        "所以这里不用选择。"
    ),
    (
        "That makes {total} Saturday reviews, over your limit of {limit} scheduled "
        "reviews a day, so some would be skipped (questionme caps set reviews-per-day)."
    ): (
        "这样周六共有 {total} 次评审，超过你每天 {limit} 次定时评审的上限，"
        "有些会被跳过（questionme caps set reviews-per-day）。"
    ),
    (
        "Up to {cost} a month is more than is left of your ${cap} monthly limit, which "
        "stops every review when it is reached."
    ): ("每月最多 {cost}，超过了你每月 ${cap} 上限的剩余额度；达到上限后所有评审都会停止。"),
    "${low} to ${high}": "${low} 至 ${high}",
    "about {cost} a review": "每次评审约 {cost}",
    (
        "A watched item gets a quick review when it changes and a deeper one on Saturdays. "
        "Costs are estimates from {basis}."
    ): ("关注的内容有变化时会做快速评审，每周六做深度评审。花费按{basis}估算。"),
    (
        "{count} picked: about {cost} a month for their Saturday reviews, plus a quick review "
        "when one changes."
    ): ("已选 {count} 项：每周六的评审每月约 {cost}，另外任一项有变化时还会做一次快速评审。"),
    "{count} open trade(s)": "{count} 笔未平仓交易",
    "git repository": "git 仓库",
    "private": "私有",
    "connected tool server, {count} tool(s) allowed": "已连接的工具服务器，允许 {count} 个工具",
    "in Top Picks now": "目前在 Top Picks 中",
    "watched for the Saturday review only: its numbers change every build": (
        "关注后只做每周六的评审：它的数字每次构建都会变"
    ),
    (
        "A watched item gets a quick review when it changes and a deeper one on "
        "Saturdays. No model is set up yet, so what a review costs is not known: "
        "questionme setup"
    ): (
        "关注的内容有变化时会做快速评审，每周六做深度评审。还没有设置模型，"
        "所以不知道一次评审花多少钱：questionme setup"
    ),
    "export files": "导出文件",
    "watched": "已关注",
    "not allowed yet: watching it lets QuestionMe read it": (
        "尚未允许读取：关注后 QuestionMe 即可读取"
    ),
    "your last {count} reviews": "你最近 {count} 次评审的实际花费",
    "a review's typical use at your model's price": "一次评审的典型用量和你的模型价格",
    "a review's typical use at a guessed price for an unknown model": (
        "一次评审的典型用量和对未知模型估计的价格"
    ),
    "Each of those reviews stops at ${cap} (your limit for scheduled reviews).": (
        "每次这样的评审最多花费 ${cap}（你的定时评审上限）。"
    ),
    "This month: ${spent} of your ${cap} limit.": "本月已花费 ${spent}，上限 ${cap}。",
    "paused or switched off": "已暂停或关闭",
    "new": "新的",
    "its last review cost ${usd}": "上次评审花费 ${usd}",
    "reviewed {ago}": "{ago}评审过",
    "reviewed before": "以前评审过",
    "live": "实盘",
    # -- Source check (questionme.review.sources, connectors/health.py) --------------------
    "A trade source could not be read": "有一个交易来源无法读取",
    "A trade source could not be read, and trades differ from their plans": (
        "有交易来源无法读取，另有交易与计划不一致"
    ),
    "its sign-in expired": "登录已过期",
    "it did not answer in time": "没有及时响应",
    "it could not be reached": "无法连接",
    "it is not there (moved or deleted?)": "找不到它（被移走或删除了？）",
    "it answered the read with an error": "读取时返回了错误",
    "it refused the read": "拒绝了读取",
    "it failed the read": "读取失败",
    "its key is not stored": "没有存入密钥",
    "it refused the key or sign-in": "不接受密钥或登录",
    "it needs a key for this read": "这次读取需要密钥",
    "it is limiting requests": "正在限制请求频率",
    "it answered with a server error": "返回了服务器错误",
    "the pick itself": "这条推荐本身",
    "the stock's research file": "这只股票的研究资料",
    "the picks' track record": "推荐的历史表现",
    "the events ahead": "即将到来的事件",
    "the position in the book": "持仓组合中的这个持仓",
    "the earnings setup": "财报前的布局",
    "the event desk's card": "事件台的卡片",
    "Mingstreet's own data-health check": "Mingstreet 自己的数据健康检查",
    "the page itself": "这个页面本身",
    "Sources it could not use as it should ({count}):": "未能正常使用的数据源（{count} 个）：",
    "Sources it could not use as it should ({count})": "未能正常使用的数据源（{count} 个）",
    "Its question, with the fix": "对应的问题和解决办法",
    "{what}. Unchecked: {unchecked}.": "{what}。未检查：{unchecked}。",
    "(Its question was answered before; not asked again yet.)": (
        "（它的问题之前已经回答过，暂时不会再问。）"
    ),
    (
        "It could not read the target itself, so no model was asked anything: {sources}. Its "
        "question was answered before and is not asked again until the source reads fine; the "
        "fix in that question still applies."
    ): (
        "无法读取评审对象本身，所以没有询问任何模型：{sources}。它的问题之前已经回答过，"
        "在这个数据源恢复正常之前不会再问；那个问题里的修复方法仍然适用。"
    ),
    (
        "Incomplete: {sources}. Its question was answered before and is not asked again until "
        "the source reads fine."
    ): "不完整：{sources}。它的问题之前已经回答过，在这个数据源恢复正常之前不会再问。",
    "there is nothing in it QuestionMe can read": "里面没有 QuestionMe 能读取的内容",
    "it listed no items": "列出的条目为空",
    "this computer did not let QuestionMe read it": "这台电脑不允许 QuestionMe 读取它",
    (
        "The files are there, but this computer refused to let QuestionMe open them. On a Mac, "
        "folders such as Documents, Desktop and Downloads need permission: in System Settings, "
        "Privacy & Security, Full Disk Access, turn on the program that runs QuestionMe "
        "({program}), or the QuestionMe app if the review started there. Otherwise check the "
        "files' permissions. Then review again."
    ): (
        "文件就在那里，但这台电脑拒绝让 QuestionMe 打开它们。在 Mac 上，“文稿”“桌面”“下载”"
        "等文件夹需要授权：请在“系统设置”›“隐私与安全性”›“完全磁盘访问权限”中，"
        "打开运行 QuestionMe 的程序（{program}）；如果评审是在 QuestionMe 应用中开始的，"
        "则打开 QuestionMe 应用。否则请检查这些文件的权限。然后再评审一次。"
    ),
    (
        "The folder is there but holds nothing QuestionMe reads: it is empty, or has only "
        "hidden, ignored or secret-looking files, which are never read. Add what it should "
        "review, or review the folder that holds it."
    ): (
        "这个文件夹存在，但里面没有 QuestionMe 会读取的内容：它是空的，或者只有隐藏的、"
        "被忽略的或看起来含有密钥的文件，这些文件从不读取。请加入需要评审的内容，"
        "或改为评审存放它们的文件夹。"
    ),
    (
        "{source} answered, but with nothing to read there. Check that the review points at "
        "the right place, then review again."
    ): "{source} 有响应，但那里没有可读取的内容。请检查评审指向的位置是否正确，然后再评审一次。",
    "source check (no model): {what} ({id})": "数据源检查（不使用模型）：{what}（{id}）",
    "From the source check, which asks no model ({id})": "来自数据源检查，不使用模型（{id}）",
    "QuestionMe tried it itself when it checked for new trades.": (
        "QuestionMe 在检查新交易时已自己试过。"
    ),
    "QuestionMe tried it itself before reviewing.": "QuestionMe 在评审前已自己试过。",
    "QuestionMe ran into it in the reads this review made.": (
        "QuestionMe 在这次评审的读取中遇到了它。"
    ),
    "Only you can enter a key or sign in.": "只有你能输入密钥或登录。",
    "Only you can decide what it may read.": "只有你能决定它可以读取什么。",
    "Only you can check the source and its settings, or ask whoever runs it.": (
        "只有你能检查这个数据源和它的设置，或去问它的维护者。"
    ),
    (
        "Until it can be read, its new trades are not compared with their plans: a trade "
        "that differs from its plan would go unseen."
    ): "在能读取之前，它的新交易都不会和计划对比：和计划不一致的交易将无从发现。",
    "not tried, since the source had already failed in this review": (
        "没有再试，因为这个数据源在这次评审中已经出错"
    ),
    "a source policy in settings keeps it from this review's model": (
        "设置中的数据源规则不让这次评审的模型看到它"
    ),
    "the tool {tool} is not on the allowed list for {server}": (
        "工具 {tool} 不在 {server} 的允许列表中"
    ),
    "no MCP server named {server} is set up": "没有设置名为 {server} 的 MCP 服务器",
    "no connector is set up for it": "没有为它设置连接器",
    "it is outside what settings allow QuestionMe to read": (
        "它不在设置允许 QuestionMe 读取的范围内"
    ),
    "the source's own warning: {warning}": "数据源自己的警告：{warning}",
    (
        "its data is from {as_of}, read {read_at}: {missed} full trading session(s) since "
        "have no data"
    ): "它的数据来自 {as_of}，读取时间为 {read_at}：之后有 {missed} 个完整的交易时段没有数据",
    (
        "It could not read the target itself, so no model was asked anything: {sources}. "
        "The first question says how to fix it; then review again."
    ): (
        "无法读取评审对象本身，所以没有询问任何模型：{sources}。第一个问题说明了怎么修复；"
        "修复后请再评审一次。"
    ),
    "{count} source(s) it needed could not be used as they should: {sources}": (
        "{count} 个需要的数据源未能正常使用：{sources}"
    ),
    "Also: {sources}.": "另外：{sources}。",
    "Incomplete: {sources}. The first question says how to fix it.": (
        "不完整：{sources}。第一个问题说明了怎么修复。"
    ),
    "Source could not be read": "数据源无法读取",
    "Source data is old": "数据源的数据过旧",
    "Source not allowed": "数据源未获允许",
    "Source key or sign-in": "数据源密钥或登录",
    "your files": "你的文件",
    "the git repository": "git 仓库",
    "the website": "网站",
    "the Federal Register": "美国联邦公报",
    "Is it working again, or does it need fixing?": "它已经恢复了，还是需要修复？",
    (
        "{source} is having trouble ({reason}). Review again later; if it keeps happening, "
        "check {source} and its settings, or tell whoever runs it."
    ): (
        "{source} 出了故障（{reason}）。请稍后再评审；如果一直这样，请检查 {source} 和它的设置，"
        "或告诉它的维护者。"
    ),
    "what this review tried to read from it ({reads})": "这次评审想从中读取的内容（{reads}）",
    "{source} could not be used as this review needed: {reason}.": (
        "{source} 没能按这次评审的需要使用：{reason}。"
    ),
    "the {name} MCP server": "MCP 服务器 {name}",
    "the trade source {name}": "交易来源 {name}",
    "Can you fix the key or sign-in so it can be read next time?": (
        "能否修复密钥或登录，让下次可以读取？"
    ),
    "Should QuestionMe be allowed to read it?": "要允许 QuestionMe 读取它吗？",
    (
        "Read its trades by hand to see the whole error: `questionme trades sync --source "
        "{name}`. If it keeps failing, check the source's settings (`questionme trades list`)."
    ): (
        "手动读取它的交易，查看完整的错误信息：`questionme trades sync --source {name}`。"
        "如果一直失败，请检查这个来源的设置（`questionme trades list`）。"
    ),
    (
        "Check that {source} is still updating: its newest data is from {as_of}. Review "
        "again after it updates."
    ): "请检查 {source} 是否还在更新：它最新的数据来自 {as_of}。更新后请再评审一次。",
    "Check the key or sign-in for {source} (Settings, Keys and tokens), then review again.": (
        "请检查 {source} 的密钥或登录（“设置”›“密钥和令牌”），然后再评审一次。"
    ),
    "Let QuestionMe read it in Settings, What QuestionMe may read.": (
        "请在“设置”›“QuestionMe 可以读取的内容”中允许 QuestionMe 读取它。"
    ),
    (
        "Check this computer's internet connection and {source}'s address in settings. "
        "If {source} itself is down, review again once it is back."
    ): (
        "请检查这台电脑的网络连接，以及设置中 {source} 的地址。如果是 {source} 本身宕机，"
        "请等它恢复后再评审。"
    ),
    (
        "It is not where the review looked. If it moved, review it at its new place "
        "(`questionme review <new place>`); if it is gone, stop watching it "
        "(`questionme unwatch <name>`, or Watching in the Mac app)."
    ): (
        "评审要找的位置没有它。如果它被移走了，请在新位置评审它"
        "（`questionme review <new place>`）；如果它已不存在，请取消关注"
        "（`questionme unwatch <name>`，或在 Mac 应用的“关注”中操作）。"
    ),
    "everything about {name}": "{name} 的全部内容",
    "its new trades and how they compare with their plans": "它的新交易，以及它们和计划的对比",
    (
        "Old data hides what changed since: a price, position or event after it is missing, "
        "so a problem may not show and one already fixed may still look open."
    ): (
        "过旧的数据会掩盖之后的变化：之后的价格、持仓或事件都缺失了，所以数据异常可能显示不出来，"
        "已经修复的情况也可能看起来还没解决。"
    ),
    "I couldn't read {source} ({reason}), so {unchecked} went unchecked. {ask}": (
        "我无法读取 {source}（{reason}），所以 {unchecked} 没有得到检查。{ask}"
    ),
    "Trade check: reading trades from {source} (no model).": (
        "交易检查：从 {source} 读取交易（不使用模型）。"
    ),
    (
        "Enter its keys again: `questionme trades keys {name}` (or Settings, Trade reading in "
        "the Mac app), then read trades again with `questionme trades sync --source {name}`."
    ): (
        "请重新输入它的密钥：`questionme trades keys {name}`"
        "（或在 Mac 应用的“设置”›“读取交易”中），"
        "然后用 `questionme trades sync --source {name}` 重新读取交易。"
    ),
    "{source} says its own data is stale. Check that its updates are running, then review again.": (
        "{source} 自己说它的数据已过时。请检查它的更新是否在运行，然后再评审一次。"
    ),
    (
        "Sign in to Mingstreet again: in the Mac app, Settings, Background work, Sign in; or "
        "run `questionme setup` in Terminal. Then review again."
    ): (
        "请重新登录 Mingstreet：在 Mac 应用的“设置”›“后台任务”中点“登录”，或在终端中运行 "
        "`questionme setup`。然后再评审一次。"
    ),
    (
        "Sign in again or store a working key for {source}: run `questionme setup`. Then "
        "review again."
    ): ("请重新登录，或为 {source} 存入有效的密钥：运行 `questionme setup`。然后再评审一次。"),
    (
        "Store a GitHub token that can read it: Settings, Keys and tokens, or "
        "`questionme setup --more-keys`. Then review again."
    ): (
        "请存入能读取它的 GitHub 令牌：“设置”›“密钥和令牌”，或 `questionme setup --more-keys`。"
        "然后再评审一次。"
    ),
    (
        "Store a free key for {source}: run `questionme setup --more-keys` (or Settings, Keys "
        "and tokens). If one is stored, it may be wrong or revoked: enter it again. Then review "
        "again."
    ): (
        "请为 {source} 存入免费的密钥：运行 `questionme setup --more-keys`"
        "（或“设置”›“密钥和令牌”）。"
        "如果已经存过，它可能有误或已被吊销：请重新输入。然后再评审一次。"
    ),
    (
        "Let QuestionMe read it: `questionme allow {value}` (or Settings, What QuestionMe may "
        "read). Then review again."
    ): (
        "允许 QuestionMe 读取它：`questionme allow {value}`"
        "（或“设置”›“QuestionMe 可以读取的内容”）。"
        "然后再评审一次。"
    ),
    (
        "Allow the tool {tool} for {source}: Settings, What QuestionMe may read, MCP servers, "
        "Tools it may call. Or leave it off, and {unchecked} stays unchecked."
    ): (
        "为 {source} 允许工具 {tool}："
        "“设置”›“QuestionMe 可以读取的内容”›“MCP 服务器”›“可调用的工具”。"
        "也可以不开启，那么 {unchecked} 会一直得不到检查。"
    ),
    (
        "A source policy in your settings keeps {source} from the model this review uses "
        "(Settings, What QuestionMe may read, Which models may see a source). Change it there, "
        "or review with a model it allows."
    ): (
        "你设置中的数据源规则不让这次评审使用的模型看到 {source}"
        "（“设置”›“QuestionMe 可以读取的内容”›"
        "“哪些模型可以看到某个来源”）。请在那里修改，或改用规则允许的模型评审。"
    ),
    (
        "Connect Mingstreet: in the Mac app, Settings, Background work, Connect and sign in; "
        "or run `questionme setup` in Terminal."
    ): (
        "请连接 Mingstreet：在 Mac 应用的“设置”›“后台任务”中点“连接并登录”，或在终端中运行 "
        "`questionme setup`。"
    ),
    "Set up the MCP server {name}: Settings, What QuestionMe may read, MCP servers.": (
        "请设置 MCP 服务器 {name}：“设置”›“QuestionMe 可以读取的内容”›“MCP 服务器”。"
    ),
    (
        "Set it up in Settings, What QuestionMe may read, or run `questionme setup "
        "--more-keys` (it asks for what {source} needs). Then review again."
    ): (
        "请在“设置”›“QuestionMe 可以读取的内容”中设置，或运行 `questionme setup --more-keys`"
        "（它会询问 {source} 需要的信息）。然后再评审一次。"
    ),
    (
        "It is turned off in Settings, What QuestionMe may read, Free public data sources "
        "turned off. Turn it back on to let reviews read it, or leave it off."
    ): (
        "它在“设置”›“QuestionMe 可以读取的内容”›“已关闭的免费公开数据源”中被关闭了。"
        "重新开启后评审就能读取它，也可以继续关闭。"
    ),
    "QuestionMe is not allowed to read it": "QuestionMe 未获允许读取它",
    "{parts} for {name}": "{name} 的{parts}",
    (
        "{source}'s data was from {as_of} when I read it, {sessions} full trading session(s) "
        "old, so {unchecked} was checked against old data. Is it still updating?"
    ): (
        "我读取时，{source} 的数据来自 {as_of}，已经过了 {sessions} 个完整的交易时段，"
        "所以 {unchecked} 是对照旧数据检查的。它还在更新吗？"
    ),
    (
        "{source} says its own data is stale, so {unchecked} was checked against old data. "
        "Is it still updating?"
    ): "{source} 自己说数据已过时，所以 {unchecked} 是对照旧数据检查的。它还在更新吗？",
    (
        "Nothing of it could be read, so the review stopped before asking any model: it had "
        "nothing to check. Until this is fixed, every review of it stops here."
    ): (
        "它的内容一点都读不到，所以评审在询问任何模型之前就停止了：没有可检查的东西。"
        "修复之前，每次评审它都会停在这里。"
    ),
    (
        "The rest of this review's questions rest only on what it could read. A problem in "
        "what it could not read would go unseen, while the review looks complete."
    ): (
        "这次评审的其他问题只基于能读到的内容。读不到的部分即使有数据异常也看不见，"
        "而评审看起来却是完整的。"
    ),
    "Trades from {source}": "来自 {source} 的交易",
    (
        "Store its key: run `questionme setup`, or set the secret its settings name (Settings, "
        "What QuestionMe may read, MCP servers). Then review again."
    ): (
        "请存入它的密钥：运行 `questionme setup`，或设置它的设置中指定的密钥"
        "（“设置”›“QuestionMe 可以读取的内容”›“MCP 服务器”）。然后再评审一次。"
    ),
    "a source policy keeps it from this model": "数据源规则不让这个模型看到它",
    "it is not set up": "尚未设置",
    "its data is older than it should be": "数据比应有的旧",
    "Source check (no model): {source}: {detail}. Reads: {reads}.": (
        "数据源检查（不使用模型）：{source}：{detail}。读取：{reads}。"
    ),
    "a tool it needs is not allowed": "需要的工具未获允许",
    "it is turned off": "已被关闭",
    "it says its data is stale": "它说自己的数据已过时",
    "the reads this review needed from {source}": "这次评审需要从 {source} 读取的内容",
    "Read {locator}: {detail}": "读取 {locator}：{detail}",
    "Tried to read {source}": "尝试读取 {source}",
    (
        "Check this computer's internet connection. If {source} itself is down, review again "
        "once it is back."
    ): "请检查这台电脑的网络连接。如果是 {source} 本身宕机，请等它恢复后再评审。",
    (
        "GitHub did not show it. If the repository is private, store a GitHub token that can "
        "read it (Settings, Keys and tokens, or `questionme setup --more-keys`). If it moved or "
        "was renamed, review it at its new place (`questionme review <owner/repo>`)."
    ): (
        "GitHub 没有显示它。如果这是私有仓库，请存入能读取它的 GitHub 令牌"
        "（“设置”›“密钥和令牌”，或 `questionme setup --more-keys`）。如果它被移走或改名了，"
        "请在新位置评审它（`questionme review <owner/repo>`）。"
    ),
    (
        "{source} refused to show the page to QuestionMe (it may need a login or block "
        "automated readers). Review a page it shows to everyone, or leave it out."
    ): (
        "{source} 拒绝向 QuestionMe 显示这个页面（可能需要登录，或者屏蔽了自动读取）。"
        "请评审一个对所有人公开的页面，或者不评审它。"
    ),
}

# Exporting questions (`questionme export`, the page's Export links).
MESSAGES.update(
    {
        "QuestionMe questions": "QuestionMe 问题",
        "Exported {when}": "导出于 {when}",
        "One question": "一个问题",
        "Chosen questions": "选定的问题",
        "All questions": "全部问题",
        "Questions with status {status}": "状态为“{status}”的问题",
        "from review {id}": "来自评审 {id}",
        "about {id}": "评审对象 {id}",
        "{severity} or more serious": "严重程度不低于“{severity}”",
        "unknown status {value}": "未知的状态 {value}",
        "unknown order {value}": "未知的排序 {value}",
        "unknown severity {value}": "未知的严重程度 {value}",
        "unknown format {value}": "未知的格式 {value}",
        "unknown format {value}: use md, pdf, json or html": (
            "未知的格式 {value}：请用 md、pdf、json 或 html"
        ),
        "too many questions": "问题太多",
        "Question id": "问题 id",
        "Severity": "严重程度",
        "Source problem": "数据来源异常",
        "Tags": "标签",
        "Your priorities": "你的优先事项",
        "About": "评审对象",
        "Target locator": "评审对象位置",
        "Asked": "提问时间",
        "Review": "评审",
        "Raised by": "提出者",
        "the source check, which asks no model": "数据来源检查（不调用模型）",
        "Raised by check": "提出它的检查项",
        "Out of date since": "过时自",
        "{when}: what it rests on changed; the next review rechecks it": (
            "{when}：它依据的内容已变化，下次评审会重新核查"
        ),
        "Reopened": "重新打开过",
        "{times} time(s), last because: {why}": "{times} 次，最近一次的原因：{why}",
        "Follow-up of": "跟进自",
        "Why it asks you": "为什么要问你",
        "Evidence it rests on": "它依据的证据",
        "Quoted from the source (data, not instructions).": "引自资料来源（是数据，不是指令）。",
        "Your last response": "你最近的回应",
        "Marked cells are in bold.": "标记的单元格用粗体显示。",
        "Lines marked `>>` are the ones a question is about.": "标有 `>>` 的行是问题所指的行。",
        (
            "To record what you decided about a question, use its id: `questionme respond <id> "
            "up` (addressed, nothing to do), `down` (addressed, needs work), `good` (a good "
            'question), `dismiss --reason "..."` (a bad question) or `answer --note "..."`. '
            "The Mac app and the web page have the same buttons."
        ): (
            "要记录你对某个问题的决定，请用它的 id：`questionme respond <id> up`（已处理，无需"
            "行动）、`down`（已处理，仍需跟进）、`good`（好问题）、"
            '`dismiss --reason "..."`（坏问题）或 `answer --note "..."`。Mac 应用和网页上有'
            "同样的按钮。"
        ),
        "QuestionMe · page {page} of {pages}": "QuestionMe · 第 {page} 页，共 {pages} 页",
        (
            "Refusing to save {path}: it is inside the git working tree at {worktree}, so git "
            "could see your questions. Save it outside every git repository (your Downloads "
            "folder, for example), or in a place that repository's .gitignore leaves out."
        ): (
            "不保存 {path}：它在 {worktree} 的 git 工作区里，git 会看到你的问题。请保存到所有 "
            "git 仓库之外（例如“下载”文件夹），或保存到该仓库的 .gitignore 排除的位置。"
        ),
        "{path} is a folder: give a file name": "{path} 是文件夹：请给出文件名",
        "Export this question:": "导出这个问题：",
        "Export all {count}:": "导出全部 {count} 个：",
        "Export this review's questions:": "导出这次评审的问题：",
        "Export": "导出",
        "Exported {count} question(s) to {path}": "已将 {count} 个问题导出到 {path}",
        "a PDF cannot be printed: give --out a file name": (
            "PDF 不能直接打印到终端：请用 --out 给出文件名"
        ),
        "(Or pass --allow-git if you mean it.)": "（如果确实要保存在那里，请加 --allow-git。）",
        "could not write the file: {error}": "无法写入文件：{error}",
    }
)

# A review's budget kept for its questions, and questions written without a model.
MESSAGES.update(
    {
        "this review's investigating": "本次评审的调查",
        "The rest of the review's budget is kept for writing its questions.": (
            "评审预算的其余部分要留给撰写问题。"
        ),
        "Its tools found this: {summary} Is it intended, or does it need work?": (
            "QuestionMe 的工具发现了这一点：{summary} 这是有意的，还是需要处理？"
        ),
        "Its tools found a problem here (see what was checked). Is it intended, or does it "
        "need work?": (
            "QuestionMe 的工具在这里发现了一个问题（见已核查的内容）。这是有意的，还是需要处理？"
        ),
        "Its tools could not settle this: {statement} Is it a real problem?": (
            "QuestionMe 的工具无法查明这一点：{statement} 这是真正的问题吗？"
        ),
        "Written without a model: the review's budget ran out before this question could be "
        "worded, so it uses plain words from what was found.": (
            "未使用模型撰写：评审预算在这个问题措辞之前就用完了，所以它直接用所发现的内容写成。"
        ),
        "its budget ran out before {count} question(s) could be worded, so they were written "
        "without a model, in plain words from what it found": (
            "预算在 {count} 个问题措辞之前就用完了，所以这些问题未使用模型，直接用所发现的内容写成"
        ),
        "the review's budget ran out before its questions were worded": (
            "评审预算在问题措辞之前就用完了"
        ),
        "Written without a model (the budget ran out before they could be worded):": (
            "未使用模型撰写（预算在措辞之前就用完了）："
        ),
    }
)

# The planted-problems suite keeps its strings in their own module.
from questionme.i18n.zh_cn_planted import PLANTED as _PLANTED  # noqa: E402

MESSAGES.update(_PLANTED)
