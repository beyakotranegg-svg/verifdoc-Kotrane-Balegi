# Lot 4 — Recherche, génération et relecture

## Reproduire les mesures

Depuis la racine du dépôt avec le venv activé, lancer les commandes suivantes. Les résultats déjà enregistrés suffisent pour la courbe et les tableaux.

```powershell
python -m scripts.mesures_recherche
python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl
python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib simpy
```

Pour générer les réponses avec Ollama et qwen3:1.7b, lancer `python -m scripts.generation`. Le script reprend les lignes manquantes. Pour une nouvelle expérience complète, conserver séparément le fichier generation.jsonl et sa grille de relecture avant de relancer. Le script contrôle l’empreinte des entrées déjà traitées.

## Nombre de passages retenus

![Rappel selon le nombre de passages](../figures/lot4_rappel.png)

Le nombre k de passages influe sur la quantité de contexte envoyée au modèle. On conserve les classements du lot 4.2 et on fait varier le seuil de 1 à 10. Les lignes de recherche_par_type.jsonl contiennent les dix rappels dans cet ordre, le rappel@1, le rappel@5 et le MRR tronqué à dix. Les questions sans preuve sont exclues des dénominateurs.

Avec la recherche dense par symbole, une preuve est présente pour 14/34 questions au premier rang, 25/34 à cinq passages et 30/34 à huit, neuf et dix passages. La courbe mesure la disponibilité d’au moins une preuve selon le correcteur. L’effet de k sur la génération reste à mesurer.

## Comparaison des réponses

Chaque question est posée seule puis avec les cinq extraits de symbole_dense, en alternant l’ordre des conditions. Le modèle reçoit le texte de la question, jamais la référence. La condition documentée impose dans le prompt de citer les passages et de refuser si les preuves manquent. La comparaison porte donc sur deux protocoles complets. Les réponses et les refus déclarés par le modèle restent tels quels. L’API locale fonctionne sur CPU, avec température 0, graine 42, contexte 4096 et réflexion désactivée.

La latence mesure le temps de l’appel local après préchargement, sans recherche préalable. En cas de sortie invalide, le script réessaie au plus deux fois avec température 0,4 et une réponse bornée à 170 caractères. Seule Q05 documentée a nécessité une reprise dans la série finale. Sa durée inclut la reprise dans cette série, hors tentatives de mise au point précédentes. Les neuf premières lignes, toutes obtenues au premier essai, précèdent l’ajout du champ tentatives.

| Mesure | Sans RAG | RAG |
|---|---:|---:|
| Symboles détectés et existants | 10/20 | 11/11 |
| Refus sur les questions sans preuve | 0/6 | 3/6 |
| Refus sur les questions avec preuve | 1/34 | 13/34 |
| Réponses avec citation numérique | 0/40 | 2/40 |
| Latence médiane (s) | 4,768 | 11,167 |
| 95e centile (s) | 6,545 | 16,664 |

Seules Q19 et Q21 documentées citent un passage. Les deux identifiants existent dans les extraits fournis. Sur les 24 réponses documentées sans refus, 22 omettent une citation. La colonne « citations valides » de `evaluer.py` (1.000 pour `rag_symbole_dense_5` dans resultats/tableaux/lot4_generation.md) ne porte que sur ces 2 réponses qui citent : elle dit que les 2 citations présentes sont valides, pas que les réponses citent leurs sources (2/40 seulement). La consigne de citation obligatoire reste donc insuffisamment suivie. L’évaluateur vérifie les identifiants et les symboles détectés, sans établir l’exactitude du contenu.

## Variante non retenue : sources structurées

resultats/generation_citations.jsonl (configuration `rag_sources_structurees`, `python -m scripts.citations`) est un essai complémentaire. Il reprend les mêmes 40 questions et les mêmes cinq extraits que `rag_symbole_dense_5`, mais impose une sortie JSON `{"sources": [...], "reponse": "..."}` dont les numéros sont contraints par le schéma ; le script ajoute ensuite les citations `[i]` au texte. Une liste `sources` vide vaut refus.

```powershell
python evaluer.py generation data/questions.jsonl resultats/generation_citations.jsonl --bib simpy
```

Les 40 réponses citent au moins un passage, mais cela vient du schéma, pas du modèle : il n'a jamais renvoyé de liste vide. Résultat, 0 refus sur 40, donc 0/6 refus justes sur les questions `inexistant` (contre 3/6 pour `rag_symbole_dense_5`). Une citation forcée ne garantit pas que le passage soutient la réponse. Ces réponses n'ont pas été relues à la main (exactitude « non jugé »). La variante n'est donc pas retenue et n'entre dans aucun chiffre du tableau ci-dessus.

## Relecture humaine

Après vérification humaine des notes proposées par Codex, le RAG obtient 12 réponses correctes sur 20 (60 %), contre 3 sur 20 sans RAG (15 %). L’écart de 45 points concerne les 20 questions sélectionnées. Les commentaires marqués `[IA]` conservent la trace de cette assistance.

La commande `python -m scripts.relecture` crée relecture.csv si le fichier est absent. Le tirage fixé par la graine 42 retient les mêmes 20 questions pour les deux configurations, réparties entre six types. Les 40 réponses sont mélangées. Le champ refus indique la décision du modèle.

Remplir la colonne exacte avec 1 pour une réponse correcte ou 0 pour une réponse incorrecte, après comparaison avec la référence et la documentation. Conserver les lignes et les autres champs. Un commentaire est facultatif. Enregistrer en CSV UTF-8 séparé par des points-virgules. Exécuter ensuite les deux commandes suivantes.

```powershell
python -m scripts.relecture --importer
python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib simpy
```
