# Lot 4.2 — Recherche documentaire SimPy

Depuis la racine du dépôt, activer le venv puis exécuter les commandes suivantes.

```powershell
python -m scripts.decoupage
python -m scripts.recherche
python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl
```

Le premier lancement télécharge les fichiers publics des modèles dans le cache Hugging Face. Les versions des dépendances sont dans requirements.txt. Pour rejouer hors connexion, définir HF_HUB_OFFLINE=1 après la mise en cache.

## Index et protocole

Les 100 symboles du lot 4.1 sont complétés en mémoire par 48 sections et exemples de simpy_guide.jsonl, découpés avec les mêmes paramètres. L’index par symbole ou section contient 240 passages et celui par fenêtres en contient 762. Chaque section du guide garde son identifiant guide/. Les preuves de référence visent uniquement les symboles de l’API. Un guide pertinent qui n’a pas le symbole attendu ne rapporte donc aucun point.

- BM25 utilise des mots alphanumériques sans distinction de casse, sans traduction ni suppression des mots courants. Chaque terme de requête est compté une fois. Les paramètres sont k1 = 1,5 et b = 0,75. Les scores nuls sont exclus.
- La recherche dense utilise intfloat/multilingual-e5-small à la révision 614241f622f53c4eeff9890bdc4f31cfecc418b3. Les préfixes sont `query: ` et `passage: `. Les représentations sont moyennées hors remplissage puis normalisées en norme L2. Leur produit scalaire donne le cosinus.
- RRF additionne 1/(60 + rang) sur les deux classements avant sélection, avec des rangs commençant à 1. Un passage absent du classement lexical ne reçoit que la contribution dense.

Seul le texte de la question est transmis aux trois moteurs. Le fichier recherche.jsonl contient jusqu’à dix passages par requête. Le MRR est donc tronqué à dix. Les 40 questions sont traitées, dont 34 avec preuves évaluées et six réservées à la mesure des refus. Pour les questions à preuves multiples, une seule correspondance suffit au correcteur.

## Résultats de l’évaluateur

| Découpage | Recherche | Rappel@1 | Rappel@5 | MRR@10 |
|---|---|---:|---:|---:|
| Symbole | BM25 | 0,382 | 0,559 | 0,443 |
| Symbole | Dense | 0,412 | 0,735 | 0,529 |
| Symbole | RRF | 0,353 | 0,588 | 0,461 |
| Fenêtre | BM25 | 0,265 | 0,441 | 0,346 |
| Fenêtre | Dense | 0,412 | 0,529 | 0,468 |
| Fenêtre | RRF | 0,294 | 0,500 | 0,377 |

La recherche dense par symbole retrouve au moins une preuve parmi les cinq premiers passages pour 25 questions sur 34, dont 5 reformulations sur 8. Sur les questions de paramètres, BM25 et RRF par symbole retrouvent chacun 5 cas sur 7 contre 4 pour la recherche dense par symbole. Ces taux mesurent la recherche uniquement.
