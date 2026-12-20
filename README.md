# RoboBench · Robotics Playground

RoboBench mesure ce qu’un modèle multimodal généraliste peut faire aux commandes d’un robot mobile manipulateur. Le modèle choisit les actions, le contrôleur pilote les moteurs et un juge indépendant analyse les trajectoires et les contacts. Le projet cible Windows et Linux. Les essais physiques ont été effectués sous Windows 11.

**MuJoCo est le moteur par défaut.** Le robot utilise un bras UR10e à six axes et une pince Robotiq 2F-85. Isaac Sim 6.2 reste disponible comme second moteur avec la 2F-140. Le [journal de qualification](docs/suivi.md) sépare les essais de physique, les tests de clients et les résultats de modèles.

## Tester le benchmark sans IA

La [v4](docs/v4.md) conserve 29 missions et remplace cinq scènes par le
repiquage en plein champ, le chargement d’un tour, la préparation de colis de
parapharmacie, la livraison en magasin et l’assemblage de galets.
Après préparation des assets, lancer les cinq parcours de référence avec
`uv run --locked robobench reference --version v4 --seed 42 --images`.
Le [guide v4](docs/v4.md) explique comment exporter les trois vues synchronisées,
rejouer la graine 43 et examiner les critères de chaque mission.

La **v3.2** remplace la mission 22 par le [café pour deux en salle à manger](docs/cafe.md).
Le robot doit transporter douze objets du buffet et reproduire une photo de la
table dressée. Les 28 autres missions restent identiques. Pour conserver
le café et le barème historiques v3.1, utiliser `--version v3`.

```powershell
uv run --locked robobench missions --version v3.2
uv run --locked robobench reference --version v3.2 --mission 22 --seed 42 --images
```

La [v2](docs/extension.md) couvre **20 missions** sur MuJoCo. Elle conserve les dix missions v1 et ajoute des prises entre des obstacles, le dépilement, la lecture d’étiquettes et le rangement d’une chambre. La dernière consigne est « Range la chambre. »

La [v3](docs/qualification-v3.md) porte le parcours à **29 missions**. Les neuf nouvelles épreuves ont chacune une solution physique vérifiée avec le contrôleur de référence sous MuJoCo. La chambre historique devient la mission 23. Les commandes historiques conservent la numérotation v2 par défaut. [Voir les scènes de plein champ et d’usine](experiments/2026-12-19-champ-usine/).

Après installation et préparation des assets, exécuter `uv run --locked robobench missions --version v3` pour voir le catalogue et `uv run --locked robobench reference --seed 42 --images` pour vérifier les neuf parcours sans IA. Le répertoire affiché contient le rapport local `index.html`, les images et les traces privées. [Résultats et limites](experiments/2026-12-19-qualification-v3/).

Depuis la racine du dépôt avec UV, ces commandes exécutent des contrôles logiciels et des parcours physiques scriptés. Elles ne contactent aucun modèle. Les téléchargements concernent les dépendances Python et les assets du robot.

```sh
uv sync --locked
uv run --locked robobench qualify --suite core
uv run --locked robobench assets
uv run --locked robobench qualify --suite physics
```

Avec les assets déjà en cache, la commande unique `uv run --locked robobench qualify` couvre les deux suites. Lancer `uv run --locked robobench missions` pour voir les consignes ou `uv run --locked robobench sim --scene challenge20 --seed 42` pour inspecter la chambre sous MuJoCo.

## Résultats et reprise

Le [registre des expériences](experiments/) contient les conclusions, les mesures par essai et des exemples d’erreurs illustrés. [Astra avec Codex](experiments/2026-12-19-astra/) réussit **88 essais sur 90** pour les dix missions v1 à la graine 42, avec trois niveaux d’assistance et trois efforts. Sur les 30 essais de chaque niveau, 30 se terminent par une réussite sans collision enregistrée en C, 17 en B et 14 en A. Chaque configuration a été exécutée une seule fois.

![Comparaison des trois efforts d’Astra avec Codex au niveau A](experiments/2026-12-19-astra/A/radar.svg)

- [Comprendre la notation v3.1 des 29 missions](docs/scores-v3.md) et [examiner les quatre essais du lot pilote](experiments/2026-12-19-pilote-v3-astra/)
- [Calculer les scores v2 sur vingt missions et douze axes](docs/scores-v2.md) ou [vérifier les scores historiques v1](docs/scores.md)
- [Reprendre avec Mistral par API ou Vibe Code par MCP](docs/reprise-mistral.md)
- [Exporter les observations en vidéo hors du dépôt](docs/videos.md)

## Voir le robot saisir un cube

