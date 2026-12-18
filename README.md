# RoboBench · Robotics Playground

RoboBench mesure ce qu’un modèle multimodal généraliste peut faire aux commandes d’un robot mobile manipulateur. Le modèle choisit les actions, le contrôleur pilote les moteurs et un juge indépendant analyse les trajectoires et les contacts. Le projet cible Windows et Linux. Les essais physiques ont été effectués sous Windows 11.

**MuJoCo est le moteur par défaut.** Le robot utilise un bras UR10e à six axes et une pince Robotiq 2F-85. Isaac Sim 6.2 reste disponible comme second moteur avec la 2F-140. Le [journal de qualification](docs/suivi.md) sépare les essais de physique, les tests de clients et les résultats de modèles.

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

## Connecter une IA

- **Client natif**. Configurer [Claude Code ou Codex via MCP](docs/agents.md). La commande `mcp` rejoint une simulation existante et `native` gère une mission instrumentée.
- **Boucle commune**. Choisir un [profil de modèle](docs/modeles.md) puis exécuter les mêmes outils avec le superviseur Python. Les réponses et le contexte sont gérés par RoboBench.

```sh
uv run robobench missions
uv run python -m robobench.providers local
uv run robobench bench --profiles local --missions 1 2 --repeat 3 --seed 42 --level B
uv run robobench report --runs runs --out reports
```

Cet exemple suppose un serveur de vision local déjà démarré sur le port 8000, avec l’alias `local-vision`. Une [recette pour Qwen et llama.cpp](docs/mujoco.md#premiers-essais-avec-un-modèle-local) est disponible. Les profils distants exigent `--allow-remote` et un plafond de requêtes par essai. Ce plafond ne fixe pas le coût. Vérifier le budget autorisé et la destination des images avant tout appel.

Les [dix missions](docs/science.md) partagent trois niveaux d’assistance. Le niveau A fournit le RGB et la proprioception, B ajoute la profondeur et C ajoute la géométrie 3D et le LiDAR. Les exports JSON, CSV et HTML distinguent les moteurs, les pinces et les orchestrations. Le juge utilise des traces privées et laisse les mesures inconnues à `null`.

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
