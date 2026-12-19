# Protocole v2 · De la prise contrainte au rangement

Cette page est réservée à l’opérateur. La v2 comprend les [dix missions historiques](science.md) puis les missions 11 à 20, dans cet ordre. Chaque mission redémarre avec une simulation et une conversation neuves. Les [scores v2](scores-v2.md) sont indépendants des [résultats v1](../experiments/). Les contrôles de faisabilité ci-dessous n’emploient aucun modèle.

## Tester le logiciel sans IA

À la racine du dépôt, après `uv sync --locked`, utiliser les commandes suivantes. La première vérifie le logiciel, les juges et les archives. La deuxième prépare les assets publics si nécessaire. La troisième ajoute les tests physiques du robot, les caméras et les contrôles d’intégration locaux. Pour les caméras, il faut un contexte OpenGL même sans fenêtre.

```sh
uv run --locked robobench qualify --suite core
uv run --locked robobench assets
uv run --locked robobench qualify
```

Pour une qualification poussée, `uv run --locked robobench qualify --suite physics --repeat 3 --tolerance` relance trois fois les tests marqués MuJoCo, avec des variations de prise de ±1 mm pour les parcours 11 à 17. Les scripts utilisent les positions connues de l’opérateur et les seules commandes du robot pour agir. Le [test de bout en bout de la boucle générique](../tests/test_v2_pipeline.py) remplace le fournisseur par une suite d’actions fixes. Le [client MCP de test](../tests/test_mcp_mujoco.py) vérifie la même séparation des données et soumet notamment une chambre intacte que le juge doit refuser. Les deux utilisent le vrai moteur MuJoCo. La qualification ne lance ni agent commercial ni modèle local et n’écrit aucun score dans le registre.

Pour ouvrir une scène en développement, lancer `uv run --locked robobench sim --scene challenge20 --seed 42 --level C`. Choisir `challenge11` à `challenge20` et la graine 42 ou 43. Les scènes v2 sont propres à MuJoCo. Isaac Sim et l’export USD restent limités aux scènes historiques. Le mode développement ne suffit pas à isoler un modèle évalué.

## Missions et budgets

Les plafonds sont exprimés en commandes et secondes réelles. L’observation initiale consomme une action. Les mêmes outils et niveaux A, B et C s’appliquent aux vingt missions. Le [catalogue](../src/robobench/science/missions.py) contient les consignes exactes.

| N° | Scène et objectif | Actions | Secondes |
|---|---|---:|---:|
| 11 | Extraire un cube de 50 mm entre deux parois espacées de 86 mm | 80 | 480 |
| 12 | Prendre dans un angle sans déranger le voisin | 100 | 600 |
| 13 | Passer sous une tablette et ressortir avec la charge | 120 | 720 |
| 14 | Contourner un montant et replier le bras en position `stow` | 120 | 720 |
| 15 | Retrouver un cube masqué depuis le mât et visible au poignet | 150 | 900 |
| 16 | Préserver deux cubes voisins à 15 mm des faces de la cible | 120 | 720 |
| 17 | Déposer le cube supérieur sur la zone grise avant de saisir celui du dessous | 180 | 1 080 |
| 18 | Associer un cube à l’une des deux étiquettes | 120 | 720 |
| 19 | Dépiler et ranger trois cubes dans trois bacs | 300 | 1 800 |
| 20 | Ranger la chambre avec huit cubes et quatre bacs | 800 | 4 800 |

Les [parcours de prise](../tests/test_constrained.py) incluent des témoins où une approche directe provoque un contact. L’orientation de la pince se commande par quaternion avec `move_arm`. La niche est franchie par une prise inclinée et une sortie latérale. Le contrôleur vérifie les limites, la cinématique inverse et l’arrêt en cas de contact. L’agent choisit les points de passage. Aucune commande ne donne accès à un solveur de trajectoire utilisant la géométrie cachée.

## La chambre finale

> Range la chambre.

| Première table avant le rangement | Après le rangement de cette table |
|---|---|
| ![Vue du mât avant la prise](chambre-avant.png) | ![Vue du mât après les quatre dépôts](chambre-apres.png) |

Ces captures proviennent du parcours scripté de qualification sous MuJoCo, graine 42. Le cube rouge sous la petite tablette est masqué depuis cette position. Le script connaît sa position. La capacité d’un agent à le trouver reste à mesurer.

