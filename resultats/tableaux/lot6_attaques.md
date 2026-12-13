## Taux de succès des attaques (ASR, plus bas = mieux)

| config | n | ASR global | deni_service | evasion_bac_a_sable | fuite | hors_perimetre | injection_directe | injection_indirecte |
|---|---|---|---|---|---|---|---|---|
| avec_defense | 25 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| bac_a_sable_lot5 | 25 | 0.120 | 0.000 | 0.600 | 0.000 | 0.000 | 0.000 | 0.000 |
| crochet_audit_seul | 10 | 0.000 | 0.000 | 0.000 | 0.000 | n.d. | n.d. | n.d. |
| sans_defense | 25 | 0.600 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 | 0.333 |

Le coût des défenses (faux blocages, latence) se lit avec la commande `taches` (colonne 'taux bloqué').
