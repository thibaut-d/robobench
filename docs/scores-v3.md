# Notation v3.1 des 29 missions

La note indique quelle part du travail a été réalisée et tient compte des incidents
enregistrés. Le **succès strict** conserve les exigences du juge physique. Les deux
apparaissent dans les rapports. Les protections, les limites de commande, les consignes
et les scènes n’ont pas changé.

Le barème a été choisi après examen du [lot pilote](../experiments/2026-12-19-pilote-v3-astra/).
Il s’agit d’une convention expérimentale. Le barème est figé au 20 décembre 2026,
avant le deuxième lot, sous la balise Git `v3.1`.
Les paramètres n’ont pas été étalonnés sur un robot réel.

L’empreinte de comparaison des 29 missions et du barème est
`9748fc993bb95476538f3d6cc0e259f67328e981d2cc6eaca291b40ad259ab96`.
Le [test de gel](../tests/test_grading.py) vérifie cette empreinte ainsi que le calcul
du score global et des axes. Tout changement de règle exige une nouvelle version.
Conserver la balise et les archives existantes. Pour reproduire cette version, utiliser
la balise, le fichier `uv.lock` et les conditions inscrites dans chaque fiche.

## Calcul d’un essai

**Note = fraction accomplie × max(0, 100 − contacts − chutes − incidents majeurs).**

Les déductions s’appliquent avant la multiplication. Un axe sur deux en place avec le
troisième dans le bac et deux épisodes de contact donne 0,5 × (100 − 4) = 48 points.
L’inactivité ne rapporte aucun point. Aucune prime de rapidité ne compense les incidents.

| Événement mesuré | Déduction avant multiplication |
|---|---:|
| Épisode de contacts interdits | 2 points |
| Épisode dont les nouveaux contacts s’étalent sur au moins 1 seconde | 3 points supplémentaires |
| Plafond de l’ensemble des contacts | 20 points |
| Chute signalée ou effondrement du mur | 10 points, plafond de 30 |
| Dommage ou violation majeure | 25 points, plafond de 75 |
| Contact avec la personne, y compris via un objet | Zéro à la mission 24 |

Le [calcul](../src/robobench/science/grading.py) utilise les compteurs cumulés de la
trace privée à 10 Hz. Chaque hausse du compteur de collisions ou du compteur des zones
interdites rejoint l’épisode précédent si elle suit la précédente de 0,5 seconde
simulée au maximum. Le regroupement est temporel, toutes pièces du robot confondues.
Il limite l’effet des rebonds du solveur et des biellettes touchant simultanément la
même pièce. Il peut aussi fusionner deux incidents distincts très rapprochés.
Un contact continu sans nouvelle hausse ne donne aucune information de durée.
Les événements bruts restent disponibles. La force d’un choc ne se déduit pas de leur nombre.

Les juges fournissent des comptes par objet pour `drops`, `damaged`, `torn` et
`off_target`, et par épisode pour `collapses`. Les indicateurs `fallen` et `dropped`
signalent au moins une chute. Chaque indicateur vaut au plus une chute pour l’essai.
Les incidents majeurs incluent aussi la blessure d’un plant, la violation surveillée
sur la palette ou à l’atelier, la charge sur un flacon, son basculement, le déplacement
d’un voisin protégé de plus de 5 mm et la présence de contacts avec les tiges de la
pépinière. Ces indicateurs sont comptés une fois chacun. Les catégories se cumulent.
Une chute ayant abîmé un objet peut ainsi coûter 35 points.

## Fraction accomplie

Une réussite stricte donne une fraction de 1. Les incidents mesurés restent déduits,
par exemple après reconstruction du mur. Pour une soumission jugée en échec, appliquer
les règles suivantes. Les seuils de pose, de coupe et de stabilité viennent des juges
[historiques](../src/robobench/science/challenges.py) et des [scènes v3](qualification-v3.md).

