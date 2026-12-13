## Perplexité par modèle et catégorie de texte (log naturel)

| modèle | catégorie | tokens | NLL moy. (nats/token) | perplexité |
|---|---|---|---|---|
| HuggingFaceTB/SmolLM2-135M | code | 6284 | 1.981 | 7.253 |
| HuggingFaceTB/SmolLM2-135M | docstrings | 5780 | 2.162 | 8.685 |
| HuggingFaceTB/SmolLM2-135M | francais | 5852 | 2.483 | 11.982 |

## Le modèle préfère-t-il le vrai nom d'API au nom inventé ?

| modèle | paires | taux vrai > inventé |
|---|---|---|
| HuggingFaceTB/SmolLM2-135M | 20 | 0.800 |
