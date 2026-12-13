# Déclaration d'usage de l'IA

Une déclaration complète n'est jamais pénalisée. Une déclaration absente ou inexacte l'est.

| Outil (nom, version) | Pour quoi faire | Fichiers ou parties concernés | Ce que nous avons vérifié, corrigé ou rejeté |
|---|---|---|---|
| ChatGPT | texte français pédagogique pour la catégorie « français » de la perplexité | data/ppl/simulation_fr.txt | texte hors jeu de questions, signalé dans data/SOURCES.md |
| IA (non précisée par Beya, à compléter) | proposition de 4 tâches de code et de 20 paires vrai/inventé | data/taches.jsonl (T11, T12, T14, T15), data/paires_vrai_faux.jsonl | tests exécutés sur les solutions (15/15) ; paires contrôlées par introspection dans scripts/vrai_faux.py |
| Assistant IA, utilisé par Mariem BALEGI le 2026-12-12 | génération des données LoRA | scripts/generer_lora.py, data/lora/ | faits tirés du corpus et d'`inspect`, absence des noms inventés vérifiée par `getattr`, 18 codes exécutés avec sortie comparée |
| Assistant IA, le 2026-12-12 | double contrôle de la relecture des 30 exemples LoRA de test (relus par les membres, `relu_par: B`) | data/lora/test.jsonl | contrôles automatiques (symboles existants, code exécuté) ; 1 imprécision notée (`Store.put`) |
| Assistant IA, le 2026-12-12 | double contrôle de T11 et T12 (vérifiées par le membre B) et proposition d'un test pour T11 | data/taches.jsonl | test ajouté `choisir([5], [(1, 2), (2, 6)]) == [(2, 6)]`, exécuté avec succès |
| Assistant IA, le 2026-12-12 | tableaux chiffrés et texte ajoutés | resultats/tokenisation.md, data/SOURCES.md | chiffres recopiés de resultats/tokenisation.jsonl |

## Questions et tâches proposées par une IA
Nombre de questions `origine: ia_relue` : 10 / 40 (25 %, à la limite) : Q01, Q02, Q33, Q34, Q35 (prises en charge par A, vérifiées par B) et Q36 à Q40 (prises en charge par B, vérifiées par A). Comment elles ont été relues : à compléter par l'autrice des questions.

Tâches proposées par une IA : 4 / 15 (T11, T12, T14, T15, `origine: ia_relue`). Prises en charge par A, les quatre ont été vérifiées par le membre B.

## Rédaction du rapport
Quelles parties ont été reformulées par une IA ? (les analyses, hypothèses et recommandations doivent venir de vous)

## Un exemple où l'IA s'est trompée
Décrivez précisément un cas où une IA vous a proposé quelque chose de faux (API inventée, chiffre faux, mauvais
raisonnement) et comment vous l'avez détecté. C'est exactement le problème que votre projet mesure.

**Cas du 2026-12-12 (assistant IA, génération des données LoRA).** Dans un exemple de code sur `Resource.count`, l'IA a cité le symbole `simpy.Resource.queue` comme symbole existant. Le code s'exécutait (car `queue` est un attribut créé dans `__init__`, donc présent sur l'instance), mais `simpy.Resource.queue` ne se résout pas sur la classe : la vérification `symbole_existe` d'`evaluer.py`, appelée par le script avant d'écrire les données, a arrêté la génération (« symbole inexistant cité : simpy.Resource.queue »). Le symbole a été remplacé par `simpy.Resource.request`. C'est le même type d'erreur que celui que le projet mesure : un nom plausible, presque juste, qui n'est pas une API documentée de la classe.

