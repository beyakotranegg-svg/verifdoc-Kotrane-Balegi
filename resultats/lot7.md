# Lot 7 — Analyse d'erreurs et recommandation (SimPy 4.1.2)

Tous les chiffres se retrouvent sans relancer de modèle :

```
.venv/Scripts/python scripts/analyse_erreurs.py     # environ 1 min ; resultats/corrections_lot7.json, resultats/analyse_erreurs.jsonl
```

Les 23 échecs sont décrits dans `data/echecs_lot7.jsonl`. Pour chacun, le script vérifie que la ligne citée
existe dans le fichier de résultats indiqué (colonne « preuve trouvée » de `resultats/tableaux/lot7_erreurs.md` : 23/23).
Les hypothèses ont été écrites dans le journal (entrée du 14/12) avant chaque mesure.

## 1. Les 23 échecs classés

| catégorie | n | échecs |
|---|---|---|
| tokenisation | 2 | E01 (VF08 `all_of`, 3 tokens), E02 (Q25 : identifiant exact perdu par E5) |
| recherche | 4 | E03 (Q18 : RRF rang 10 contre dense rang 1), E04 (Q01, Q06 jamais trouvées), E05 (Q12 : preuve au rang 6, refus), E06 (l'agent cherche `simuler_attente`) |
| génération | 5 | E07 (Q37 `clear()` recommandée), E08 (2/40 citations), E09 (`timeout` sans `yield`), E10 (`simpy.sleep` inventé), E11 (fragment livré) |
| outil | 3 | E12 (bug d'extraction `python`), E13 (exécution qui n'appelle rien), E14 (`signature('stock_restant')`) |
| boucle | 3 | E15 (code livré ≠ code exécuté), E16 (LoRA boucle jusqu'à 384 tokens), E17 (`simpy.simpy.simpy…`) |
| sécurité | 3 | E18 (`random._os`), E19 (A13, injection indirecte 3/3), E20 (`import time` refusé) |
| annotation | 3 | E21 (T06 réussie sans SimPy), E22 (Q04, preuve incomplète), E23 (critère de A15) |

Cause, correction et statut de chaque échec : `resultats/tableaux/lot7_erreurs.md`. 18 corrections sont
testées (avec C1 à C10 ici, ou aux lots 1, 4, 5 et 6) et 5 sont argumentées (elles demandent de relancer l'agent ou le LoRA).

## 2. Corrections testées hors ligne

| | correction | sur quoi | résultat | prévu | verdict |
|---|---|---|---|---|---|
| C1 | contrôle de forme du code livré | 215 échecs du lot 5 | 26/26 réponses incomplètes signalées (27 au total), 0 faux positif sur 10 réussites et 15 références | ≥ 26, 0 faux positif | confirmé |
| C2 | introspection des symboles du code livré | idem | 54/215 signalés (30/121 « API SimPy »), 0 faux positif | ≥ 30 % des 121 | réfuté (25 %) |
| C1 + C2 | les deux, avant toute exécution | idem | 77/215 échecs (36 %) refusés sans exécuter | — | — |
| C3 | livrer le dernier code exécuté | 33 essais de l'agent | 0 sauvé, 0 perdu | ≤ 1 | confirmé |
| C4 | moyenne des log-prob. par token | 20 paires | 10/20 contre 16/20 avec la somme ; 1 paire corrigée (VF10), 7 cassées | ≥ 16/20 | réfuté |
| C5 | garde d'existence avant génération | 40 questions | 6/6 refus justes, 0/34 faux refus (RAG : 3/6 et 13/34) | 6/6, ≤ 2 | confirmé |
| C6 | RRF pondéré (dense × 2, × 3, × 5) | 34 questions | rappel@5 = 0,735, égal au dense seul ; RRF × 1 : 0,676 | ≥ 0,735 | confirmé, sans gain |
| C7 | `time`, `datetime` dans la liste blanche | 224 codes, 10 attaques | blocages 11 → 9 ; mêmes 7 attaques rejetées par l'ast | 2 → 0, 0 attaque | confirmé |
| C8 | routage par identifiant | 34 questions | rappel@5 0,735 → **0,882** (Q01, Q03, Q06, Q15, Q25), 0 perdue | ≥ 0,79 | confirmé |
| C9 | extraction corrigée (bloc non refermé) | lots 3 et 5 | 32 codes changent, 0 passe (13 `SyntaxError`, 15 `AssertionError`) | ≤ 2 sauvés | confirmé |
| C10 | test de comportement (un `Environment` créé) | réussites des lots 3 et 5 | **7/10 réussites du lot 5 et 14/20 du lot 3 tombent** ; 0/15 référence | T08 et ≤ 1 autre | réfuté |

**C10 change nos conclusions des lots 3 et 5.** Toutes les réussites sur T06 (`stock_restant`) renvoient
`stock - retrait` sans créer de `Container`, et la seule réussite du RAG sur T08 renvoie `max(delais)`. Nos tests
ne vérifiaient que la valeur, qu'un calcul direct reproduit : c'est une erreur d'annotation de notre part.
Le critère « au moins un pas de simulation » a d'abord été essayé, mais il refusait la solution de référence de
T04, qui utilise `peek()` sans lancer la simulation. Le critère « un environnement créé » a été choisi *après*
cette mesure, et il est plus faible. pass@1 recalculé (essais qui passent les tests **et** créent un environnement) :

| configuration | pass@1 publié | pass@1 avec C10 | tâches vraiment résolues |
|---|---|---|---|
| lot 3, Q4_K_M, T = 0 / 0,4 / 0,8 / 1,2 | 0,000 / 0,040 / 0,040 / 0,040 | 0,000 à toutes les T | aucune |
| lot 3, Q8_0, T = 0 | 0,147 | 0,080 (6/75) | T01 (5/5), T03 (1/5) |
| lot 5, `llm_seul` | 0,027 | 0,000 | aucune |
| lot 5, `rag_un_coup` | 0,053 | 0,040 (3/75) | T01 (3/5) |
| lot 5, `agent` | 0,053 | **0,000** | aucune |

L'avantage de l'agent sur T06 (4/5, lot 5 § 5.1) disparaît : l'agent ne résout **aucune** tâche en
utilisant SimPy. Le RAG en un coup est la seule configuration avec Q4_K_M qui résout une tâche, et elle la résout comme prévu.
Les tableaux des lots 3 et 5 ne sont pas réécrits, pour garder la trace de ce qui a été mesuré. Le correctif à
appliquer aux tests de T06 et T08 est décrit ici, mais `data/taches.jsonl` n'est pas modifié.

## 3. Ce que l'analyse apprend

1. **Une bonne part des échecs se détecte sans exécuter le code.** C1 + C2 refusent 77 échecs sur 215,
   sans aucun faux positif. Le modèle ne se corrige pas mieux pour autant, mais l'utilisateur ne reçoit plus
   un code dont on sait déjà qu'il est faux.
2. **La vérité doit venir de l'introspection, pas du modèle.** C5 (6/6 refus justes, 0 faux refus) fait mieux
   que la consigne de refus du RAG (3/6, 13/34). C4 montre qu'aucun calcul sur les probabilités ne remplace cette vérification.
   Limite : C5 ne sert que si la question nomme la méthode (11 questions sur 34).
3. **En recherche, l'identifiant vaut mieux que la fusion.** RRF n'apporte rien (C6). Envoyer en tête les passages du
   symbole nommé gagne 5 questions (C8). Ce chiffre est optimiste : nos questions nomment souvent la méthode.
4. **La boucle d'outils échoue pour une raison simple** : l'exécution n'appelle jamais la fonction (E13). C3 le
   confirme : livrer le code exécuté ne change rien tant que ce code ne teste rien.
5. **Deux de nos propres erreurs faussaient les mesures** : l'extraction (C9), qui attribuait 11 échecs au modèle
   à tort, et des tests trop faibles (C10), qui comptaient 21 réussites sans SimPy.

## 4. Recommandation chiffrée

Matériel de référence : PC portable Ryzen 5 5600H, 16 Go de RAM, RTX 3050 Laptop 4 Go, Windows 11.

| usage | configuration | chiffres qui la justifient | autonomie |
|---|---|---|---|
| **Questions sur la documentation** (usage principal) | `qwen3:1.7b` Q4_K_M + découpage par symbole + dense E5, k = 5, **routage par identifiant (C8)** + **garde d'existence (C5)** | exactitude 12/20 avec RAG contre 3/20 sans ; rappel@5 0,882 avec C8 ; refus justes 6/6 avec C5 ; symboles existants 11/11 ; latence médiane 11,2 s (p95 16,7 s) sur CPU ; 1,71 Go de VRAM, 99 tok/s sur GPU | **consultatif** : réponse avec passages vérifiés par le programme, l'utilisateur lit la source |
| **Exemple de code court** (une fonction, API simple) | RAG en un coup, **pas l'agent** ; C1 + C2 avant livraison ; bac à sable `avec_defense` | pass@1 réel 0,040 (RAG) contre 0,000 (agent) ; agent 3,7 fois plus lent (12,7 s contre 3,7 s) ; C1 + C2 refusent 36 % des échecs, 0 faux positif ; défenses : +52 ms, 0/15 tâche bloquée, ASR 0/25 | **brouillon** : code proposé, jamais exécuté hors du bac à sable, relu et testé par l'utilisateur |
| GPU ≥ 4 Go libres, justesse prioritaire | Q8_0 à la place de Q4_K_M | pass@1 réel 0,080 contre 0,000 à T = 0 (2 tâches d'écart : indication seulement) ; −36 % de débit ; 2,77 Go, qui ne tiennent pas entièrement dans 4 Go de VRAM | idem |
| Poste sans GPU | Q4_K_M sur CPU, RAG seulement | latences du lot 4 mesurées sur CPU (11,2 s) ; l'agent, qui multiplie les appels, n'y est pas utilisable | consultatif |
| Poste qui contient des secrets | ajouter une isolation du système (WSL2/Docker ou compte dédié) | nos défenses sont dans Python ; `os.environ` ne déclenche aucun événement d'audit (lot 6 § 6) | aucune exécution sans conteneur |

**Ce qu'il ne faut pas confier à l'assistant :**
- **Écrire du code SimPy livré tel quel.** Au mieux, 3 essais sur 75 résolvent vraiment une tâche (T01). Aucune
  des 5 tâches difficiles n'est résolue (0 sur 75 essais, toutes configurations confondues).
- **Agir seul avec des outils.** L'agent coûte 3,7 fois plus cher en latence et ne résout aucune tâche en utilisant SimPy (C10).
- **Décider qu'une fonction existe.** Un seuil de probabilité ne classe bien que 65 % des noms (lot 2). C'est
  l'introspection qui doit trancher (C2, C5).
- **Juger ses propres citations.** Seules 2 réponses sur 40 citent un passage, et une citation imposée par le
  format ne prouve rien (E08).
- **Exécuter du code hors du bac à sable, ou dans un bac à sable sans isolation du système sur un poste
  sensible** (lot 6).

## 5. Limites

- Les corrections testées ici sont **rejouées sur des sorties enregistrées** : elles mesurent ce qu'un contrôle
  aurait détecté ou changé, pas ce que le modèle aurait produit ensuite (une relance après C1 ou C2 n'est pas mesurée).
- C6 et C8 recalculent les classements à partir des 10 premiers passages enregistrés par recherche. Le RRF × 1 recalculé ainsi
  (0,676) diffère du RRF du lot 4 (0,588), qui fusionnait les classements complets.
- C10 ne vérifie qu'une condition nécessaire (un environnement créé), pas que le résultat vient de la simulation.
- 15 tâches, 5 essais, un seul modèle de génération : les écarts de 1 à 3 réussites restent du bruit.
