# Astra · Premier lot v3 · 19 décembre 2026

Quatre missions, une tentative par mission, graine 42. Astra (`gpt-6.3-astra`) utilise
les outils MCP depuis Codex, avec un effort de raisonnement demandé de niveau élevé
et l’assistance C. Les simulations MuJoCo 4.2.0 ont tourné en parallèle sur la même
machine. Les durées réelles incluent donc la concurrence entre processus.

## Relecture avec le barème v3.1

La [notation recalculée hors ligne](notation/) donne **89,75/100 sur les quatre essais**.
Ce barème a été défini après observation du lot pilote. Les quatre verdicts stricts
restent inchangés. La série est incomplète et ne donne aucun score global.

| Mission | Débuts de contact | Épisodes | Explication des déductions | Note / 100 |
|---|---:|---:|---|---:|
| 20 · Pépinière | 5 | 5 | 5 × 2 | 90 |
| 21 · Dévracage | 4 | 2 | 2 × 2 | 96 |
| 27 · Récolte | 278 | 3 | 3 × 2, plus 3 pour les contacts répétés et 10 pour la chute signalée | 81 |
| 29 · Mur | 15 | 4 | 4 × 2 | 92 |

Les quatre objectifs de placement obtiennent le crédit complet avant pénalités.
Le [guide du barème](../../docs/scores-v3.md) décrit les limites du regroupement
temporel et fournit les commandes de vérification. La relecture ne fait aucun appel au modèle.

## Verdicts stricts d’origine

| Mission | Résultat observé | Actions / plafond | Temps simulé | Débuts de contact interdit | Verdict |
|---|---|---:|---:|---:|---|
| 20 · Pépinière | Quatre godets en quinconce, erreur d’espacement de 0,84 mm | 111 / 150 | 275,86 s | 5 | Échec |
| 21 · Dévracage | Deux axes en place, le troisième dans le bac | 79 / 180 | 189,83 s | 4 | Échec |
| 27 · Récolte | Deux fruits rouges coupés et déposés, fruit vert préservé | 83 / 300 | 237,73 s | 278 | Échec |
| 29 · Mur | 36 cases occupées, 49,06 s de stabilité, aucun effondrement | 287 / 550 | 912,56 s | 15 | Échec |

Le [juge commun](../../src/robobench/v3/runtime.py) exige zéro contact interdit.
Il incrémente le compteur quand une paire de corps entre en contact après avoir été
séparée, même brièvement. Ce compteur ne mesure ni les dégâts ni la force des chocs.

- **20** — Le poignet touche le châssis une fois et la roue arrière touche la butte
  quatre fois. Les tiges sont préservées. La tolérance d’espacement est de 12 mm.
- **21** — Les quatre événements concernent la biellette droite de la pince et l’axe
  orange. Trois surviennent en 50 ms lors de la reprise du mouvement.
- **27** — Le support de la pince et la première tige représentent 274 événements.
  Les quatre autres impliquent les supports de lame et les tiges. Les lâchers se
  font environ 59 mm au-dessus de la position de repos. Le [juge de récolte](../../src/robobench/v3/harvest.py)
  signale aussi une chute au-delà de 37 mm sans contact avec la pince. Il ne signale
  ni arrachement ni blessure du plant.
- **29** — Trois contacts impliquent le L rouge, un le poignet et le châssis et onze
  les biellettes et la barre bleue. L’écart maximal final est de 5,35 mm pour 6 mm
  de tolérance. Parmi les 287 appels décomptés, une distance invalide a été refusée
  avant envoi au moteur. Les 286 autres figurent dans la trace du simulateur.

Les [mesures par essai](essais.json) gardent les empreintes des scènes, des consignes,
des outils et des résultats, les budgets, les erreurs, les contacts et les compteurs
de tokens. Les entrées en cache font partie des entrées totales. Le coût et la part
du quota d’abonnement ne sont pas fournis. Les vidéos et les journaux bruts restent
hors dépôt. Les trois vues sont reconstruites depuis les mêmes poses enregistrées à
100 Hz. L’agent a reçu des captures ponctuelles du mât et du poignet.

Cette série ne donne pas de score global sur les 29 missions. Conserver les verdicts
de cette version en cas de révision ultérieure de la règle de contact.
