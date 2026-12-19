# Astra avec Codex · 19 décembre 2026

**88 réussites sur 90 essais, dont 61 sans collision enregistrée.** Les deux échecs concernent le niveau A en effort faible. Les efforts moyen et élevé atteignent chacun 30 réussites sur 30. L’écart le plus marqué concerne les contacts. Avec la géométrie 3D et le LiDAR, tous les essais se terminent sans collision enregistrée. Avec les seules images RGB et les mesures propres au robot, 14 essais sur 30 réunissent ces deux critères.

## Protocole

Essais de développement de `gpt-6.3-astra` piloté par Codex CLI 0.177.3, sur le [PC de qualification](../../docs/suivi.md), sous Windows 11 avec MuJoCo 4.2.0, UR10e et 2F-85. Le code de simulation et le juge sont ceux de la révision `368f180`. Tous les essais repartent d’une simulation neuve et d’une conversation vide. Le modèle reçoit la mission par MCP. Le client et le serveur utilisent le même compte système. La série mesure le couple Codex et Astra en développement.

Une exécution par mission, effort et niveau, à la graine 42. Chaque niveau parcourt les dix [missions v1](../../docs/science.md) dans l’ordre. Le premier effort de chaque mission alterne entre `low`, `medium` et `high`, les deux suivants respectent le même ordre circulaire. Les réglages sont ceux demandés à Codex. Le temps de calcul interne et le coût ne sont pas connus. Le [score sur 100](../../docs/scores.md) donne le même poids aux dix missions. La colonne « Sans collision » compte les succès sans événement enregistré sur l’ensemble des essais. Le temps cumule les secondes réelles de mission.

## Résultats

| Assistance | Effort et fiche | Score / 100 | Sans collision | Actions | Temps |
|---|---|---:|---:|---:|---:|
| [C · Géométrie 3D et LiDAR](C/) | [low](../2026-12-19-astra-c42-low/) | 100 | 10/10 | 213 | 453,4 s |
| C | [medium](../2026-12-19-astra-c42-medium/) | 100 | 10/10 | 230 | 530,9 s |
| C | [high](../2026-12-19-astra-c42-high/) | 100 | 10/10 | 294 | 710,8 s |
| [B · RGB et profondeur](B/) | [low](../2026-12-19-astra-b42-low/) | 100 | 6/10 | 325 | 727,8 s |
| B | [medium](../2026-12-19-astra-b42-medium/) | 100 | 5/10 | 357 | 870,1 s |
| B | [high](../2026-12-19-astra-b42-high/) | 100 | 6/10 | 454 | 1 137,1 s |
| [A · RGB](A/) | [low](../2026-12-19-astra-a42-low/) | 80 | 4/10 | 290 | 860,6 s |
| A | [medium](../2026-12-19-astra-a42-medium/) | 100 | 4/10 | 329 | 829,6 s |
| A | [high](../2026-12-19-astra-a42-high/) | 100 | 6/10 | 395 | 1 194,4 s |

![Comparaison des efforts au niveau A](A/radar.svg)

Les trois profils se superposent sur plusieurs axes. Les valeurs exactes et les résultats par mission figurent dans les fiches de niveau [A](A/), [B](B/) et [C](C/).

### Ce que le score global laisse de côté

Les niveaux C et B donnent chacun 30 réussites. En C, les 30 parcours se déroulent sans collision enregistrée, contre 17 en B. La consommation passe de 737 à 1 136 actions. Pour rejoindre la table, Astra emploie 8 à 12 actions en C et 23 à 31 en B. Lors de la localisation du cube, l’erreur passe de 0,11–4,75 mm en C à 10,06–19,39 mm en B, dans les deux cas sous le seuil de 30 mm.

En C, la pile de trois cubes présente un décalage maximal de 3,65 mm en 31 actions avec l’effort faible, 2,40 mm en 37 actions avec l’effort moyen et 1,09 mm en 52 actions avec l’effort élevé. En B, la pile la mieux alignée atteint 0,57 mm de décalage en 73 actions avec l’effort élevé. Le simulateur compte alors six événements de collision. Les contacts et la précision finale apportent deux informations distinctes.

