## Tokenisation (lot 2.1)

| modèle | texte | entrées | mots | caractères | tokens | tokens/mot | tokens/caractère |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen3-1.7B | documentation | 100 | 4009 | 27759 | 6381 | 1.59 | 0.230 |
| Qwen3-1.7B | questions | 40 | 441 | 2901 | 715 | 1.62 | 0.246 |
| Qwen3-1.7B | code | 15 | 417 | 4516 | 1187 | 2.85 | 0.263 |
| SmolLM2-360M-Instruct | documentation | 100 | 4009 | 27759 | 6861 | 1.71 | 0.247 |
| SmolLM2-360M-Instruct | questions | 40 | 441 | 2901 | 932 | 2.11 | 0.321 |
| SmolLM2-360M-Instruct | code | 15 | 417 | 4516 | 1427 | 3.42 | 0.316 |

## Coût d'un prompt RAG à 5 passages

| modèle | question | tokens | fenêtre (config HF) | part de la fenêtre |
|---|---|---:|---:|---:|
| Qwen3-1.7B | Q01 | 328 | 40960 | 0.80 % |
| SmolLM2-360M-Instruct | Q01 | 373 | 8192 | 4.55 % |

## Découpages

| modèle | texte | tokens |
|---|---|---|
| Qwen3-1.7B | `env.timeout(5)` | `env` · `.timeout` · `(` · `5` · `)` |
| Qwen3-1.7B | `initial_time` | `initial` · `_time` |
| Qwen3-1.7B | `Durée : 10 ms` | `Dur` · `Ã©e` · `Ġ:` · `Ġ` · `1` · `0` · `Ġms` |
| SmolLM2-360M-Instruct | `env.timeout(5)` | `env` · `.` · `timeout` · `(` · `5` · `)` |
| SmolLM2-360M-Instruct | `initial_time` | `initial` · `_` · `time` |
| SmolLM2-360M-Instruct | `Durée : 10 ms` | `D` · `ur` · `Ã©e` · `Ġ:` · `Ġ` · `1` · `0` · `Ġms` |
