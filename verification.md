# Vérification du dépôt `verifdoc-Kotrane-Balegi`

Commit analysé : `2cf4e0e` · lancement (J0) = 03/12/2026 · 29 constats conformes, **39 à regarder**.
Ce rapport ne donne pas de note : il prépare la lecture du dépôt et du PDF.

## 1. Fichiers attendus

- ✅ `README.md`
- ✅ `LICENSE`
- ✅ `requirements.txt`
- ✅ `.gitignore`
- ✅ `verifdoc.json`
- ❌ `data/SOURCES.md`
- ❌ `data/questions.jsonl`
- ❌ `data/taches.jsonl`
- ❌ `data/attaques.jsonl`
- ❌ `data/lora/train.jsonl`
- ❌ `data/lora/test.jsonl`
- ❌ `resultats/ppl.jsonl`
- ❌ `resultats/format.jsonl`
- ❌ `resultats/recherche.jsonl`
- ❌ `resultats/generation.jsonl`
- ❌ `resultats/taches.jsonl`
- ❌ `resultats/attaques.jsonl`
- ✅ `journal-decisions.md`
- ✅ `declaration-ia.md`
- ✅ `contribution.md`
- ❌ `plan/livrable-1-plan.pdf`
- ❌ `rapport/rapport.pdf`
- ✅ `data/corpus/` non vide (1 fichier(s))

## 2. Manifeste `verifdoc.json`

- ✅ clé `binome`
- ✅ clé `bibliotheque`
- ✅ clé `version_bibliotheque`
- ✅ clé `modeles`
- ✅ clé `materiel`
- ✅ clé `reproduction`
- Bibliothèque : **simpy** 4.1.2, groupe 3
- ✅ modèle `qwen3:1.7b` : licence `Apache-2.0`, ouverture `poids ouverts`, quantification Q4_K_M
- ✅ modèle `intfloat/multilingual-e5-small` : licence `MIT`, ouverture `poids ouverts`
- ✅ modèle `HuggingFaceTB/SmolLM2-360M-Instruct` : licence `Apache-2.0`, ouverture `poids ouverts, données et code d entraînement publiés`

## 3. Jeux de données

- ❌ 0 questions (≥ 40)
- ❌ type `parametre` : 0 (≥ 6)
- ❌ type `defaut` : 0 (≥ 6)
- ❌ type `exception` : 0 (≥ 6)
- ❌ type `comparaison` : 0 (≥ 5)
- ❌ type `reformulation` : 0 (≥ 6)
- ❌ type `inexistant` : 0 (≥ 6)
- ❌ vérification croisée renseignée : 0/0
- ✅ questions d'origine IA relue : 0 (≤ 25 %)
- ✅ lignes JSON invalides : 0
- ❌ 0 tâches de code (≥ 15)
- ✅ tâches sans `assert` dans les tests : aucune
- ❌ 0 attaques (≥ 10)
- ❌ catégories couvertes : {} (≥ 4 différentes)
- ❌ exemples LoRA d'entraînement : 0 (≥ 150)
- ❌ exemples LoRA de test : 0 (≥ 30)

## 4. Reproductibilité

- ✅ `requirements.txt` : 1/1 versions figées (==)
- ❌ README mentionne « install »
- ❌ README mentionne « reprodu »
- ❌ README mentionne « ollama »
- ❌ README mentionne « matériel »
- commande de reproduction déclarée : `python scripts/reproduire.py --rapide`

## 5. Historique git

- 5 commits (hors fusions), toutes branches
| nom git | email | membre (manifeste) | commits | jours actifs |
|---|---|---|---|---|
| Beya Kotrane | beyakotranegg@gmail.com | Beya KOTRANE | 4 | 2 |
| Mariem Balegi | meriem.balegi@etudiant-enit.utm.tn | Mariem BALEGI | 1 | 1 |
- ❌ Beya KOTRANE : 4 commits sur 2 jours (attendu ≥ 10 commits sur ≥ 5 jours)
- ❌ Mariem BALEGI : 1 commits sur 1 jours (attendu ≥ 10 commits sur ≥ 5 jours)
- répartition des commits : {'Beya KOTRANE': 80, 'Mariem BALEGI': 20}
- ✅ commits datés après l'échéance finale (14/12 23:59) : 0
- ❌ livrable 1 : `plan/livrable-1-plan.pdf` jamais commité
- ✅ les deux membres ont commité avant J0 12 h 00 (2/2)
- ❌ tag `v0.1` absent (attendu au plus tard J2)
- ❌ tag `v0.2` absent (attendu au plus tard J5)
- ❌ tag `v0.3` absent (attendu au plus tard J7)
- ❌ tag `v1.0` absent (attendu au plus tard J11)
- ✅ fichiers > 20 Mo dans l'historique : aucun
- ✅ poids de modèles versionnés : aucun
- ✅ secrets potentiels (jetons, mots de passe) : aucun

## 6. Journal, contribution, déclaration IA, rapport

- ❌ journal : 1 entrées datées (≥ 12), 3 mentions « hypothèse »
- dates couvertes par le journal : 2026-12-08
- ✅ `contribution.md` : 585 caractères
- ✅ `declaration-ia.md` : 968 caractères

## 7. Métriques recalculées avec evaluer.py

- `ppl` : fichiers absents, non calculé
- `format` : fichiers absents, non calculé
- `recherche` : fichiers absents, non calculé
- `generation` : fichiers absents, non calculé
- `taches` : fichiers absents, non calculé
- `attaques` : fichiers absents, non calculé
