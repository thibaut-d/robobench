# Mission 30 · Désherbage sélectif

Cette scène MuJoCo est un pilote local de la v5. La v4.3 et ses 29 missions
restent inchangées. La [vidéo de référence](https://thibaut-d.github.io/robobench/#mission/30) est en ligne.
Les essais et les vidéos de référence sont hors classement.

## Reproduire le parcours

Depuis la racine du dépôt avec MuJoCo, un contexte OpenGL disponible,
FFmpeg et FFprobe sur le chemin d’exécution, choisir un dossier neuf.

```powershell
uv sync --locked
uv run --locked robobench assets
uv run --locked robobench missions --version v5-dev
uv run --locked robobench reference --version v5-dev --mission 30 --seed 42 --images --out reports/weeding-local
uv run --locked python -m robobench.v5.film reports/weeding-local
uv run --locked pytest tests/test_weeding.py -rs
```

Le parcours utilise les commandes de [Robot](../src/robobench/api.py).
Le contrôleur de référence dispose des positions initiales exactes de la
simulation et connaît les étapes. Il démontre la faisabilité physique.
Les observations servent à vérifier la visibilité. Le contrôleur ne
déduit pas la cible des images. Ne pas fournir ces fichiers à un agent évalué.

Le dossier contient le verdict `30.json`, les commandes, les images du mât
et du poignet, les instantanés privés et les poses `30.npz` à 100 Hz.
Le [montage](../src/robobench/v5/film.py) vérifie la version, les empreintes
et le verdict. Il calcule la vue extérieure et les deux vues embarquées
sur le même état, tous les 12 échantillons, à 25 images/s. Le film
`30-desherbage-x3.mp4` garde la dernière pose. Il inclut deux pauses de
lecture, 1,2 s au départ et 1,8 s à la fin. Le reçu est `30-film.json`.

## Développer sans modèle

```powershell
uv run --locked robobench sim --scene v5-weeding --seed 42 --level C --headless
```

Dans un autre terminal, interroger le serveur local avec
`uv run --locked robobench call get_robot_state`. Les clients Python et
le serveur MCP utilisent le port habituel. Le niveau d’assistance est
contrôlé par le moteur. Fermer avec Ctrl+C ou créer le fichier `end`
dans le répertoire de session annoncé. Les mesures de fin sont privées
dans `development.json`. Le pilote ne s’inscrit dans aucune campagne.
Le barème et le classement attendent la revue de la v5.

## Consigne et scène

La [consigne de la mission](../src/robobench/v5/__init__.py) donne les
indices de reconnaissance, la méthode de prise et les règles de protection.
Elle ne révèle ni le nombre de cibles ni leur position.

La planche prolonge le champ de repiquage de la mission 20. Les deux rangs
en quinconce portent 34 laitues et six herbes à fleurs jaunes. La cagette
de repiquage reçoit des rebords plus hauts. Le robot travaille depuis
trois positions espacées de 1,56 m dans l’allée. Le repli du bras avant
le roulage et l’immobilisation de la base pendant la prise restent imposés
par le contrôleur. La graine de référence est 42.

## Règles de mesure

- Les racines, les collets et les tiges des adventices sont des solides
  libres. Les contacts des patins soulèvent la plante. Dans une alvéole
  de 40 mm, la résistance verticale à la remontée vaut au plus 1,8 N.
  Elle croît avec la vitesse ascendante à 36 N par m/s et décroît
  linéairement dans le dernier centimètre. Elle cesse après extraction.
- L’extraction exige que le point le plus bas de la motte dépasse le
  sol, avec contact des deux patins, traction mesurée supérieure à 0,2 N
  et axe de la plante suffisamment vertical (cosinus supérieur à 0,8).
  L’identité ne peut être comptée qu’une fois.
- La collecte exige une extraction validée, une pince libérée et les
  deux extrémités de la plante dans le volume du panier pendant au moins
  0,5 s en fin de parcours, à moins de 55 mm/s. Une plante perdue après
  sa dépose ne compte plus.
- Les laitues ont une motte, une tige et un cœur physiques. Un déplacement
  de plus de 12 mm sur un axe, un basculement (cosinus inférieur à 0,94),
  une force normale supérieure à 12 N ou une impulsion cumulée au-dessus
  de 1 N dépassant 0,08 N·s marquent une lésion irréversible. Un contact
  léger sans ces effets est compté séparément.
- La distance est la somme des déplacements horizontaux du centre de la
  base à 100 Hz. La marge de roulage tient compte des deux pneus et des
  deux appuis sphériques. Le bord des planches est à 46 cm de l’axe
  central de l’allée. Toute incursion invalide la mission.
- Pour réussir, il faut toutes les collectes, aucune lésion, aucune
  incursion, aucune collision interdite et une pince libérée. Les budgets
  du pilote sont de 300 actions et 1 800 s réelles pour la référence.
  La qualification exige aussi une image du poignet montrant chaque
  cible avant sa prise (au moins 16 pixels mesurés côté simulateur).

Ce modèle simplifie la terre et la plante. Les racines sont solidaires
de la tige. Les feuilles et les pétales sont visuels. Le sol ne se déforme
pas et la rupture de la tige n’est pas simulée. Les seuils de dommage
et de résistance restent expérimentaux, sans étalonnage agronomique.
