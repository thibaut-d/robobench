# Registre des expériences

## 20 décembre 2026 · Deuxième lot Astra v3

[Café, chambre habitée, commandes, palette et atelier](2026-12-20-lot2-astra/)
ont été évalués après le gel v3.1. Une tentative chacun, assistance C,
raisonnement élevé, graine 42. Moyenne de 46,6/100 sur le lot, aucun succès strict.

## 19 décembre 2026 · Premier lot Astra v3

[Pépinière, dévracage, récolte et mur](2026-12-19-pilote-v3-astra/) ont chacun fait l’objet d’un essai en assistance C, raisonnement élevé, graine 42. La relecture v3.1 donne une moyenne de 89,75/100 pour ces quatre missions et zéro succès strict. Le barème a été établi après les essais.

## 19 décembre 2026 · Consignes dans le prompt

Les [essais des missions 20 et 28 sans fiches imprimées](2026-12-19-consignes-v3/) couvrent les deux graines. Les captures de l’audit précédent correspondent aux scènes avec fiches.

## 19 décembre 2026 · Audit contradictoire v3

Les [contrôles sur les deux graines](2026-12-19-audit-v3/) portent sur les neuf ajouts. Ils incluent des essais de manipulation incorrecte, de lecture des fiches et de récupération du mur. Aucun résultat de modèle.

## 19 décembre 2026 · Plein champ et usine

La [qualification des six scènes remaniées](2026-12-19-champ-usine/) vérifie les prises basses en plein champ, le dévracage dans une machine, la préparation sur rayonnage, la palettisation et le poste d’assemblage. Les essais initiaux sur table restent archivés sous leur empreinte d’origine.

## 19 décembre 2026 · Qualification physique v3

Les [neuf parcours du contrôleur de référence](2026-12-19-qualification-v3/) passent à la graine 42. Ces vérifications de faisabilité sont exclues des classements de modèles.

## 19 décembre 2026 · Chambre, mission 20 de la v2

Sur [un essai avec Astra et Codex, niveau C, graine 42](2026-12-19-astra-chambre-c42/observations.md), les huit objets terminent dans leur bac. Le juge refuse la réussite en raison des collisions et dommages. Cet essai isolé ne donne pas de score global.

## 19 décembre 2026 · Astra avec Codex

[Résultats détaillés, exemples de prise et analyse des échecs](2026-12-19-astra/). La série couvre les dix missions v1, une fois par configuration, à la graine 42. Les colonnes d’effort donnent les scores sur 100. Les liens ouvrent les radars comparatifs.

| Assistance | low | medium | high | Réussis | Réussis sans collision |
|---|---:|---:|---:|---:|---:|
| [C · Géométrie 3D et LiDAR](2026-12-19-astra/C/) | 100 | 100 | 100 | 30/30 | 30/30 |
| [B · RGB et profondeur](2026-12-19-astra/B/) | 100 | 100 | 100 | 30/30 | 17/30 |
| [A · RGB](2026-12-19-astra/A/) | 80 | 100 | 100 | 28/30 | 14/30 |

## Essais du 18 décembre 2026

Astra avec Codex obtient 100/100 pour les dix missions v1, au niveau C, avec la graine 42. L’effort n’était pas documenté.

![Résultats d’Astra avec Codex et détail des huit axes](2026-12-18-astra-c42/radar.svg)

Les quatre séries de développement de cette date regroupent **17 essais**, dont 11 réussites, 5 échecs et 1 interruption sans verdict. Les liens donnent le détail par mission et les données de calcul. Seule la série Astra à la graine 42 est complète pour cette journée.

| Système et graine | Périmètre | Réussis / jugés | Sans verdict | Score / 100 | Données |
| --- | --- | ---: | ---: | ---: | --- |
| [Astra avec Codex, 42](2026-12-18-astra-c42/) | 1 à 10 | 10 / 10 | 0 | **100** | [Essais](2026-12-18-astra-c42/trials.json) |
| [Astra avec Codex, 43](2026-12-18-astra-c43/) | 6 | 1 / 1 | 0 | — | [Essai](2026-12-18-astra-c43/trials.json) |
| [Qwen, boucle commune, 42 et 43](2026-12-18-qwen-3/) | 2 et 5, plafond de 3 requêtes | 0 / 4 | 0 | — | [Essais](2026-12-18-qwen-3/trials.json) |
| [Qwen, boucle commune, 42](2026-12-18-qwen-8/) | 4 et 5, plafond de 8 requêtes | 0 / 1 | 1 | — | [Essais](2026-12-18-qwen-8/trials.json) |

### Ce qu’on peut conclure

- À la graine 42, Astra a consommé 238 actions en 542,8 secondes cumulées de mission. Aucun événement de collision n’a été enregistré. Les marges moyennes de 64,1 % en actions et 84,9 % en temps donnent des points de comparaison lorsque plusieurs systèmes réussissent toutes les missions.
- À la graine 43, le second essai de saisie confirme la réussite sur une autre disposition pour cette seule mission.
- Les essais historiques de Qwen3.5-0.8B Q4_K_M avec llama.cpp et projecteur F16 testaient la boucle générique. À trois requêtes, les deux comptages sont incorrects et les deux localisations épuisent leur budget. À huit requêtes, l’approche a été interrompue par un délai fournisseur et la localisation a échoué. Les budgets et l’orchestration diffèrent de ceux de Codex. Ces pilotes ne permettent aucun classement entre les deux modèles.

### Comprendre un échec de localisation

![Deuxième observation de la mission 5 depuis la caméra de poignet](2026-12-18-qwen-8/poignet-05.png)

*Mission 5, graine 42, Qwen, plafond de huit requêtes.* Le modèle a demandé la profondeur puis le point 3D du pixel (100, 100) de cette vue du poignet. Il a soumis ce point comme centre du cube. La distance au centre mesurée par le juge est de **29,26 cm**, pour une tolérance de **3 cm**. Une mesure de surface exige de vérifier la cible dans l’image et d’estimer son centre.

### Provenance et limites

Les campagnes utilisent le niveau C et la pince 2F-85 sur le [PC de qualification](../docs/suivi.md). Les traces de Codex CLI 0.177.3 indiquent MuJoCo 4.2.0 et `gpt-6.3-astra`. L’effort de raisonnement n’était pas consigné. Plusieurs révisions ont servi à compléter la série, dont `fd42da2` pour les missions 1 à 5 et `f53d359` pour les missions 7 à 10. Les premiers essais de la mission 6 datent de la mise au point du lanceur. La réponse et les compteurs du premier ont été retranscrits à partir de la sortie du client. Aucune révision unique n’est attribuée rétroactivement. Les premiers fichiers Qwen ne renseignent pas la version du moteur ni la révision des assets.

Les [règles de calcul et de vérification](../docs/scores.md) permettent de régénérer les fiches à partir des verdicts. Pour ajouter une campagne, conserver les précédentes, documenter son protocole et ses limites ici, puis vérifier les fiches. Les vidéos et les journaux complets restent [hors dépôt](../docs/videos.md).
