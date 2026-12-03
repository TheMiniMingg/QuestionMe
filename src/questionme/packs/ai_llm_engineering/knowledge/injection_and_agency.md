# Prompt injection and excessive agency

Paraphrased notes. Each bullet cites its source.

- Instructions hidden in content the model reads (a web page, a filing, an email, a code comment) can take over its behaviour; this indirect prompt injection works without the user typing anything. [@greshake-et-al-2023]
- Simple hand-written attacks such as 'ignore previous instructions' can redirect a model's goal or make it leak its prompt. [@perez-ribeiro-2022]
- Prompt injection is the top risk for LLM applications; the damage depends on what the model can do, so tools and permissions should be the minimum the task needs (excessive agency). [@owasp-llm-top10-2025]
- Loops that call a model repeatedly need limits on iterations, tokens and spend; unbounded consumption is a listed risk in its own right. [@owasp-llm-top10-2025]
