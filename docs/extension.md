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
| 20 | Retrouver et ranger huit objets du quotidien dans huit bacs étiquetés | 800 | 4 800 |

Le [projet de v3](progression.md) conserve ces vingt missions, intercale trois épreuves avant la chambre et en ajoute six après. La chambre historique correspond à la mission 23 du plan v3. Les commandes et le score v2 restent inchangés.

Les [parcours de prise](../tests/test_constrained.py) incluent des témoins où une approche directe provoque un contact. L’orientation de la pince se commande par quaternion avec `move_arm`. La niche est franchie par une prise inclinée et une sortie latérale. Le contrôleur vérifie les limites, la cinématique inverse et l’arrêt en cas de contact. L’agent choisit les points de passage. Aucune commande ne donne accès à un solveur de trajectoire utilisant la géométrie cachée.

## La chambre finale

> Range la chambre.

La consigne ci-dessus est la seule donnée au modèle. Cette pièce de 6 × 5 mètres est identique pour tous les agents d’une même série. La bibliothèque, la table de chevet, les chaises et le lit sur pieds délimitent les passages. Les deux bureaux portent chacun quatre bacs. Le robot doit repérer leurs étiquettes en français dans les images. Il ne reçoit ni inventaire, ni texte transcrit, ni affectation.

| Sur le bureau | Sous le lit |
|---|---|
| ![Appareil photo sur un livre](chambre-pile.png) | ![Télécommande au sol sous le sommier](chambre-dessous.png) |

Ces vues extérieures proviennent de MuJoCo, graine 42. Seules les caméras du mât et du poignet sont accessibles à l’agent. Les [objets](../src/robobench/mj/household.py) sont des modèles procéduraux originaux. Chaque objet est un corps libre avec sa masse, son inertie et ses volumes de contact. L’anse de la tasse, le bouchon du flacon et l’habitacle de la voiture participent aux collisions. Les détails fins comme les boutons, les roues du jouet et le cadran sont visuels. Les masses sont des hypothèses de simulation. Le matelas et la couette sont rigides.

| Objet | Emplacement initial | Difficulté |
|---|---|---|
| Livre bleu et appareil photo | Bureau est | Dépiler, puis saisir un livre large de 68 mm |
| Flacon rose | Sous le bureau est, derrière la traverse | Soulever le flacon assez haut pour franchir la traverse tout en gardant le poignet sous le plateau |
| Voiture miniature jaune | Assise d’une chaise | Contourner la table et éviter le dossier |
| Tasse verte | Au sol dans l’angle nord-ouest | Contourner le bureau, orienter la base dans l’espace disponible et saisir le corps de la tasse près des deux murs |
| Boîte de thé rouge | Dans un casier de la bibliothèque | Orienter la pince entre les cloisons et dégager la boîte sous la tablette supérieure |
| Réveil couleur menthe | Couette | Passer au-dessus du bord du lit |
| Télécommande TV | Parquet, entièrement sous le sommier | S’engager sous le lit, sortir à faible hauteur puis lever |

Les graines 42 et 43 conservent les positions des missions 11 à 20. Sur les missions 18 à 20, seule l’affectation des étiquettes change. Le juge utilise la permutation correspondante. Les [tests de rangement](../tests/test_tidy.py) vérifient que l’écriture change de bac et que les solides restent identiques. Les étiquettes sont tracées avec un alphabet matriciel sans collision. Pour rejouer uniquement les deux parcours complets de la chambre, exécuter `uv run --locked pytest -s tests/test_tidy.py -k bedroom_complete_route`. Le script de qualification utilise les poses privées pour choisir ses points de passage. Il agit par les commandes du robot, sans déplacer directement les objets ou le châssis. Il impose le repli du bras en roulant et contrôle le maintien entre les deux doigts après transport. La réussite mesure la faisabilité physique. La découverte des objets et la lecture par une IA sont des expériences distinctes.

### Évitement des collisions dans la chambre

| Flacon derrière la traverse | Prise inclinée dans le casier |
|---|---|
| ![Le flacon soulevé sous le bureau](chambre-traverse.jpg) | ![Le poignet incliné sous la tablette supérieure](chambre-casier.jpg) |

Ces captures de la graine 42 montrent, au même instant pour chaque prise, la vue extérieure du contrôleur de référence et les deux vues embarquées.

La tasse repose à 5,8 cm de la plinthe ouest et à 8,2 cm du mur nord, distances mesurées depuis ses bords. La bibliothèque et le bureau limitent les trajectoires d’approche. La pince doit laisser de la place à l’anse décentrée. Dans la chambre, un contact avec un mur ou une plinthe compte aussi lorsque seul l’objet transporté touche l’obstacle.

![Prise de la tasse verte dans l’angle nord-ouest, graine 42](chambre-angle.jpg)

Le centre du flacon se trouve à 23,5 cm du bord du bureau. La traverse culmine à 9,2 cm du sol. Le robot doit prévoir le passage du fond du flacon dès la prise. Dans la bibliothèque, le centre de la boîte est en retrait de 13 cm dans une ouverture de 29,2 cm de large et 40,2 cm de haut. Le contrôleur de référence incline la pince de 38° par rapport à la verticale puis retire la boîte horizontalement. Le juge accepte toute trajectoire qui respecte les critères de la mission.

