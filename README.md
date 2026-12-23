# RoboBench · Robotics Playground

[Site RoboBench](https://thibaut-d.github.io/robobench/) · [Missions](https://thibaut-d.github.io/robobench/#missions) · [34 références à ×3](https://thibaut-d.github.io/robobench/#videos/references) · [Résultats et profils](https://thibaut-d.github.io/robobench/#resultats) · [Vidéothèque](https://thibaut-d.github.io/robobench/#videos) · [Méthodologie](https://thibaut-d.github.io/robobench/#methode)

**Nouveaux exercices hors classement** · [31 · Bloc fragile](https://thibaut-d.github.io/robobench/#mission/31) · [32 · Classement par souplesse](https://thibaut-d.github.io/robobench/#mission/32) · [33 · Déballage électronique](https://thibaut-d.github.io/robobench/#mission/33) · [34 · Tri sur convoyeur](https://thibaut-d.github.io/robobench/#mission/34)

Pour consulter la version locale avec les films, après `uv sync --locked`, exécuter
`uv run --locked python -m robobench.showcase` puis ouvrir
`reports/site-local/index.html`. Les vidéos disponibles dépendent des fichiers
locaux. Le [guide de génération](docs/site.md) précise les sources utilisées.

RoboBench mesure ce qu’un modèle multimodal généraliste peut faire aux commandes d’un robot mobile manipulateur. Le modèle choisit les actions, le contrôleur pilote les moteurs et un juge indépendant analyse les trajectoires et les contacts. Le projet cible Windows et Linux. Les essais physiques ont été effectués sous Windows 11.

**MuJoCo est le moteur par défaut.** Le robot utilise un bras UR10e à six axes et une pince Robotiq 2F-85. Isaac Sim 6.2 reste disponible comme second moteur avec la 2F-140. Le [journal de qualification](docs/suivi.md) sépare les essais de physique, les tests de clients et les résultats de modèles.

## Tester le benchmark sans IA

Le [banc de préhension à effort régulé](docs/prehension.md) teste cinq
volumes élastiques sur un poste fixe. Il reste hors classement. Pour
enregistrer un passage, utiliser un dossier neuf avec
`uv run --locked python -m robobench.softbench.record reports/mon-banc`.

La [mission 30 de désherbage sélectif](docs/desherbage.md) dispose d’une
[vidéo de référence à trois vues](https://thibaut-d.github.io/robobench/#mission/30).
Le [parcours standard](docs/v43.md) comprend les missions 1 à 29.
Le désherbage, les [trois exercices de préhension](docs/parcours-souple.md)
et le [tri sur convoyeur](docs/tri-souple.md) portent le catalogue à
34 missions. Ces cinq pilotes restent hors classement.

Après installation des assets, afficher les consignes et vérifier les
parcours sans modèle avec les commandes suivantes.

```sh
uv run --locked robobench missions
uv run --locked robobench reference --mission 24 27 29 --seed 42 --images
uv run --locked robobench reference --mission 30 31 32 33 34 --seed 42 --images
```

La commande `reference` choisit automatiquement le parcours standard pour
les exercices 20 à 22 et 24 à 29, et le parcours pilote pour les missions
30 à 34. Les deux groupes se lancent séparément. La [procédure de
capture](docs/site.md) couvre aussi les missions 1 à 19 et 23.

Depuis la racine du dépôt avec UV, ces commandes exécutent des contrôles logiciels et des parcours physiques scriptés. Elles ne contactent aucun modèle. Les téléchargements concernent les dépendances Python et les assets du robot.

```sh
uv sync --locked
uv run --locked robobench qualify --suite core
uv run --locked robobench assets
uv run --locked robobench qualify --suite physics
```

Avec les assets déjà en cache, la commande unique `uv run --locked robobench qualify` couvre les deux suites. Lancer `uv run --locked robobench missions` pour voir les consignes ou `uv run --locked robobench sim --scene challenge20 --seed 42` pour inspecter la chambre sous MuJoCo.

## Résultats et reprise

Le [registre des expériences](experiments/) est réservé aux séries du
protocole actif. Les références démontrent la faisabilité physique des
missions. Elles restent séparées des mesures de performance des modèles.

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

Le [protocole de comparaison Sol et Astra](docs/extension.md#comparer-sol-et-astra) distingue l’effort demandé, l’assistance et la variante de scène. Le parcours standard utilise MuJoCo et une graine unique, 42 ou 43.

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
