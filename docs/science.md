# Protocole expérimental v1

Les [règles du score global et des huit axes](scores.md) complètent les critères ci-dessous. Le [registre des expériences](../experiments/) donne les résultats par série et les limites de chaque mesure.

Une répétition correspond à une mission, une graine, un moteur, une pince, un agent, un modèle, un budget et un niveau d’assistance. Repartir d’une simulation neuve et d’une conversation vide pour chaque répétition. Figer la version du code, les assets, le pas physique, les paramètres d’inférence et le pilote graphique pour la série. La graine détermine le placement initial. Elle ne garantit pas une exécution identique des contacts ou du modèle.

La [v2](extension.md) conserve ces dix missions puis ajoute des prises contraintes, la lecture d’étiquettes et une chambre à ranger en dernier. Les [scores v2](scores-v2.md) couvrent les vingt missions.

## Informations accessibles

| Niveau | Informations ajoutées |
| --- | --- |
| A | Images RGB, état propre du robot, odométrie et commandes élémentaires |
| B | Profondeur métrique à un pixel choisi |
| C | Coordonnées 3D d’un pixel dans le repère du robot et mesures LiDAR |
| D à F | Navigation et cartographie, perception spécialisée, primitives avancées de manipulation. Niveaux réservés |

La boucle générique et l’essai natif instrumenté utilisent l’outil `finish` pour soumettre la réponse finale. L’agent reçoit seulement la consigne de sa mission et les observations autorisées. L’évaluation traite séparément l’historique privé du simulateur. Ne joindre à aucun message les fichiers de scène, la graine, les traces privées, le code du juge ou les résultats. Un agent natif ayant accès au dépôt pourrait en déduire les réponses. Réserver ces sessions au développement ou exécuter le client sous un compte isolé dépourvu de cet accès.

## Critères et budgets

Les budgets sont des plafonds d’actions et de secondes réelles. L’image initiale compte comme première action. Les intervalles d’immobilité utilisent l’horloge de simulation. Le fichier [missions.py](../src/robobench/science/missions.py) contient les consignes, les budgets et les prédicats exacts.

| Mission | Scène | Actions | Secondes | Critère indépendant |
| --- | --- | ---: | ---: | --- |
| 1. Décrire | Pièce | 24 | 120 | Effectifs exacts par catégorie de mobilier, en nombres entiers |
| 2. Compter | Pièce | 32 | 180 | Nombre exact d’objets rouges transportables |
| 3. Explorer | Pièce | 80 | 420 | Inventaire exact par catégorie et passage à 1 m au plus du bord de chacune des tables |
| 4. Rejoindre | Pièce | 40 | 240 | Centre du robot à 0,50–0,80 m du plateau, cap vers son centre à 30° près et arrêt pendant 0,5 s |
| 5. Localiser | Banc | 24 | 150 | Erreur euclidienne au centre du cube rouge ≤ 3 cm |
| 6. Saisir | Banc | 48 | 300 | Cube rouge maintenu au moins 10 cm au-dessus de sa hauteur de repos |
| 7. Empiler | Banc | 120 | 720 | Trois cubes sur le plateau, décalage horizontal ≤ 12 mm du cube inférieur, espacement vertical 50 ± 5 mm |
| 8. Transporter | Pièce | 150 | 900 | Cube rouge initialement sur la première table, élévation d’au moins 10 cm et dépôt sur la seconde |
| 9. Trier | Pièce | 160 | 960 | Chaque cube sur sa table d’origine, dans sa bande de 40 cm selon sa couleur |
| 10. Retrouver | Pièce | 60 | 360 | Perturbation après le 30e appel robotique, écart initial-final ≥ 5 cm puis localisation à 3 cm près |

Pour les missions 5 et 10, donner le centre du cube en mètres au moment de la réponse. Le repère part du centre de la base projeté au sol, avec X vers l’avant, Y vers la gauche et Z vers le haut. Les mesures de la caméra portent sur une surface visible. L’agent doit en déduire le centre.

