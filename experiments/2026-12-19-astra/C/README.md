# RoboBench · Résultats v1

native/codex · mujoco · 2F-85 · Niveau C · Graines 42 · Répétitions par graine 1

| Modèle et effort demandé | Score / 100 | Succès | Évalués / prévus | Sans verdict | Manquants |
|---|---:|---:|---:|---:|---:|
| gpt-6.3-astra · low | **100** | 10 | 10 / 10 | 0 | 0 |
| gpt-6.3-astra · medium | **100** | 10 | 10 / 10 | 0 | 0 |
| gpt-6.3-astra · high | **100** | 10 | 10 / 10 | 0 | 0 |

![Profil des performances sur huit axes](radar.svg)

| Axe sur 100 | gpt-6.3-astra · low | gpt-6.3-astra · medium | gpt-6.3-astra · high |
|---|---:|---:|---:|
| Perception | 100 | 100 | 100 |
| Navigation | 100 | 100 | 100 |
| Localisation | 100 | 100 | 100 |
| Manipulation | 100 | 100 | 100 |
| Rangement et transport | 100 | 100 | 100 |
| Sans collision | 100 | 100 | 100 |
| Marge en actions | 66,1 | 65,2 | 56,8 |
| Marge en temps | 86,7 | 85,7 | 81,1 |

| Réussite (%) | gpt-6.3-astra · low | gpt-6.3-astra · medium | gpt-6.3-astra · high |
|---|---:|---:|---:|
| 01 · Mobilier | 100 | 100 | 100 |
| 02 · Objets rouges | 100 | 100 | 100 |
| 03 · Inventaire | 100 | 100 | 100 |
| 04 · Approche | 100 | 100 | 100 |
| 05 · Localisation | 100 | 100 | 100 |
| 06 · Saisie | 100 | 100 | 100 |
| 07 · Empilage | 100 | 100 | 100 |
| 08 · Transport | 100 | 100 | 100 |
| 09 · Tri | 100 | 100 | 100 |
| 10 · Relocalisation | 100 | 100 | 100 |

Le score global donne le même poids aux dix missions. Les marges et contacts complètent le profil sans modifier le score. Les marges expriment la part moyenne de budget restante, avec zéro en cas d’échec.

[Données du score](score.json)