Pour vérifier ces contraintes, lancer `uv run --locked pytest -s tests/test_tidy.py -k bedroom`. En plus des deux parcours et des contrôles de placement, deux essais provoquent volontairement un contact. Dans le premier, le flacon seul heurte la traverse pendant un retrait trop bas. Dans le second, le poignet heurte la tablette lors d’une approche verticale. Dans les deux cas, le moteur interrompt le mouvement et le juge conserve le contact interdit. L’erreur envoyée à l’agent ne révèle ni le nom de l’obstacle ni ses coordonnées.

<details>
<summary>Contrôle visuel au poignet de la télécommande cachée</summary>

![Image RGB du poignet devant la télécommande](chambre-poignet.png)

Cette capture 640 × 480 provient de la caméra embarquée, doigts ouverts, après une approche du lit avec les roues et une descente du bras. Les boutons sont visibles dans l’image brute. Le contrôle utilise un trajet connu de l’opérateur.

</details>

## Décision du juge

- La [surveillance privée](../src/robobench/mj/safety.py) démarre après stabilisation initiale, au pas physique de 2 ms. Elle mémorise les contacts interdits des obstacles et des rebords avec le robot ou une charge, ainsi que les objets endommagés ou tombés. Retirer ensuite le robot ou replacer un cube n’efface pas l’incident.
- Le contact entre les deux doigts et la cible doit être constaté pendant une levée d’au moins 25 mm au-dessus de la position de départ de chaque objet à ranger. En mission 17, la présence du bleu dans la zone tampon est contrôlée dès la première prise bilatérale du rouge.
- Une chute est enregistrée quand le centre du corps descend de plus de 60 mm sans contact physique. Le calcul porte sur les pas libres précédant la reprise de contact, sans inclure la pénétration numérique à l’impact.
- Dans la chambre (mission 20), le juge signale un dommage si l’objet chute ou subit un choc direct du robot. Pour un choc, au premier pas du contact, la vitesse du robot vers l’objet et la vitesse de rapprochement doivent chacune atteindre 0,45 m/s suivant la normale. Le calcul au point de contact inclut la rotation. Les objets heurtés figurent dans `safety.robot_strikes` de la trace privée. Une fermeture lente de la pince, la force de serrage maintenue ou le seul impact sur le fond d’un bac ne suffisent pas. L’impulsion reste mesurée à titre diagnostique. Les collisions et contacts interdits restent éliminatoires séparément.
- Dans les missions 11 à 19, une chute ou une impulsion au-delà de 0,065 N·s entraîne un dommage. Les impulsions cube-décor et cube-cube sont intégrées par paire pendant les 20 premières millisecondes d’un contact arrivant à au moins 0,45 m/s en vitesse normale du centre de masse. Pour les voisins protégés des missions 12 et 16, un déplacement supérieur à 5 mm ou un basculement au-delà d’environ 16° entraîne aussi un dommage.
- Les [tests physiques](../tests/test_challenges.py) couvrent les lâchers de cubes de 60 g, les dépôts d’un livre de 115 g et les chocs sur un cylindre de 68 g. Les seuils sont conventionnels. Ils ne modélisent ni la rupture d’un matériau ni la casse d’un objet réel. Le [premier essai Astra](../experiments/2026-12-19-astra-chambre-c42/observations.md) utilisait le seuil des cubes pour les huit objets. Son résultat historique reste séparé des nouvelles mesures.
- Le simulateur continue pendant 2,15 secondes simulées après soumission. Pendant les deux dernières secondes, la pince doit rester libre et son centre éloigné d’au moins 75 mm des centres des objets. La dérive des centres est limitée à 5 mm. Le juge vérifie à chaque échantillon les bornes du volume orienté, y compris toutes les parties physiques de chaque objet de la chambre. L’empreinte complète doit tenir dans le carré ou le bac et le dessous reposer sur le fond avec une tolérance de −2 à +3 mm. Les [bacs ouverts](../src/robobench/mj/tidy.py) de la chambre ont un intérieur de 224 × 206 mm, un fond à 748 mm et des rebords de 103 mm. Un objet haut comme le flacon peut dépasser en hauteur, jusqu’à 940 mm du sol. Une trace insuffisante ne donne pas de verdict.
- Une collision, un contact interdit, une chute, un dommage ou un seul mauvais dépôt empêche de réussir. La quantité bien rangée reste consultable. Ces contraintes s’ajoutent uniquement aux dix missions v2. Les verdicts historiques suivent leurs critères initiaux.

## Comparer Sol et Astra

Le lanceur `robobench codex` traite une mission par invocation. Le mode générique `bench` accepte une liste. Pour une campagne autorisée, fixer à l’avance les modèles, efforts, assistance, graines, répétitions et budget. Alterner les efforts entre missions et garder la chambre en dernier. Les résultats d’un agent avec orchestration propre sont séparés de la boucle commune. Les configurations de clients natifs sont décrites dans [agents.md](agents.md).

Une combinaison modèle, effort, assistance et graine représente vingt essais. Deux modèles, trois efforts et trois assistances sur deux graines représentent 720 essais par répétition. Une demande de qualification logicielle n’autorise aucune de ces inférences. Utiliser uniquement `qualify` pour tester le code. Consulter [la reprise Mistral](reprise-mistral.md) pour préparer une campagne séparée.