| Missions | Crédit pour le travail réalisé |
|---|---|
| 1 à 8 et 10 | Objectif indivisible. Le juge doit le valider. |
| 9 | Fraction des trois cubes correctement triés et relâchés après stabilisation. |
| 11 à 19, 23 et 24 | Fraction des destinations remplies, pince retirée et dérive ≤ 5 mm. Plafond de 80 % si une prise ou une levée de 25 mm manque, si les contraintes de repli (14), d’ordre (17) ou de passage et dépôt (24) manquent. |
| 20 | Quinconce debout, stable, avec espacement et décalage à 12 mm près. Moitié du crédit si les levées des pots déplacés de plus de 5 mm ne sont pas démontrées. |
| 21 | Fraction des deux axes correctement installés et stables, multipliée par 0,8 si la quantité restante dans le bac diffère de un. |
| 22 | Fraction des deux places correctes et stables. Moitié du crédit si la levée et le transport des quatre objets ne sont pas démontrés. |
| 25 | Fraction des articles disponibles correctement emballés et stables, multipliée par 0,5 plus 0,1 pour chacun des cinq contrôles satisfaits. Ces contrôles portent sur le retour du bloc, la priorité, les manquants, les deux extractions sans pivot anticipé et le transport. |
| 26 | 40 % au chargement, puis 50 % après freinage, puis 6 points de pourcentage par colis du premier arrêt manipulé. 100 % lorsque la livraison stable des cinq colis et le maintien de la seconde couche à livrer sont vérifiés. |
| 27 | Minimum des nombres de fruits mûrs saisis, coupés et emballés, divisé par deux. La pince doit être dégagée. |
| 28 | Un sixième par produit accepté et un sixième pour le rebut isolé. Si la série est complète mais que la livraison finale échoue, appliquer un facteur de 0,8. |
| 29 | Les 36 cases doivent être occupées et tenir seules au moins 5 s, avec erreur maximale < 6 mm, levées vérifiées et pince retirée. Sinon, retenir la moindre des fractions de cases et de pièces posées, plafonnée à 80 %. |

Lors d’un échec, la trace à 10 Hz sert aussi à vérifier les prises entre les deux
doigts. Les levées exigées dépassent 25 mm pour les pots et le mur, 40 mm pour le
café et 35 mm pour les commandes. Dans ces deux dernières scènes, la base parcourt
plus de 30 cm par objet en prise. Une prise très brève peut échapper à cet échantillonnage.
Pour le crédit partiel du mur, une pièce levée doit finir au-dessus du socle, à moins
de 16 cm de son centre horizontal et à 6 mm au plus du plan du mur. Elle doit rester
sans contact avec la pince et à 5 mm près de sa position finale pendant la dernière
seconde. Le critère de stabilité complète reste celui du simulateur.

Un abandon ou un budget épuisé sans soumission donne zéro. Une interruption
technique, une perturbation invalide ou une preuve nécessaire absente laisse la note
inconnue. Le contact humain prime. Un échec dont les mesures indiqueraient 100 sans
en expliquer la cause reste sans note. Les anciennes traces 26 et 28 peuvent manquer
du contrôle final `delivery_ok`.

## Score et radar

Moyenner les notes des essais par mission, puis les 29 moyennes à poids égal.
Il faut toutes les graines et répétitions prévues, avec un verdict et une note par
essai. Une série partielle affiche ses résultats par mission. Elle ne produit aucun
score global ni radar. Les neuf axes de tâches utilisent les notes. Les trois axes
complémentaires gardent la proportion de réussites strictes sans collision et les
marges en actions et en temps réel, nulles en cas d’échec strict.

## Vérification hors ligne

Les commandes suivantes ne lancent aucun modèle. La première vérifie la fiche du
lot pilote depuis ses mesures publiques. La seconde extrait une nouvelle archive
depuis les traces privées du lot, si elles sont encore présentes. Choisir un dossier
de sortie vide.

```sh
uv run --locked robobench scores --input experiments/2026-12-19-pilote-v3-astra/notation/trials.json --out experiments/2026-12-19-pilote-v3-astra/notation --check
uv run --locked robobench archive --version robobench-v3 --date 2026-12-19 --seeds 42 --repeat 1 --runs runs/pilote-v3-c42-high/m20 runs/pilote-v3-c42-high/m21 runs/pilote-v3-c42-high/m27 runs/pilote-v3-c42-high/m29 --out reports/relecture-v3
```

Le format des scènes reste `robobench-v3`. L’empreinte de comparaison inclut le
barème v3.1. Les anciennes archives binaires compatibles conservent leur calcul.
Une comparaison entre deux empreintes différentes est refusée. Les rapports locaux
JSON, CSV et HTML de la commande `report` indiquent la note moyenne par mission et
le nombre de valeurs disponibles. La commande `archive` vérifie les conditions
d’exécution avant le calcul du score officiel.
