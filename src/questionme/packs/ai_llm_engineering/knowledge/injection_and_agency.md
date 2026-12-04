# Prompt injection and excessive agency

Paraphrased notes. Each bullet cites its source.

- Instructions hidden in content the model reads (a web page, a filing, an email, a code comment) can take over its behaviour; this indirect prompt injection works without the user typing anything. [@greshake-et-al-2023] [@owasp-llm-top10-2026]
- Simple hand-written attacks such as 'ignore previous instructions' can redirect a model's goal or make it leak its prompt. [@perez-ribeiro-2022] [@liu-et-al-2024-prompt-injection]
- OWASP ranks prompt injection first among LLM application risks (LLM01:2026); the damage depends on what the model can do, so tools and permissions should be the minimum the task needs (excessive agency, LLM03:2026), and a model reading outside content should not hold privileged tools. [@owasp-llm-top10-2026] [@ncsc-2025-prompt-injection]
- Loops that call a model repeatedly need limits on steps, tokens, time and spend; unbounded consumption is a listed risk in its own right (LLM06:2026), and agent frameworks stop a run that exceeds its turn limit. [@owasp-llm-top10-2026] [@openai-agents-running-agents]
