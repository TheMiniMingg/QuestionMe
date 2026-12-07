"""Simplified Chinese for the planted-problems suite (``questionme planted``, its pages and
its scorecard). Merged into :data:`questionme.i18n.zh_cn.MESSAGES`; the same house style
applies (评审 for review, 钥匙串 for keychain, a space between Chinese and Latin text)."""

from __future__ import annotations

PLANTED: dict[str, str] = {
    # Rarities and topic groups (questionme.planted.cases)
    "in textbooks and checklists; turns up in many projects": (
        "教科书和检查清单里都有；在很多项目中都会出现"
    ),
    "known to specialists; easy to miss without looking for it": (
        "专业人士知道；不专门去找就容易漏掉"
    ),
    "needs unusual conditions, or is a known incident class few reviews look for": (
        "需要不常见的条件，或是一类已知事故、但很少有评审会去找"
    ),
    "Common": "常见",
    "Uncommon": "不常见",
    "Rare": "罕见",
    "Research, backtesting, statistics, machine learning and numerical methods": (
        "研究、回测、统计、机器学习与数值方法"
    ),
    "Options, futures and volatility": "期权、期货与波动率",
    "Orders, execution and market structure": "订单、执行与市场结构",
    "Data, software, systems, AI and operations": "数据、软件、系统、AI 与运维",
    "Portfolio risk, your own process and behaviour": "组合风险、自身流程与行为",
    "Fundamentals, valuation, earnings and sectors": "基本面、估值、财报与行业",
    "Rates, macro, policy, currencies and flows": "利率、宏观、政策、汇率与资金流",
    "Accounts, settlement and tax": "账户、交收与税务",
    # questionme planted list / answers
    "control": "对照",
    "{cases} case(s), {problems} planted problem(s): {common} common, {uncommon} uncommon, "
    "{rare} rare; {controls} control case(s) with nothing planted.": (
        "{cases} 个案例，{problems} 个埋入的问题：常见 {common} 个，不常见 {uncommon} 个，"
        "罕见 {rare} 个；另有 {controls} 个什么都没埋的对照案例。"
    ),
    "Topic groups:": "主题组：",
    "What was planted in one: questionme planted answers CASE": (
        "查看某个案例埋了什么：questionme planted answers CASE"
    ),
    "A control: nothing is planted in it.": "对照案例：里面没有埋入任何问题。",
    "What": "是什么",
    "Where": "在哪里",
    "If missed live": "实盘中漏掉的后果",
    "Covered by check": "对应的检查",
    "none (open reasoning)": "没有（靠开放式推理）",
    "Fine as it is": "这样没问题",
    # estimate / run
    "say the model as provider:model, for example anthropic:claude-haiku-5-5": (
        "请用 provider:model 的形式写模型，例如 anthropic:claude-haiku-5-5"
    ),
    "{what} must be an amount in dollars": "{what} 必须是美元金额",
    "{what} must be more than $0": "{what} 必须大于 $0",
    "give --sample or --case, not both": "请只给 --sample 或 --case 其中之一",
    "measured on your run of {count} case(s) on {model}": (
        "按你在 {model} 上运行 {count} 个案例的实测"
    ),
    "typical use for a review": "按一次评审的典型用量",
    "; QuestionMe has no price for this model, so a high one is assumed": (
        "；QuestionMe 没有这个模型的价格，所以按较高的价格估算"
    ),
    "{model}: {cases} case(s), about ${low} to ${high} in all (${case_low} to ${case_high} a "
    "case, {basis}).": (
        "{model}：{cases} 个案例，总计约 ${low} 至 ${high}（每个案例 ${case_low} 至 "
        "${case_high}，{basis}）。"
    ),
    "Cases will likely stop at their ${cap} cap with some concerns unchecked.": (
        "案例很可能在 ${cap} 的上限处停下，有些疑点来不及核实。"
    ),
    "Each case stops at ${cap}.": "每个案例最多花费 ${cap}。",
    "The run stops before it could pass ${total}: a case starts only while its cap still fits.": (
        "整次运行在可能超过 ${total} 之前停下：只有剩余额度还容得下一个案例的上限时，"
        "才会开始这个案例。"
    ),
    "All together: about ${low} to ${high}.": "合计：约 ${low} 至 ${high}。",
    "{cases} case(s) with {problems} planted problem(s). These are estimates; the run shows "
    "it again and asks before it starts.": (
        "{cases} 个案例，含 {problems} 个埋入的问题。以上都是估算；"
        "运行前会再次显示并先征求你的同意。"
    ),
    "{count} case(s) changed since this run reviewed them, so they are reviewed again: "
    "{cases}.": "这次运行评审过之后，有 {count} 个案例改动了，所以会重新评审：{cases}。",
    "{count} case(s) failed with an error last time, so they are reviewed again: {cases}.": (
        "上次有 {count} 个案例因出错而中断，所以会重新评审：{cases}。"
    ),
    "Run {id} has no case {cases}.": "运行 {id} 中没有案例 {cases}。",
    "{count} case(s) you named are reviewed again: {cases}.": (
        "你指定的 {count} 个案例会重新评审：{cases}。"
    ),
    "Run {id} was made on an earlier version of the cases; start a new one.": (
        "运行 {id} 是在较早版本的案例上做的；请重新开始一次。"
    ),
    "Blind review of {cases} case(s) ({problems} planted problem(s)) on {model}, one full "
    "review each, written in English for scoring.": (
        "在 {model} 上盲评 {cases} 个案例（含 {problems} 个埋入的问题），每个案例一次完整评审，"
        "为便于评分用英文撰写。"
    ),
    "Nothing left to run.": "没有剩下要运行的案例。",
    "Reviewing {case}...": "正在评审 {case}……",
    "{case}: {status}, {caught} of {planted} caught ({partly} partly), {questions} "
    "question(s), ${cost}": (
        "{case}：{status}，{planted} 个中发现 {caught} 个（部分点到 {partly} 个），"
        "{questions} 个问题，${cost}"
    ),
    "QuestionMe cannot use {model}: {error}. Run `questionme setup` to add its key.": (
        "QuestionMe 无法使用 {model}：{error}。请运行 `questionme setup` 添加它的密钥。"
    ),
    "Stopped. Carry on with: questionme planted run --resume {id}": (
        "已停止。继续运行：questionme planted run --resume {id}"
    ),
    "Stopped early: {why}. Carry on with: questionme planted run --resume {id}": (
        "提前停止：{why}。继续运行：questionme planted run --resume {id}"
    ),
    # runs / report
    "No runs yet. Start one with: questionme planted run": (
        "还没有运行记录。开始一次：questionme planted run"
    ),
    "No runs yet.": "还没有运行记录。",
    "No saved run {id}.": "没有保存的运行 {id}。",
    "{id}  {model}  {done}/{cases} case(s)  {caught}/{planted} caught  ${cost}": (
        "{id}  {model}  {done}/{cases} 个案例  发现 {caught}/{planted}  ${cost}"
    ),
    "Run {id} on {model}: {done} of {cases} case(s), ${cost}.": (
        "运行 {id}，模型 {model}：完成 {cases} 个案例中的 {done} 个，花费 ${cost}。"
    ),
    "Caught {caught}; partly named {partly} more (look at those); questions about things "
    "that are fine: {decoys} of {total}.": (
        "发现 {caught}；另有 {partly} 个部分点到（值得看一看）；"
        "对本来没问题之处的提问：{total} 处中有 {decoys} 处。"
    ),
    "No check written for it": "没有为它写检查",
    "Reviews that did not finish: {cases}": "没有完成的评审：{cases}",
    "{caught} of {planted} caught, {questions} question(s), ${cost}": (
        "{planted} 个中发现 {caught} 个，{questions} 个问题，${cost}"
    ),
    "Topics skipped because the model has not passed their exam: {topics}": (
        "因模型尚未通过考试而跳过的主题：{topics}"
    ),
    "Questioned something that is fine: {what}": "对本来没问题之处提了问：{what}",
    "Other questions asked:": "提出的其他问题：",
    # publish / doc
    "No signing key in your keychain: make one with `questionme exams publish`.": (
        "钥匙串里没有签名密钥：请用 `questionme exams publish` 生成一个。"
    ),
    "Run {id} cannot be published: {why}.": "运行 {id} 不能发布：{why}。",
    "Wrote {path}. To ship it, add it to src/questionme/planted/published/ and update the "
    "pages with `questionme planted doc --write docs`.": (
        "已写入 {path}。要随 QuestionMe 发布，把它放进 src/questionme/planted/published/，"
        "再用 `questionme planted doc --write docs` 更新页面。"
    ),
    "Wrote {path}.": "已写入 {path}。",
    "runs on provider {name} are never published": "在提供方 {name} 上的运行从不发布",
    "runs on a local server are never published": "在本地服务器上的运行从不发布",
    "it ran on an earlier version of the cases": "它是在较早版本的案例上运行的",
    "{count} of its cases did not run": "其中 {count} 个案例没有运行",
    "{count} of its cases failed with an error (run them again with --resume)": (
        "其中 {count} 个案例因出错而中断（用 --resume 重新运行）"
    ),
    "some packs or checks were switched off": "有些知识包或检查被关闭了",
    "learning-report overrides were in force": "当时有学习报告的覆盖设置在生效",
    "more than one model version answered": "回答来自不止一个模型版本",
    "a question shows a folder path from this computer": "有问题显示了这台电脑上的文件夹路径",
    "the file is not a published planted-problems run": "这个文件不是已发布的埋入问题运行",
    "the file is not signed by a trusted key": "这个文件不是由受信任的密钥签名的",
    "the file's signature is not valid": "这个文件的签名无效",
    "the file's signature does not check": "这个文件的签名校验不通过",
    "the file's run does not load: {error}": "这个文件里的运行无法加载：{error}",
    "the file's scores do not match its questions": "这个文件的得分与其中的问题不符",
    "the file has no scores this version can read": "这个文件没有本版本能读取的得分",
    # Scorecard and catalogue pages (questionme.planted.publish, questionme.planted.docs)
    "# Planted-problems scorecard": "# 埋入问题成绩单",
    "No runs have been published yet. When they are, this page shows how many planted "
    "problems each model's reviews named without being told.": (
        "还没有发布任何运行。发布之后，本页会显示每个模型的评审在没有任何提示的情况下"
        "点出了多少个埋入的问题。"
    ),
    "Each run reviewed the cases blind: a small project with problems hidden in it, read "
    "through the files connector alone, with nothing hinting at what was planted. A problem "
    "counts as caught when a question shown named it (matched automatically and strictly; "
    "see docs/planted.md).": (
        "每次运行都对案例进行盲评：每个案例是一个藏有问题的小项目，只通过文件连接器读取，"
        "没有任何地方暗示埋了什么。只有当展示的问题点出了某个问题时，才算发现"
        "（自动且严格匹配；见 docs/planted.md）。"
    ),
    "Cases": "案例数",
    "Caught": "发现",
    "Fine things questioned": "对没问题之处的提问",
    "QuestionMe": "QuestionMe 版本",
    "{count} (sample)": "{count}（抽样）",
    " (earlier cases)": "（较早的案例）",
    "## By topic group": "## 按主题组",
    "Topic group": "主题组",
    "Generated from the shipped runs by `{command}`. Do not edit by hand.": (
        "由 `{command}` 根据随附的运行生成。请勿手动编辑。"
    ),
    "# Planted-problems catalogue": "# 埋入问题目录",
    "Generated from the cases by `{command}`. Do not edit by hand.": (
        "由 `{command}` 根据案例生成。请勿手动编辑。"
    ),
    "{cases} case(s) with {problems} planted problem(s), and {controls} control case(s) "
    "with nothing planted. Each case is a small project; a review reads it blind, with "
    "nothing in it hinting at what was planted. What the suite is and how to run it: "
    "[planted.md](planted.md).": (
        "{cases} 个案例，共埋入 {problems} 个问题；另有 {controls} 个什么都没埋的对照案例。"
        "每个案例是一个小项目；评审对它进行盲评，里面没有任何地方暗示埋了什么。"
        "这套测试是什么、怎么运行：[planted.zh-CN.md](planted.zh-CN.md)。"
    ),
    "a repository": "代码仓库",
    "documents": "文档",
    "Reviewed as {kind} in a folder named `{folder}`, as of {as_of}.": (
        "作为{kind}评审，文件夹名为 `{folder}`，日期为 {as_of}。"
    ),
    "({id}; topic: {topic}; check: {check})": "（{id}；主题：{topic}；检查：{check}）",
    "Sources:": "参考来源：",
}