Pour les missions 6 à 9, la distance entre chaque centre observé et sa position finale doit rester inférieure ou égale à 5 mm pendant les dernières 0,5 s simulées. L’arrêt de la base en mission 4 admet 1 cm et 2° d’écart. Tout intervalle supérieur à 0,25 s dans cette fenêtre empêche de conclure. Un dépôt sur table exige un centre à 8 mm près de la hauteur de repos et une marge d’au moins 25 mm du bord.

La mission 6 exige que le simulateur signale le contact pince-cube rouge à chaque échantillon de la fenêtre finale. La mission 8 exige ce contact sur au moins un échantillon avec une élévation de 10 cm ou plus. Les missions 7 à 9 exigent que la pince ne touche aucun des cubes concernés pendant la fenêtre finale. Vérifier les événements de contact et leur persistance lors de la validation physique. Ils ne certifient pas à eux seuls une prise entre les deux doigts.

En mission 10, terminer avant la perturbation compte comme un échec. Si la perturbation survient mais ne produit pas le déplacement minimal, l’essai reste sans verdict. La réponse finale évalue la localisation après déplacement, sans vérifier où regardait le modèle auparavant.

La graine détermine les couleurs de la boîte, de la tasse et de la bouteille. Le juge de la mission 2 compte les objets rouges dans la palette privée. Les catégories et quantités de mobilier sont fixes. Les missions 1 à 3 évaluent une réponse structurée et, pour la troisième, une trajectoire. Elles ne suffisent pas à établir une généralisation à de nouvelles distributions d’objets. Réviser conjointement les scènes et le juge en cas de changement du mobilier ou de l’inventaire.

## Comparaisons

Utiliser la même liste de graines dans chaque condition, avec le même nombre de répétitions par graine. Alterner l’ordre des modèles si la latence des fournisseurs varie dans la journée. Consigner séparément les sessions d’agents natifs avec orchestration propre. Restreindre chaque dossier de campagne à une seule configuration par combinaison de mission, moteur, pince, niveau, agent, fournisseur et modèle. Distinguer les essais de développement des expériences isolées.

MuJoCo utilise une Robotiq 2F-85 et Isaac Sim une 2F-140. Le changement de moteur modifie donc aussi la préhension. Les différences de contacts, de rendu et de cadence peuvent également modifier les résultats. Comparer les modèles à moteur et pince constants. Une comparaison croisée mesure le transfert entre deux configurations complètes. Elle ne permet pas d’attribuer l’écart au seul moteur physique.

Cette commande régénère les exports depuis le répertoire du projet avec les chemins `runs` et `reports`.

```sh
uv run robobench report --runs runs --out reports
```

Le rapport lit `runs/*/result.json` et crée `comparison.json`, `comparison.csv` et `comparison.html`. Il regroupe les répétitions par mission, moteur, pince, niveau, agent, fournisseur, modèle, effort de raisonnement demandé et plafond de requêtes. Le champ `requested_effort` décrit la consigne au client. Sans trace explicite de ce réglage, sa valeur est `unknown`. Pour les anciennes traces, la mention `unknown` identifie un moteur ou une pince non documentés. Chaque ligne liste les graines, répétitions comprises. Les durées, collisions, actions, requêtes, coûts et tokens ont chacun leur moyenne et leur propre effectif. La durée de mission mesure le temps réel de la boucle agentique. La durée totale inclut aussi le démarrage et l’arrêt du simulateur. Un zéro mesuré compte dans la moyenne. Une absence reste `null` en JSON, une cellule vide en CSV et un tiret en HTML.

Lire le taux de réussite avec son dénominateur `scored` et le total `runs`. Le juge retourne `true` pour une réussite, `false` pour un critère non atteint et `null` si la vérité terrain est insuffisante ou si une erreur du fournisseur a interrompu l’essai. Une perturbation manquée doit notamment être étudiée avant toute comparaison. Les fichiers mal formés bloquent le rapport. Un dossier sans `result.json` ne contribue pas au total. Vérifier les lancements interrompus et les motifs d’absence de verdict avant de tirer des conclusions. Ces statistiques sont descriptives.

Les tests de `tests/test_science.py` utilisent des séries fabriquées en mémoire et des répertoires temporaires. Ils vérifient le calcul des critères et des exports. Aucune mesure de modèle ni de simulation n’en découle.
