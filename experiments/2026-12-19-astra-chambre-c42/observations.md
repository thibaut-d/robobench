# Astra avec Codex · Ranger la chambre

## Relecture des dommages après correction du juge

Les mêmes commandes ont été rejouées sous MuJoCo avec les deux versions du juge, sans nouvel appel au modèle. Les 73 610 positions enregistrées à 100 Hz sont identiques dans les deux relectures à celles de l’essai d’origine. Le nouveau juge classe **un objet sur huit** comme abîmé. Seul l’appareil photo dépasse 6 cm de descente sans appui. Aucun choc direct du robot sur les objets n’atteint le seuil de 0,45 m/s. Les 691 débuts de collision et les 175 contacts interdits restent inchangés. La mission reste en échec.

L’ancien seuil d’impulsion de 0,065 N·s sur 20 ms était calibré sur un cube de 60 g. Le livre pèse 115 g et dépassait ce seuil en tombant de moins de 6 cm. La hauteur ci-dessous mesure l’espace entre le bas de la géométrie physique et le fond du bac au début de la commande d’ouverture. Le juge mesure séparément la descente du centre de masse sans appui.

| Objet | Hauteur à l’ouverture | Impulsion au dépôt | Dommage après correction |
|---|---:|---:|---|
| Appareil photo | 83,6 mm | 0,138 N·s | Oui |
| Livre | 58,9 mm | 0,151 N·s | Non |
| Petite voiture | 42,4 mm | 0,080 N·s | Non |
| Boîte de thé | 40,9 mm | 0,067 N·s | Non |

Dans l’étagère, les premiers contacts du robot avec la boîte de thé se produisent à la fermeture de la pince, à 394,32 s simulées. Les doigts passent de part et d’autre. La boîte reste à moins d’un demi-degré de la verticale pendant son extraction initiale. Elle s’incline avec le poignet et passe de 50,6° à 438,24 s à 88,7° à 438,45 s dans le bac. Les contacts souples de MuJoCo permettent de petits recouvrements numériques, environ 0,24 mm aux patins sur la boîte et jusqu’à 8,8 mm au fond du bac pour l’appareil photo.

Dans le ralenti local `contacts-ralenti.mp4`, le livre apparaît à 00:06, l’approche de la boîte à 00:12 et son dépôt à 00:31. Les vues en coupe masquent certains éléments de décor uniquement au rendu.

## Résultat historique de la révision `390abc1`

Un seul essai de développement sous MuJoCo 4.2.0, niveau C, graine 42, pince 2F-85, avec la tasse dans l’angle nord-ouest. Codex CLI 0.177.3 pilote le robot par MCP avec `gpt-6.3-astra`. L’effort de raisonnement est laissé au réglage par défaut. Le modèle reçoit la consigne « Range la chambre. » et les outils du niveau C. La vue extérieure reste privée.

**Le juge conclut à un échec.** Les huit objets se trouvent entièrement dans leur bac respectif sur la fenêtre finale de deux secondes. L’agent a saisi et soulevé chacun des huit objets mais la mission exige également un rangement sans incident. Voir les [mesures](trials.json) et le [rapport partiel](README.md).

| Mesure | Valeur |
|---|---:|
| Actions décomptées | 597 sur 800 |
| Observations RGB | 132 |
| Mesures de point 3D | 130 |
| Temps réel de mission | 647,64 s |
| Temps simulé | 736,09 s |
| Objets classés endommagés | 8 |
| Objets ayant subi une chute | 1 |
| Débuts de collision du robot | 691 |
| Contacts interdits | 175 |

Le journal moteur inclut aussi un arrêt hors budget. Le compteur de collisions compte les reprises de contact physique. Entre 180 et 243 secondes simulées, il augmente de 616 pendant les tentatives sous le bureau. Une même manœuvre peut créer de nombreux contacts brefs. Les contacts interdits suivent une autre règle, qui inclut la charge. Ne pas additionner ces compteurs.

| Dépôt de l’appareil photo | Sortie du flacon couché |
|---|---|
| ![Ouverture de la pince au-dessus du bac](depot.jpg) | ![Passage au-dessus de la traverse](traverse.jpg) |

L’appareil photo subit une chute. Pour sept objets, le premier signal de dommage apparaît pendant l’ouverture de la pince au dépôt ou juste après. Le flacon bascule sous le bureau avant sa reprise. Ces mesures reposent sur les seuils physiques de la révision `390abc1`. Elles ne démontrent pas une fracture réelle des matériaux.

Le rendu externe et les deux vues embarquées ont été reconstruits à partir des poses privées à 100 Hz. Les 132 images effectivement transmises au client ont été contrôlées aux instants correspondants. Les vidéos et les traces brutes restent hors dépôt.

Codex rapporte 5 137 426 jetons d’entrée, dont 5 065 346 en cache, et 6 701 jetons de sortie. Le coût et l’effort effectif sont inconnus. La série couvre uniquement la mission 20. Aucun score global ni comparaison de modèles ne peut en être déduit.