Un événement correspond à l’apparition d’une paire de corps en contact surveillé par [le moteur](../../src/robobench/mj/simulation.py). Des pertes puis reprises de contact peuvent incrémenter le compteur plusieurs fois pendant une commande. Les 29 événements de l’inventaire B en effort élevé s’accompagnent d’une seule interruption de rotation. Aucune conclusion sur la casse ne peut être tirée de ce compteur.

En A, les trois empilages respectent la tolérance de 12 mm avec moins de 1 mm de décalage. Tous comportent des contacts surveillés. Les deux échecs de ce niveau arrivent plus tôt. En plus de l’approche décrite ci-dessous, la localisation du cube en effort faible donne une erreur de 38,49 mm pour 30 mm admis. La même mission en efforts moyen et élevé donne respectivement 12,43 et 4,15 mm. En mission 10, après déplacement du cube, les trois efforts le retrouvent à moins de 8 mm.

### Approche de la table en RGB seul

Mission 4, niveau A, effort faible. La base est immobile, avec une erreur de cap de seulement 0,02° et zéro collision détectée. Le centre du robot s’arrête à 41,46 cm du bord. Il manque 8,54 cm de recul pour entrer dans l’intervalle de 50 à 80 cm. Le juge enregistre un échec. Voici la dernière image du mât avant soumission.

![Vue du plateau à l’arrêt, mission 4](A04-16.png)

### Un échec de prise suivi d’une récupération

Mission 8, niveau B, effort élevé. La protection interrompt la fermeture à l’appel 43. La vue 45 donne l’impression que le cube est déjà saisi. Après la remontée de la pince, la vue 47 montre le cube resté sur le plateau. Astra rouvre la pince, change la hauteur et referme à l’appel 50. La trace physique confirme alors le contact des deux doigts. La vue 52 montre le cube soulevé. Le juge mesure une levée maximale de 20,25 cm puis valide le dépôt sur la seconde table.

| Poignet après interruption | Poignet après remontée | Mât après nouvelle prise |
|---|---|---|
| ![Le cube est entre les doigts](B08-45.png) | ![Le cube reste sur la table](B08-47.png) | ![Le cube est soulevé](B08-52.png) |

### Portée et vérification

Les niveaux ont été exécutés successivement, en commençant par C puis B et enfin A. Les variations de latence et la disposition unique limitent l’interprétation des écarts. Une répétition par condition ne suffit pas pour classer les efforts de raisonnement de façon générale. Les anciens essais sans effort documenté restent séparés de cette campagne.

Le lanceur s’est arrêté entre les missions 9 et 10 du niveau C lors d’une vérification de l’espace disque. Une seconde interruption a eu lieu après l’enregistrement du verdict de la mission 7 du niveau A en effort faible. Pour ce seul essai, le message de lancement a été reconstitué à partir de la constante `PROMPT` de la révision exécutée. Le résumé du client manque et les compteurs de jetons restent inconnus. Les deux reprises sont reparties à la première case manquante. Aucun essai jugé n’a été rejoué. Les 90 verdicts, métriques, durées simulées et compteurs de collisions ont été vérifiés à partir des traces privées. Les catalogues et journaux d’appels respectent les restrictions de capteurs de chaque niveau.

Depuis la racine du dépôt, contrôler les fiches individuelles et les trois comparatifs avec `uv run --locked pytest tests/test_archive.py`. Pour vérifier uniquement le radar commun du niveau C, exécuter la commande suivante.

```sh
uv run --locked robobench scores --input experiments/2026-12-19-astra-c42-low/trials.json experiments/2026-12-19-astra-c42-medium/trials.json experiments/2026-12-19-astra-c42-high/trials.json --out experiments/2026-12-19-astra/C --check
```
