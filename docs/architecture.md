# Architecture et critères d’acceptation

Le processus de simulation possède la scène, les contrôleurs et le pas de physique. Les clients utilisent des commandes JSON sur la boucle locale. Les appels s’exécutent en série sur le thread de simulation. Une demande d’arrêt doit pouvoir interrompre un mouvement en cours. Les modèles et le SDK MCP restent côté client.

| Jalon | Condition de passage |
|---|---|
| Installation | Verrou UV reproductible et matériel compatible avant essais physiques |
| Base fixe | Lever puis relâcher le cube avec la pince à contacts du tutoriel, sans liaison avec le cube |
| Base mobile | Translation et rotation par couple aux roues, odométrie comparée à la trajectoire, deux flux RGB-D et balayage LiDAR valides |
| Assemblage | Pas de basculement, de pénétration ni de mouvement simultané du bras et de la base, inerties et centre de masse contrôlés |
| API | Validation de type, repère, plage et niveau, délais et arrêt testés |
| MCP | Découverte stdio, image PNG et erreur structurée, essai en client natif |
| Modèles | Même catalogue d’outils, historique et consommation vérifiables, aucune clé journalisée |
| Missions | Réinitialisation par processus, juge privé, séries par graine et exports lisibles |
| Publication | Tests CPU, lint, typage, revue des fichiers suivis et limites publiées |

Les niveaux D (cartographie), E (perception spécialisée) et F (manipulation avancée) sont réservés. Aucun résultat de performance ne doit être déduit des tests logiciels.

## Frontières entre processus

```mermaid
flowchart LR
    H[Client natif] <-->|MCP stdio| M[mcp_server]
    P[Modèle] <-->|HTTP| A[providers et agent]
    A --> R[Robot]
    M --> R
    R <-->|JSON local| W[worker et Engine]
    W --> K[Contrôleurs et capteurs]
    K <--> S[MuJoCo]
    K <--> T[Kit et PhysX]
    W -->|trace privée| J[Juge]
    J --> F[Rapports]
```

Le dossier `src/robobench` contient les deux côtés du contrat. `api.py` et `ipc.py` utilisent la bibliothèque standard. Le superviseur lance `worker.py` dans un processus neuf et y charge uniquement le moteur choisi. Aucun service de stockage ni ordonnanceur n’est requis.

## Sélection du moteur

Les commandes `sim`, `bench` et `native` acceptent toutes `--engine`. Les clients `call` et `mcp` utilisent le moteur déjà en cours. Si un moteur manque ou refuse de démarrer, le programme signale une erreur sans changer de moteur.

| Option | Interpréteur du processus | Bras et pince | Préparation |
|---|---|---|---|
| `--engine mujoco` (par défaut) | Même Python UV que le superviseur | UR10e et Robotiq 2F-85 | `uv sync --locked` puis `uv run robobench assets` |
| `--engine isaac` | `python.bat` ou `python.sh` de la distribution NVIDIA | UR10e et Robotiq 2F-140 | Configurer [Isaac Sim 6.2](isaac.md) et `ISAAC_ROOT` |

Un chemin explicite `--isaac CHEMIN` sélectionne également Isaac Sim. La variable `ISAAC_ROOT` seule conserve MuJoCo par défaut. `uv run robobench demo --headless` lance la démonstration MuJoCo, tandis que `uv run robobench tutorial` lance celle de NVIDIA. Seul le processus NVIDIA instancie `SimulationApp`, avant d’importer `isaac/runtime.py`.

La couche de simulation expose `step`, `execute`, `snapshot`, `is_running`, `disturb` et `close`. Les quatre dernières méthodes restent privées. Le superviseur prélève une trace environ toutes les 0,1 s simulées, y compris au cours des mouvements. Au repos, le processus MuJoCo espace ses pas de 10 ms pour limiter la consommation CPU. Pendant une commande, le calcul peut progresser plus vite que le temps réel. Distinguer les durées simulées, la durée de mission et la durée totale de l’essai.

## API locale

Avec une simulation active au niveau C, exécuter ce code dans `uv run python`.

```python
from base64 import b64decode
from pathlib import Path
from robobench.api import Robot
from robobench.ipc import Client, RobotError

robot = Robot(Client(timeout=45), level="C")
try:
    observation = robot.observe("mast")
    Path("mast.png").write_bytes(b64decode(observation["image"]))
    print(robot.get_depth_at_pixel("mast", 320, 240))
    print(robot.get_point_in_robot_frame("mast", 320, 240))
    print(robot.get_robot_state())
except RobotError as error:
    print(error)
finally:
    robot.stop()
```

Les autres méthodes sont `get_lidar()`, `get_odometry()`, `move_forward(distance)`, `move_backward(distance)`, `rotate(angle)`, `move_arm(x, y, z, orientation, frame)`, `move_arm_to_pose(name)`, `open_gripper()` et `close_gripper()`. Une translation vaut entre 1 mm et 2 m. Un virage vaut au plus π radians en valeur absolue. La validation s’effectue avant l’envoi puis à la réception. Les noms de posture sont `stow` et `home`. Les positions sont en mètres et les quaternions suivent l’ordre `[w, x, y, z]`. L’axe X du robot pointe vers l’avant, Y vers la gauche et Z vers le haut.

## Délais et isolation

Chaque connexion TCP à 127.0.0.1 transporte une ligne JSON de commande et une réponse du même identifiant. Le port de développement est 48561. En expérience, le système attribue un port libre et le superviseur crée un secret aléatoire par processus, absent des journaux. Le client et le serveur utilisent l’horloge monotone du même ordinateur. La taille d’une commande est bornée à 32 Kio. Les commandes simultanées sont refusées avec `BUSY`, sauf `stop` qui signale l’annulation du mouvement puis commande le freinage. Une échéance expirée interrompt la commande au prochain pas coopératif. Une perte de connexion seule ne freine pas immédiatement le robot. En cas d’incertitude, envoyer `stop` puis vérifier l’état avant tout nouvel ordre. Aucune commande de mouvement n’est rejouée automatiquement.

L’expérience générique forme des tours complets avec le message système, la mission, le PNG initial et les huit derniers tours. Le budget inclut les appels invalides. La boucle refuse les lots d’actions, réserve la soumission finale et réessaie au plus deux fois une requête de modèle transitoirement indisponible. Les reprises consomment le quota de requêtes. Le temps simulé continue pendant les appels réseau. Après soumission, le moteur laisse évoluer la scène pendant au moins 0,65 s simulée avant le verdict. La mission 10 déclenche une impulsion après la trentième commande reçue par le moteur.

## Traces

Chaque dossier de campagne comprend `config.json` (paramètres et outils), `events.jsonl` (décisions accessibles, délais ou erreurs), `tools.jsonl` et `frame-*.png` (commandes exécutées et observations), `truth.jsonl` (poses, contacts et collisions privés), `engine.log` et `result.json`. Les fichiers sont créés à la première écriture. Les données de conversation propres à l’hôte natif restent sous son contrôle. Le juge lit la trace après arrêt du moteur. Le mode de développement conserve des observations et des traces sans produire de score. Garder les sorties privées, même pour une campagne locale.

Le couple `engine` et `gripper` figure dans la configuration du simulateur et les résultats des deux orchestrations. Les exports JSON, CSV et HTML séparent les groupes par moteur et par pince. Les anciens résultats sans ces métadonnées portent la mention `unknown` pour chaque champ absent. Les différences de cinématique, de contact et d’image entre moteurs peuvent influencer les décisions du modèle. Comparer d’abord des séries qui partagent le même moteur et la même pince.
