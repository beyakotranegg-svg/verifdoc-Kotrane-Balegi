## Génération (bibliothèque : simpy)

| config | n | citations valides | symboles existants | nb symboles | refus justes | faux refus | exactitude (humaine) | latence méd. (s) | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| rag_symbole_dense_5 | 40 | 1.000 | 1.000 | 11 | 0.500 | 0.382 | 0.600 (20 jugées) | 11.167 | 16.664 |
| sans_rag | 40 | n.d. | 0.500 | 20 | 0.000 | 0.029 | 0.150 (20 jugées) | 4.768 | 6.545 |

## Symboles inventés (API qui n'existe pas)

| config | qid | symbole |
|---|---|---|
| sans_rag | Q02 | simpy.exceptions.TimeoutError |
| sans_rag | Q07 | simpy.util.sleep |
| sans_rag | Q16 | simpy.exceptions.CapacityError |
| sans_rag | Q19 | simpy.Container.amount |
| sans_rag | Q20 | simpy.Resource.get_usage |
| sans_rag | Q24 | simpy.process.process.is_alive |
| sans_rag | Q25 | simpy.exceptions.TimeoutError |
| sans_rag | Q26 | simpy.Container.create |
| sans_rag | Q26 | simpy.exceptions.ContainerError |
| sans_rag | Q28 | simpy.exceptions.TimeoutError |
