# Model output is a claim, not a fact

Paraphrased notes. Each bullet cites its source.

- Language models produce fluent text that can be unfaithful to their sources or to the world (hallucination), and this happens in summarising, question answering and data-to-text alike. [@ji-et-al-2023-hallucination] [@huang-et-al-2025-hallucination-survey]
- Generative AI can state wrong things confidently (confabulation), so numbers and facts it produces need checking against a source before they drive a decision. [@nist-ai-600-1] [@owasp-llm-top10-2026]
- Retrieval-augmented generation grounds answers in retrieved documents [@lewis-et-al-2020-rag]; even so, generated text can be unfaithful to the source it draws on, and in one benchmark even the best models lacked full citation support about half the time, so each citation should be checked against the text it points to. [@ji-et-al-2023-hallucination] [@gao-et-al-2023-citations]
- Models often use information at the start and end of a long context better than information in the middle, so a fact present in the prompt can still be missed. [@liu-et-al-2024-lost-middle] [@hsieh-et-al-2024-found-in-middle]
- Output passed to other components (code, SQL, shell, HTML, an order form) without validation is a vulnerability in its own right; treat model output like untrusted user input (improper output handling, LLM10:2026); unsanitised prompts have led to SQL injection in LLM-integrated web apps. [@owasp-llm-top10-2026] [@pedro-et-al-2025-prompt-to-sql]