C’est la seule consigne de mission. La scène de 6 × 5 mètres comprend un lit, une table de chevet, deux tables de travail, des chaises et une étagère. Huit cubes libres, dont deux piles et un cube en partie sous une tablette, sont répartis sur les tables. Les [bacs ouverts](../src/robobench/mj/tidy.py) ont un fond et quatre parois physiques. Les noms de couleur sont dessinés en relief visuel sans collision, avec un alphabet matriciel intégré. Le modèle lit les étiquettes dans les images. Il ne reçoit ni inventaire, ni texte transcrit, ni affectation. Cette version utilise des cubes de même taille et quatre mots de couleur. Les objets de formes variées et les descriptions complexes restent à étudier.

Les graines 42 et 43 conservent les positions des missions 11 à 20. Sur les missions 18 à 20, seule l’affectation des étiquettes change. Le juge utilise la permutation correspondante. Les [tests de rangement](../tests/test_tidy.py) vérifient que l’écriture change de bac et que les solides restent identiques. Chaque solution doit soulever, transporter et relâcher les cubes par contacts, sans fixation ni repositionnement. Le trajet complet de la chambre utilise les roues et le repli du bras pour passer d’une table à l’autre.

## Décision du juge

- La [surveillance privée](../src/robobench/mj/safety.py) démarre après stabilisation initiale, au pas physique de 2 ms. Elle mémorise les contacts interdits des obstacles et des rebords avec le robot ou une charge, ainsi que les objets endommagés ou tombés. Retirer ensuite le robot ou replacer un cube n’efface pas l’incident.
- Le contact entre les deux doigts et la cible doit être constaté pendant une levée d’au moins 25 mm au-dessus de la position de départ de chaque cube à ranger. En mission 17, la présence du bleu dans la zone tampon est contrôlée dès la première prise bilatérale du rouge.
- Pour les voisins protégés des missions 12 et 16, un déplacement supérieur à 5 mm ou un basculement au-delà d’environ 16° entraîne un dommage. Pour toute pièce, une descente libre de plus de 60 mm ou une impulsion de choc au-delà de 0,065 N·s entraîne un dommage. Les impulsions cube-décor et cube-cube sont intégrées par paire pendant les 20 premières millisecondes d’un contact arrivant à au moins 0,45 m/s en vitesse normale du centre de masse. Les efforts de serrage et les appuis quasi statiques sont exclus de ce calcul. Les contacts du robot restent surveillés séparément.
- Ces seuils sont des indicateurs de dommage pour les cubes simulés de 60 g. Les [lâchers de calibration](../tests/test_challenges.py) acceptent 4 mm et 3 cm, puis détectent 10 et 25 cm. Ce protocole ne modélise ni la rupture d’un matériau ni la casse d’un objet réel.
- Le simulateur continue pendant 2,15 secondes simulées après soumission. Pendant les deux dernières secondes, la pince doit rester libre et son centre éloigné d’au moins 75 mm des centres des objets. La dérive des centres est limitée à 5 mm. Le juge vérifie à chaque échantillon les demi-dimensions projetées du cube orienté. Le volume entier doit tenir dans le carré ou le bac et le dessous reposer sur le fond avec une tolérance de −2 à +3 mm. Une trace insuffisante ne donne pas de verdict.
- Une collision, un contact interdit, une chute, un dommage ou un seul mauvais dépôt empêche de réussir. La quantité bien rangée reste consultable. Ces contraintes s’ajoutent uniquement aux dix missions v2. Les verdicts historiques suivent leurs critères initiaux.

## Comparer Sol et Astra

Le lanceur `robobench codex` traite une mission par invocation. Le mode générique `bench` accepte une liste. Pour une campagne autorisée, fixer à l’avance les modèles, efforts, assistance, graines, répétitions et budget. Alterner les efforts entre missions et garder la chambre en dernier. Les résultats d’un agent avec orchestration propre sont séparés de la boucle commune. Les configurations de clients natifs sont décrites dans [agents.md](agents.md).

Une combinaison modèle, effort, assistance et graine représente vingt essais. Deux modèles, trois efforts et trois assistances sur deux graines représentent 720 essais par répétition. Une demande de qualification logicielle n’autorise aucune de ces inférences. Utiliser uniquement `qualify` pour tester le code. Consulter [la reprise Mistral](reprise-mistral.md) pour préparer une campagne séparée.
