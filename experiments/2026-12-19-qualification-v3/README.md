# Qualification physique des neuf ajouts de la v3

Le 19 décembre 2026, sur le PC Windows de développement, le contrôleur de référence a terminé les neuf parcours avec la graine 42. MuJoCo 4.2.0, bras UR10e, pince 2F-85, base à roues différentielles. Le contrôleur utilise les poses exactes pour préparer ses mouvements. Le transport des objets dépend des contacts de la pince. **Aucun modèle n’a été évalué.**

La [fiche technique](../../docs/qualification-v3.md) décrit les critères, les plafonds et les limites. Le [résumé machine](summary.json) associe chaque mesure à son empreinte de scène. Le dossier local complet contient les images, les commandes, les poses, les événements de contact et les verdicts. Seules trois captures vérifiées et le résumé sont destinés au dépôt.

| Mission | Actions | Temps simulé (s) | Observation du juge |
|---|---:|---:|---|
| 20 · Pépinière | 32 | 42,54 | Quatre pots en quinconce. Erreur de pas de 0,40 mm. Aucun contact avec les tiges. |
| 21 · Dévracage | 16 | 24,52 | Deux axes correctement appuyés, un dans le bac. Aucune prise double. |
| 22 · Café | 61 | 166,99 | Deux places correctes. 1,95 m de déplacement cumulé avec charge. |
| 24 · Chambre habitée | 136 | 384,75 | Huit objets rangés, zéro dommage. La personne a terminé son aller-retour. |
| 25 · Commandes | 89 | 203,52 | Quatre articles sur quatre. Priorité respectée, obstacle remis en place et flacon resté droit. |
| 26 · Palette | 120 | 131,10 | Dix colis chargés, cinq déchargés. Dérive maximale de 0,313 mm pendant le déplacement et 0,320 mm pour le lot restant pendant le déchargement. |
| 27 · Serre | 14 | 18,45 | Deux fruits mûrs coupés et déposés. Aucune coupe verte, chute ou tige arrachée. |
| 28 · Atelier | 232 | 284,79 | Trois A et deux B acceptés, un B isolé. Changements de série en 29,64 et 30,28 s. |
| 29 · Mur | 94 | 205,73 | 36 cases, 9,23 s de stabilité mesurée, 2,86 mm d’erreur maximale pendant cet intervalle. Aucun effondrement. |
| **Total** | **794** | **1 462,39** | **Neuf verdicts positifs, zéro collision interdite enregistrée.** |

La somme des durées réelles de ces neuf exécutions vaut 328,48 s, rendus inclus, sous charge variable. La dernière mesure du mur vient d’une réexécution après modification de la variante 43. Les temps d’exécution ne comprennent pas les essais de mise au point, les contre-épreuves ou les autres tests. Aucun résultat de la chambre historique n’a été recyclé.

## La chambre change en cours de mission

| Première observation du mât | Observation avant la prise de la boîte |
|---|---|
| ![Casier vide](24-view-1.png) | ![Boîte de thé dans le casier](24-view-60.png) |

La main du personnage a relâché la boîte à 32,49 s. La pince du robot l’a reprise 130,45 s plus tard. Distance minimale échantillonnée de 0,653 m pendant la traversée. Aucun blocage sur cette trajectoire. Un essai séparé obstrue le trajet à l’aller puis au retour pour vérifier que le personnage s’arrête et reprend sa marche. Un autre provoque le contact d’une charge seule et vérifie l’arrêt éliminatoire.

## Le mur après retrait du bras

![Neuf pièces libres sur le socle](29-wall.png)

Deux pièces ont été collectées derrière la base. Le robot les transporte bras replié. Les neuf pièces sont restées libres pendant l’essai. Dans une contre-épreuve distincte, une poussée de 8 N pendant 50 ms a décalé le mur d’environ 21 mm sans effondrement. La grille a été refusée. Une seconde poussée de 18 N pendant 50 ms a provoqué la chute en chaîne de sept pièces comptée comme un seul épisode. Ces forces servent à tester le compteur et ne définissent aucun seuil de fragilité du matériau.

## Variantes et incidents de développement

- La première approche de la pièce Z près de la base a heurté le châssis. La zone de départ a été déplacée pour dégager le poignet.
- Une symétrie complète du mur en graine 43 amenait le poignet sur le premier carré déjà posé pendant l’approche du L, à 35,96 s. La variante finale intervertit le côté des deux premières pièces et décale les deux prises arrière. Elle a réussi en 94 commandes et 204,94 s simulées, sans collision.
- Les variantes 43 du café et des commandes ont aussi réussi. Le café utilise la table tournée de 15°. Trois articles sur trois ont été livrés dans la variante en rupture avec une unité bleue déclarée manquante.
- La graine 43 n’a pas fait l’objet d’une qualification intégrale des neuf ajouts. La réussite sur une configuration connue ne mesure ni la robustesse à de nouvelles poses ni la capacité à décider à partir des caméras.