Installer [UV](https://docs.astral.sh/uv/getting-started/installation/) puis exécuter depuis la racine du dépôt. UV sélectionne Python 3.12. La commande `assets` télécharge uniquement les modèles nécessaires depuis MuJoCo Menagerie et vérifie leur intégrité.

```sh
uv sync --locked
uv run robobench assets
uv run robobench demo
```

La démonstration autonome ferme la pince sur un cube de 5 cm, le lève de 20 cm, vérifie le contact des deux doigts pendant une seconde et le dépose 22 cm plus loin. Elle ne fait appel à aucun modèle IA. Ajouter `--headless` pour supprimer la fenêtre. Le répertoire affiché contient `pick-place.gif`, les captures, la trajectoire, les commandes et les mesures de `demo.json`. Le rendu des caméras nécessite toujours OpenGL.

## Commander le robot

Lancer le processus de simulation dans un premier terminal. Il reste actif indépendamment des clients.

```sh
uv run robobench sim --scene bench --seed 42 --level C
```

Après « Robobench ready », utiliser un deuxième terminal depuis le dépôt.

```sh
uv run robobench call get_robot_state
uv run robobench call get_lidar
uv run robobench call stop
```

Pour piloter la pince à partir d’une image, voir [l’exemple Python](docs/architecture.md) et [le guide MuJoCo](docs/mujoco.md). Fermer la fenêtre ou arrêter le processus avec Ctrl+C. Relancer avec la même graine pour reconstruire les conditions initiales.

| Scène | Montage | Expérience |
|---|---|---|
| `fixed` | Bras fixe et cube au sol | Prise, maintien et dépôt |
| `bench` | Plateforme différentielle et trois cubes | Localisation et empilage |
| `navigation` | Robot mobile et obstacles | Odométrie, rotation, LiDAR, arrêt sur collision |
| `room` | Pièce de 6 × 5 m, deux tables, chaises, étagère et six objets | Inventaire, transport, tri et adaptation |
| `challenge11` à `challenge17` | Banc avec contraintes, obstacles ou pile | Extraction, contrôle des contacts et dépôt |
| `challenge18` et `challenge19` | Bacs étiquetés sur le banc | Association et dépilement de cubes |
| `challenge20` | [Chambre avec huit objets du quotidien](docs/extension.md#la-chambre-finale) | Lire les étiquettes, dégager des objets sous le lit, sous un bureau et dans un casier, puis les ranger sans heurter les meubles |

## Connecter une IA

- **Client natif**. Configurer [Claude Code ou Codex via MCP](docs/agents.md). La commande `mcp` rejoint une simulation existante et `native` gère une mission instrumentée.
- **Boucle commune**. Choisir un [profil de modèle](docs/modeles.md) puis exécuter les mêmes outils avec le superviseur Python. Les réponses et le contexte sont gérés par RoboBench.

Pour essayer la prise du cube rouge avec GPT-6.3 Astra, vérifier que Codex CLI est connecté via ChatGPT et que le modèle est disponible. La commande envoie les observations au modèle hébergé et utilise le quota du compte. Elle démarre sa propre simulation MuJoCo, puis le juge enregistre son verdict. Voir [le protocole et ses limites](docs/agents.md#astra-avec-codex).

```sh
codex login status
uv run robobench missions
uv run robobench astra --mission 6 --seed 42 --level C --allow-remote
uv run robobench report --runs runs/astra --out reports/astra
```

Pour la boucle générique, les profils distants exigent `--allow-remote` et un plafond de requêtes par essai. Ce plafond ne fixe pas le coût. Vérifier le budget autorisé et la destination des images avant tout appel.

Les [vingt missions](docs/extension.md) partagent trois niveaux d’assistance. Le niveau A fournit le RGB et la proprioception, B ajoute la profondeur et C ajoute la géométrie 3D et le LiDAR. Les exports JSON, CSV et HTML distinguent les moteurs, les pinces et les orchestrations. Le juge utilise des traces privées et laisse les mesures inconnues à `null`.

Le [protocole de comparaison Sol et Astra](docs/extension.md#comparer-sol-et-astra) distingue l’effort demandé, l’assistance et la variante de scène. Les missions 11 à 20 requièrent MuJoCo et la graine 42 ou 43.

## Second moteur et tests

Après [installation séparée d’Isaac Sim](docs/isaac.md), configurer `ISAAC_ROOT`, exécuter `uv run robobench tutorial` puis `uv run robobench sim --engine isaac --scene fixed`. Le même sélecteur existe pour `bench` et `native`. Aucun basculement automatique entre simulateurs. L’export `uv run robobench export --scene room --seed 42 --out build/room-42.usda` produit le décor OpenUSD seul.

```sh
uv run robobench doctor
uv run pytest -m "not physics and not mujoco"
uv run pytest -m mujoco -rs
uv run ruff check
uv run ruff format --check
uv run mypy
```

Le marqueur historique `physics` est réservé aux trois essais NVIDIA. Les essais MuJoCo du robot utilisent le marqueur `mujoco`. Vérifier les tests ignorés avec `-rs`. Les tests logiciels incluent de petites scènes de caméra et des doublures de protocole identifiées.

Le code original est sous [licence MIT](LICENSE). Modèles robotiques, composants NVIDIA et modèles d’IA gardent leurs propres licences. Consulter [AGENTS.md](AGENTS.md) avant de contribuer. Le logiciel est conçu pour la simulation uniquement.
