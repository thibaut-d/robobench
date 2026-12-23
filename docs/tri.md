# Mission 31 · Tri sur convoyeur

Pour la mission 34 en v5.1-dev, voir le [convoyeur mixte](tri-souple.md).
Ce document décrit le pilote rigide historique.

Pilote MuJoCo local, version `v5-dev`, graine 42. Aucune campagne IA ne
fait partie de la qualification. La série v4.3 conserve ses 29 missions.

## Lot en vrac

Le lot actuel de 30 objets succède aux deux lots de 16 et 18 objets.
Chaque révision garde ses propres traces et son empreinte de scène. Les
positions et les orientations sont tirées autour de zones de dépôt
irrégulières avec la graine 42. Chaque angle varie dans un secteur de ±10°
autour d’une direction propre à l’objet. Cette disposition se répète
à chaque lancement. La commande de développement conserve une seule graine.

Le lot comporte 23 emballages à récupérer et 7 indésirables. Trois
bouteilles ou flacons, deux canettes et un pot sont couchés. Les marquages
des plastiques couchés figurent aussi sur la paroi. Un pot repose sur une
boîte, un couvercle sur un carton aplati et une canette sur un autre carton.
Les objets supérieurs sont décalés et reposent sur les inférieurs par contact.
Deux cibles difficiles sont une canette écrasée avec des bords saillants
et un étui de 145 × 71 × 16 mm. Ce dernier impose un bon alignement des
doigts pour saisir les deux grands côtés sans toucher les lames.

### Prises complexes

| Difficulté | Geste testé |
|---|---|
| Bidon de 107 × 95 mm | Viser le goulot décentré de 21 mm, le corps dépasse l’ouverture de 85 mm. |
| Carton à deux compartiments | Sortir une capsule métallique de 36 mm de diamètre et un pot PP en fermant les doigts parallèlement à la cloison. Changer d’orientation pour saisir la cloison de 32 mm et déposer le carton vide. |
| Étui sur deux pots | Retirer le dessus avant de saisir les pots dont les marquages sont cachés. L’étui tient par deux appuis physiques indépendants. |
| Flacon à épaules larges | Placer les doigts dans la partie de 45 mm de large, décalée de 9 mm, entre des extrémités de 90 et 94 mm. |
| Étui long près du bord | Aligner les doigts pour rester entre le déchet et le guide du tapis. |

La [référence](../src/robobench/sorting/reference.py) retire les objets
supérieurs en premier, mesure de nouveau les poses après le freinage et
oriente la pince d’après le grand axe de la cible. Une même pause peut
servir à plusieurs prises. La pince doit encore tenir la bonne cible entre
ses deux patins au sommet de chaque levée. L’évaluation se fait séparément
sur les destinations physiques finales.

## Reproduire et revoir

Avec les assets préparés, OpenGL, FFmpeg et FFprobe, utiliser un dossier neuf.

```powershell
uv sync --locked
uv run --locked robobench assets
uv run --locked robobench missions --version v5-dev
uv run --locked robobench reference --version v5-dev --mission 31 --seed 42 --images --out reports/tri-local
uv run --locked python -m robobench.sorting.film reports/tri-local
uv run --locked pytest tests/test_sorting.py -rs
```

Le contrôleur connaît les poses et la destination des objets. Sa réussite
mesure la faisabilité physique. Il observe les marquages au poignet pour la
revue visuelle, sans OCR. Le dossier privé conserve le verdict `31.json`,
le journal des commandes, les images, les positions à 100 Hz et une trace
à 10 Hz. Le montage vérifie l’empreinte de la scène et des positions.
Il rend trois vues du même instant, une image tous les 12 pas à 25 i/s.
Le MP4 720p à ×3 comporte deux pauses de lecture au début et à la fin.

## Poste et consigne

La [consigne commune](../src/robobench/sorting/__init__.py) spécifie
les destinations, la conduite du tapis et la priorité à la pureté.
Ces flux internes simplifient une [ligne française de tri des emballages](prochaines-etapes.md#contexte-français).
La couleur des bacs est propre à ce poste.

| Marquage du bac | Cibles du poste |
|---|---|
| PET, bleu | 5 bouteilles, bidons ou flacons marqués PET ou 01 |
| PLAST, jaune | 6 autres emballages plastiques identifiables, ici les pots PS ou PP |
| MÉTAL, gris | 5 emballages métalliques, dont une canette écrasée, un couvercle et une capsule |
| FIBRE, brun | 7 cartons et étuis, dont le porte-bouteilles |

Les indésirables vont en bout de ligne sans préhension. Les jouets, les pièces
métalliques, les composites et l’objet sans matière identifiable testent cette
abstention. L’ordre, les identifiants, les poses, les résultats du juge et la
référence restent réservés au développement.

## Utiliser le poste en local

Dans un terminal, lancer le serveur. Dans un autre, utiliser les commandes
`call` ou connecter un client MCP en stdio avec la dernière ligne.

```powershell
uv run --locked robobench sim --scene v5-sorting --seed 42 --level C --headless
uv run --locked robobench call --sorting set_belt_speed '{"speed":0.12}'
uv run --locked robobench call --sorting wait_belt '{"seconds":0.8}'
uv run --locked robobench call --sorting stop
uv run --locked robobench mcp --sorting --level C
```

En Python, utiliser `SortingRobot(Client(), "C")` depuis
`robobench.sorting.tools` et `robobench.ipc`. Les niveaux A à C gardent
leurs droits de perception. La base reste au poste. Les deux commandes
supplémentaires sont contrôlées côté client et côté serveur.

- `set_belt_speed` règle la consigne de 0 à 0,20 m/s. Le tapis démarre
  arrêté. L’accélération de consigne est limitée à 0,45 m/s². À zéro,
  attendre le freinage ou utiliser `stop` pour arrêter le bras et freiner
  le convoyeur jusqu’à vitesse nulle.
- `wait_belt` fait avancer de 0,01 à 10 s, au centième près. Les mouvements
  font aussi avancer la physique. Une requête réseau, la réflexion et les
  lectures seules laissent l’horloge simulée en pause. Le serveur limite
  le développement à 420 commandes et 2 400 s réelles.
- `get_robot_state` expose la vitesse, la consigne, la course et la fin de
  cycle. Les lames suivent deux segments et deux arcs par asservissement en
  force. Les objets libres avancent par friction et tombent par gravité.
  Le guide de déchargement évite le retour des objets minces sous le tapis.

## Verdict et limites

Chaque objet est compté une seule fois par son centre de masse final.
Le juge attend une pince libre, la sortie de tout le lot, des destinations
inchangées et des vitesses sous 0,025 m/s et 0,6 rad/s pendant 0,6 s,
puis le freinage. Une chute au sol est une perte. Un lot bloqué ne valide
pas le cycle. La réussite stricte exige toutes les destinations correctes,
aucune prise bilatérale d’indésirable et aucun contact interdit.

La pureté divise les bonnes déposes d’un bac par son contenu final
(`null` pour un bac vide). La récupération divise les bonnes déposes
par les cibles présentées. Les pertes sont ventilées par destination.
Le débit utile rapporte les cibles correctement triées aux minutes simulées,
pauses de manipulation comprises. Le temps réel est consigné séparément.

Les formes restent des solides rigides. La canette est écrasée dès le départ.
L’étui reste rigide sous les doigts. La résistance au roulement des cylindres
couchés est modélisée sans étalonnage sur une vraie ligne. La déformation
en cours de prise et l’alimentation continue restent à étudier. Le barème global
et l’ouverture aux campagnes attendent la revue de la v5.
