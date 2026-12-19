# Astra avec Codex · Ranger la chambre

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

L’appareil photo subit une chute. Pour sept objets, le premier signal de dommage apparaît pendant l’ouverture de la pince au dépôt ou juste après. Le flacon bascule sous le bureau avant sa reprise. Ces mesures reposent sur les [seuils physiques du simulateur](../../src/robobench/mj/safety.py). Elles ne démontrent pas une fracture réelle des matériaux.

Le rendu externe et les deux vues embarquées ont été reconstruits à partir des poses privées à 100 Hz. Les 132 images effectivement transmises au client ont été contrôlées aux instants correspondants. Les vidéos et les traces brutes restent hors dépôt.

Codex rapporte 5 137 426 jetons d’entrée, dont 5 065 346 en cache, et 6 701 jetons de sortie. Le coût et l’effort effectif sont inconnus. La série couvre uniquement la mission 20. Aucun score global ni comparaison de modèles ne peut en être déduit.
