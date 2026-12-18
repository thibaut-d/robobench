# RoboBench · Robotics Playground

Comparer des modèles multimodaux généralistes aux commandes d’un manipulateur mobile dans NVIDIA Isaac Sim. Le modèle choisit les actions à partir des capteurs. Les contrôleurs exécutent les trajectoires. Un juge indépendant mesure le résultat dans le simulateur.

**État expérimental.** Les tests CPU, la génération OpenUSD et la connexion MCP ont été exercés sous Windows. La prise physique sur base fixe, la mobilité, la stabilité et les mesures RGB-D restent à qualifier sur GPU. Aucun score de modèle n’est publié.

## Démarrer sans GPU

Installer [UV](https://docs.astral.sh/uv/getting-started/installation/) et ouvrir un terminal à la racine du dépôt. UV sélectionne Python 3.12.

```sh
uv sync --locked
uv run robobench doctor
uv run robobench missions
uv run robobench export --scene room --seed 42 --out build/room-42.usda
uv run pytest -m "not physics"
uv run ruff check
uv run ruff format --check
uv run mypy
```

L’export contient le décor, les corps rigides et les collisions de la scène, sans robot ni simulation. Choisir un nouveau nom à chaque export. Les tests de communication emploient des doublures identifiées. Il n’existe aucun remplacement automatique d’Isaac par une doublure.

## Qualifier le robot

Utiliser la [distribution standalone NVIDIA Isaac Sim 6.2.0](docs/isaac.md) sur Windows 11 ou Ubuntu 22.04/24.04. Prévoir au minimum 32 Go de RAM, 50 Go de SSD et une RTX 4080 avec 16 Go de VRAM selon NVIDIA. Les assets du constructeur restent externes au dépôt.

Dans PowerShell, utiliser `$env:ISAAC_ROOT = 'C:\isaacsim'`. Sous Linux, utiliser `export ISAAC_ROOT="$HOME/isaacsim"`. Adapter le chemin à l’installation. Le répertoire contient le lanceur Python de NVIDIA. Effectuer le premier démarrage interactif et vérifier les conditions de licence avant les essais.

```sh
uv run robobench tutorial
uv run pytest -x -s -m physics
uv run robobench sim --scene fixed --level C
```

Le premier appel reproduit le test NVIDIA cuMotion du bras UR10e avec pince Robotiq 2F-140. Le deuxième rejoue ce test, puis lance le contrôleur du projet sur base fixe et les essais de navigation. Sans `ISAAC_ROOT`, pytest ignore ces tests. **Vérifier leur exécution effective avant toute campagne.**

La simulation continue entre les appels. Dans un second terminal, exécuter `uv run robobench call get_robot_state` ou `uv run robobench call stop`. Arrêter le processus avec Ctrl+C ou fermer Kit. Pour réinitialiser, relancer avec la même scène et la même graine.

| Scène | Montage | Usage |
|---|---|---|
| `fixed` | UR10e fixe, pince, cube au sol | Tester la manipulation élémentaire |
| `bench` | Base différentielle, banc à trois cubes | Localiser, saisir, empiler |
| `navigation` | Robot complet et obstacles | Mesurer la dérive des roues et les distances |
| `room` | Pièce de 6 × 5 m et mobilier procédural | Explorer, transporter, trier et réagir à un déplacement |

## Expérimenter

**Mode A · Client MCP.** Lancer `uv run robobench mcp --level C` via un client stdio connecté à la simulation ou choisir `native` pour une mission instrumentée. Voir [Claude Code, Codex et MHS](docs/agents.md). Les résultats de ces clients incluent les décisions de leur propre orchestration.

**Mode B · Boucle commune.** Configurer [un modèle multimodal](docs/modeles.md) puis utiliser les [missions et critères](docs/science.md). Exemple avec un serveur local vLLM déjà opérationnel, sans clé, après validation physique. Chaque essai démarre son propre processus Kit.

```sh
uv run python -m robobench.providers local
uv run robobench bench --profiles local --missions 1 2 --repeat 3 --seed 42 --level B
uv run robobench report --runs runs --out reports
```

Les trois graines sont 42, 43 et 44 pour chaque mission. Pour les profils externes, la CLI exige une activation explicite et un plafond de requêtes par essai. Un plafond en requêtes ne fixe pas le montant facturable. N’utiliser que des budgets autorisés et vérifier la destination des images.

Les niveaux A, B et C ajoutent progressivement la profondeur et la géométrie 3D à la vision RGB. Les rapports `comparison.json`, `comparison.csv` et `comparison.html` distinguent modèle, fournisseur, orchestration, mission et niveau. Les mesures indisponibles restent absentes des moyennes.

## Pour contribuer

- [Architecture, API Python et critères de passage](docs/architecture.md)
- [Robot, installation et essais physiques](docs/isaac.md)
- [Protocole scientifique](docs/science.md) et [connecteurs](docs/modeles.md)
- [Travaux réalisés et suite des validations](docs/suivi.md)
- [Instructions pour les contributions assistées](AGENTS.md)

Le code original est distribué sous [licence MIT](LICENSE). Les composants NVIDIA, les modèles et les services tiers conservent leurs propres licences. Ce projet est destiné aux robots simulés.
