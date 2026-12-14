# Fiche de contribution

Chaque membre remplit SA partie, seul, et la signe (nom + date). Elle doit être cohérente avec l'historique git.

## Membre A : Beya KOTRANE
- Lots dont j'étais responsable : lot 1 (corpus SimPy, questions et tâches), lot 2 (tokenisation, perplexité et comparaison de méthodes réelles et inventées) et lot 4 (recherche documentaire et génération avec et sans RAG).
- Fichiers et fonctions que j'ai écrits (chemins) : `scripts/nettoyer_corpus.py`, `scripts/solutions_taches.py`, `scripts/verifier_taches.py`, `scripts/tokenisation.py`, `scripts/perplexite.py`, `scripts/vrai_faux.py`, `decouper()` dans `scripts/decoupage.py`, `fusion()` dans `scripts/recherche.py`, `scripts/generation.py` et `scripts/relecture.py`.
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : j’ai rédigé Q03 à Q17 et T01 à T04. J’ai relu les propositions de l’IA pour Q01, Q02, Q33 à Q35, T11, T12, T14 et T15. J’ai vérifié Q18 à Q32, Q36 à Q40, T05 à T10 et T13.
- Une décision du journal que j'ai portée, et pourquoi : j’ai retenu le découpage par symbole pour la recherche dense E5. Sur les 34 questions avec preuve, le rappel à 5 atteint 73,5 % avec ce découpage, contre 52,9 % avec les fenêtres de texte.
- Une chose que je referais autrement : je testerais la consigne de citation sur quelques questions avant de lancer toute la série, car 22 des 24 réponses du RAG sans refus ne citaient aucun passage.


## Membre B : Mariem BALEGI
- Lots dont j'étais responsable : lot 3 (décodage, quantification et adaptation LoRA), lot 5 (agent et bac à sable) et lot 6 (évaluation de la sécurité). J’ai aussi complété le corpus avec le guide et les exemples SimPy et préparé le script de reproduction des résultats.
- Fichiers et fonctions que j'ai écrits (chemins) : `scripts/completer_corpus.py`, `scripts/generer_lora.py`, `scripts/decodage.py`, `scripts/quantification.py`, `ajouter_lora()` dans `scripts/lora.py`, `agent()` dans `scripts/agent.py`, `executer_python()` dans `scripts/bac_a_sable.py`, `scripts/securite.py` et `scripts/reproduire.py`.
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : j’ai rédigé Q18 à Q32, T05 à T10 et T13. J’ai relu les propositions de l’IA pour Q36 à Q40. J’ai vérifié Q01 à Q17, Q33 à Q35, T01 à T04, T11, T12, T14 et T15.
- Une décision du journal que j'ai portée, et pourquoi : le 12 décembre, j’ai choisi de générer les exemples LoRA à partir du corpus et de vérifier les signatures des objets SimPy avec le module Python `inspect`. Cette méthode m’a permis de préparer 261 exemples d’entraînement et 30 exemples de test en limitant le risque d’introduire des méthodes inventées dans les réponses de référence.
- Une chose que je referais autrement : je comparerais d’abord l’agent et le RAG simple sur quelques tâches pour repérer les appels d’outils qui augmentent le temps de réponse sans améliorer le résultat.


Signé : Beya Kotrane (14/12/2026), Mariem Balegi (14/12/2026). Les deux membres approuvent la répartition/ ci-dessus./
