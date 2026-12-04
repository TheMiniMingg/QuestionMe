"""Simplified Chinese (简体中文, as written in mainland China).

``TERMS`` translates stored values (severities, statuses, categories, domains...) for
display; the values themselves never change. ``MESSAGES`` maps each English string in the
code to its translation. Placeholders (``{count}``) must stay exactly as in the English:
``tests/i18n`` checks that.

House style, so every screen reads the same:

* review 评审, question 问题, finding 结论, target 评审对象, digest 晨报, notice 提醒,
  scheduler 调度程序, exam 能力测验, domain 领域, pack check 检查项, evidence 证据,
  premise 前提, spend cap 花费上限, keychain 钥匙串, data folder 数据文件夹.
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
    "No open questions. Run a review, or wait for the next scheduled one.": (
        "没有待处理的问题。可以发起一次评审，或等待下一次定时评审。"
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
    "Font name, such as Avenir Next or LXGW WenKai": "字体名称，例如 Avenir Next 或 LXGW WenKai",
    "Type a font name to use another font.": "要使用其他字体，请填写字体名称。",
    "Line spacing": "行距",
    "Tight": "较紧",
    "Normal": "标准",
    "Relaxed": "舒适",
    "Loose": "宽松",
    "Very loose": "很宽松",
    "Spacing between cards": "卡片间距",
    "Comfortable": "宽松",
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
    # -- Morning digest and notifications ------------------------------------------------
    "QuestionMe digest, {day}": "QuestionMe 晨报 · {day}",
    "**Health.** {line}": "**运行状况：**{line}",
    "## Questions ({count})": "## 问题（{count}）",
    "## Questions": "## 问题",
    "## Notices": "## 提醒事项",
    "{count} more new question(s) held back by the attention budget: `questionme questions`.": (
        "另有 {count} 个新问题因注意力预算暂未列出：`questionme questions`。"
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
    "Reopened: {reason}": "已重新打开：{reason}",
    "Respond: `questionme respond {id} up|down|good|dismiss` (or tap it in Claude)": (
        "回复：`questionme respond {id} up|down|good|dismiss`（或在 Claude 中点选）"
    ),
    "Notice": "提醒",
    "{count} scheduler problems": "调度程序出现 {count} 个问题",
    " And {count} more: `questionme schedule status`.": (
        "另外还有 {count} 个：`questionme schedule status`。"
    ),
    "{count} review(s) still running; their questions go in the next digest.": (
        "还有 {count} 次评审在进行中；它们的问题会放进下一期晨报。"
    ),
    "{count} review(s) failed: {errors}": "{count} 次评审失败：{errors}",
    "unknown error": "未知错误",
    "{count} more in the next digest.": "另有 {count} 个将放进下一期晨报。",
    " (+{count} more)": "（另有 {count} 个）",
    "{count} question(s)": "{count} 个问题",
    "review problem": "评审出现问题",
    "QuestionMe: critical": "QuestionMe：严重问题",
    "QuestionMe: critical ({count})": "QuestionMe：严重问题（{count}）",
    "{count} more critical question(s): `questionme questions`.": (
        "另有 {count} 个严重问题：`questionme questions`。"
    ),
    "QuestionMe: data problem": "QuestionMe：数据问题",
    "QuestionMe: data problems ({count})": "QuestionMe：数据问题（{count}）",
    "Bad data feeds every decision made on it, so these are sent as soon as they are found.": (
        "错误的数据会影响基于它做出的每一个决策，所以这类问题一经发现就会立即发送。"
    ),
    "{count} more data problem(s): `questionme questions`.": (
        "另有 {count} 个数据问题：`questionme questions`。"
    ),
    # -- Health line ---------------------------------------------------------------------
    "just now": "刚刚",
    "{minutes} min ago": "{minutes} 分钟前",
    "{hours} h ago": "{hours} 小时前",
    "{days} days ago": "{days} 天前",
    "{ok} of {total} scheduled runs ok": "{total} 次定时运行中 {ok} 次正常",
    "{count} missed": "错过 {count} 次",
    "{count} failed": "失败 {count} 次",
    "{count} review(s) failed": "{count} 次评审失败",
    "{running} running, {queued} queued": "{running} 个进行中，{queued} 个排队中",
    "spend this month {spent} of {cap}": "本月花费 {spent}（上限 {cap}）",
    "spend this month {spent}": "本月花费 {spent}",
    "Mingstreet data as of {when}": "Mingstreet 数据截至 {when}",
    "Mingstreet reports {count} data problem(s)": "Mingstreet 报告了 {count} 个数据问题",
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
    "problem confirmed": "问题已证实",
    "checked, not a problem": "已核查，不是问题",
    "Questions ({count}):": "问题（{count}）：",
    "Note: QuestionMe is not allowed to read {locator}, so this review sees only what you "
    'typed. To let it, add "{value}" to "connectors" > "{field}" in {where}, then review '
    "again.": (
        "注意：QuestionMe 无权读取 {locator}，所以这次评审只能看到你输入的内容。"
        "如需允许，请在 {where} 中把 “{value}” 加入 “connectors” > “{field}”，然后重新评审。"
    ),
    "no question {n} in your last list; run `questionme questions` first": (
        "上一次的列表中没有第 {n} 个问题；请先运行 `questionme questions`"
    ),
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
    "Model key: using the one in your {where}.": "模型密钥：使用你的{where}中已有的密钥。",
    " (Enter to skip if the server needs none)": "（服务器不需要密钥时，直接按回车跳过）",
    " (Enter to skip if you signed in with `ant auth login`)": (
        "（如果已用 `ant auth login` 登录，直接按回车跳过）"
    ),
    "{provider} API key": "{provider} API 密钥",
    "No {provider} key. Set {var} or use --key-stdin.": (
        "没有 {provider} 密钥。请设置 {var}，或使用 --key-stdin。"
    ),
    "Note: Anthropic keys usually start with sk-ant-.": "注意：Anthropic 密钥通常以 sk-ant- 开头。",
    "Model key: stored in the system keychain ({keychain}).": (
        "模型密钥：已存入系统钥匙串（{keychain}）。"
    ),
    "Note: your {where} is still set and is used before the keychain. Unset it to use the "
    "new key.": "注意：你的{where}仍然有设置，并且会优先于钥匙串使用。请取消它，才能使用新密钥。",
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
    "{label}: using the one in your {where}.": "{label}：使用你的{where}中已有的值。",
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
    "neither Claude Code nor the Claude desktop app was found; add QuestionMe later with "
    "`claude mcp add --scope user questionme -- {argv}`": (
        "没有找到 Claude Code 或 Claude 桌面应用；之后可以用 "
        "`claude mcp add --scope user questionme -- {argv}` 添加 QuestionMe"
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
    # -- Doctor --------------------------------------------------------------------------
    "doctor|Reviews": "评审",
    "Data folder": "数据文件夹",
    "Model key": "模型密钥",
    "Mingstreet": "Mingstreet",
    "Scheduler": "调度程序",
    "Notifications": "通知",
    "Waiting for you": "等你处理",
    "could not check: {error}": "无法检查：{error}",
    "set QUESTIONME_DATA_DIR outside any repo": "请把 QUESTIONME_DATA_DIR 设为任何仓库之外的位置",
    "{folder} (outside every git repository)": "{folder}（不在任何 git 仓库中）",
    "no model chosen yet": "还没有选择模型",
    "mock (for tests and demos: it asks nothing useful)": (
        "mock（仅用于测试和演示：不会提出有用的问题）"
    ),
    "none stored": "未保存",
    " (fine if you signed in another way or the server needs none)": (
        "（如果你已用其他方式登录，或服务器不需要密钥，则没有问题）"
    ),
    "only in {where}: background reviews and Claude's apps start without your shell's "
    "environment, so they cannot see it": (
        "只在{where}中：后台评审和 Claude 应用启动时不会带上你的 shell 环境，所以看不到它"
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
    "{apps} start(s) a different QuestionMe install": "{apps}启动的是另一个 QuestionMe 安装",
    "added to {apps}": "已添加到 {apps}",
    "QuestionMe is not added to Claude, so you cannot ask for reviews or answer there": (
        "QuestionMe 还没有添加到 Claude，所以无法在 Claude 中发起评审或回答问题"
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
}
