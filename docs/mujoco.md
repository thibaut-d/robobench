# MuJoCo · Guide de qualification

## Installation

Le moteur par défaut utilise MuJoCo 4.2.0 et Python 3.12. Exécuter `uv sync --locked` puis `uv run robobench assets`. Le téléchargement concerne 32 fichiers de [MuJoCo Menagerie, révision c78175e](https://github.com/google-deepmind/mujoco_menagerie/tree/c78175e250ba36b0c131b8886bdce64eb77bb22a). L’[UR10e](https://github.com/google-deepmind/mujoco_menagerie/blob/c78175e250ba36b0c131b8886bdce64eb77bb22a/universal_robots_ur10e/LICENSE) est sous BSD-3-Clause et la [2F-85](https://github.com/google-deepmind/mujoco_menagerie/blob/c78175e250ba36b0c131b8886bdce64eb77bb22a/robotiq_2f85/LICENSE) sous BSD-2-Clause. Leurs licences accompagnent les fichiers dans le cache. Aucun maillage robotique n’est versionné ici.

Le cache est dans `~/.cache/robobench` par défaut. Pour changer de disque, définir `ROBOBENCH_CACHE` dans le terminal qui télécharge les fichiers et dans celui du simulateur. La commande de préparation affiche le dossier et vérifie les empreintes SHA-256. En cas d’interruption, relancer la même commande. Les chargements suivants vérifient les fichiers sans accéder au réseau.

Sous Windows, le rendu hors écran a été testé avec OpenGL. Sous Linux sans serveur graphique, essayer `export MUJOCO_GL=egl` avec des pilotes EGL fonctionnels, ou `osmesa` si la bibliothèque correspondante est installée. Les tests de mouvement sans acquisition d’image n’initialisent aucun moteur de rendu en mode headless. La démonstration enregistre toujours des images. Linux reste à qualifier.

## Prise sur base fixe

```sh
uv run robobench demo --headless
uv run pytest -m mujoco -rs
```

La commande de démonstration utilise des cibles programmées dans une scène fixe connue. Le fichier `demo.json` indique l’erreur euclidienne par rapport au centre cible et le maintien bilatéral. Les coordonnées du cube servent au contrôle de réussite privé. Le GIF est un enregistrement de la caméra d’inspection à dix images par seconde simulée. Cette vue n’est pas accessible par l’API robotique.

Le bras est assemblé au poignet avec les deux mécanismes à quatre barres, le tendon et les contraintes internes du modèle de pince. Chaque objet manipulable possède un joint libre. Aucune liaison de préhension ne relie la pince à un objet. L’ouverture et la fermeture suivent une rampe de commande de 0 à 255 ou l’inverse. Le contact avec les deux patins est mesuré séparément dans le champ privé `bilateral`. La pression ou la force de serrage réelles n’ont pas été étalonnées.

La cinématique inverse interpole le centre de prise et l’orientation puis résout les points intermédiaires par jacobien amorti dans un état de travail séparé. Les références articulaires interpolées sont bornées à 0,8 rad/s. Les servomoteurs reçoivent une compensation des efforts de biais. Seules les conditions initiales fixent directement les angles du bras dans l’état physique. La commande `move_arm` emploie les mètres, le quaternion `[w,x,y,z]` et le repère du robot ou celui de départ estimé par odométrie. Pour viser vers le bas, utiliser `[0,0,1,0]`. Le site de prise nominal est placé à 138 mm du repère de la paume.

## Base mobile et perception

La base de 80 × 59 × 50 cm utilise deux roues motrices de rayon 12 cm et deux appuis sphériques libres. La voie vaut 53 cm. Le moteur intègre cinq pas de 2 ms par pas de commande. L’odométrie est calculée à partir des rotations des roues. La posture `stow` est requise pour la conduite, y compris avec un objet saisi. Le contrôleur vérifie la vitesse des roues et du châssis avant et pendant les manipulations. Les commandes s’interrompent en cas de nouveau contact inattendu, de dérive excessive, de dépassement des limites ou d’annulation. Le contrôleur ne planifie pas d’évitement.

La vérification de stabilité calcule le centre de masse du robot et sa marge dans le polygone des appuis. La marge de sécurité statique est fixée à 3 cm. Les objets saisis sont exclus du calcul statique. Le contrôle dynamique coupe la commande si l’inclinaison dépasse 0,15 rad. Ces paramètres sont des hypothèses de simulation.

Les deux caméras utilisent 640 × 480 pixels avec environ 320 pixels de focale. La caméra du mât est à 1,40 m. Le poignet porte la seconde. Chaque observation produit une image RGB et une carte de profondeur axiale avant tout déplacement suivant. Le niveau d’assistance détermine quelles requêtes de lecture sont autorisées. Les lectures de pixels se réfèrent à la dernière image de la caméra demandée. Le LiDAR de la base émet 180 rayons horizontaux espacés de 2° à 32 cm de hauteur sur une portée de 8 m. Les capteurs sont idéalisés, sans bruit ni distorsion.

### Reproduire une prise guidée par la profondeur

Lancer `uv run robobench sim --scene bench --seed 42 --level C --headless`. Dans un deuxième terminal, exécuter ce code avec `uv run python` sur une scène neuve. Le pixel a été choisi manuellement sur la face supérieure du cube de la graine 42. Ce test n’est valable que pour cette vue initiale.

```python
from robobench.api import Robot
from robobench.ipc import Client

r = Robot(Client())
r.observe("mast")
x, y, z = r.get_point_in_robot_frame("mast", 215, 319)["point"]
centre = z - 0.025
r.move_arm(x, y, centre + 0.15, [0, 0, 1, 0], "robot")
r.move_arm(x, y, centre, [0, 0, 1, 0], "robot")
r.close_gripper()
r.move_arm(x, y, centre + 0.15, [0, 0, 1, 0], "robot")
```

Les scénarios de régression de `tests/test_mj_tasks.py` accèdent volontairement aux positions privées pour éprouver l’actionnement, le transport et les critères de réussite. Ces scripts ne sont exposés ni à MCP ni à la boucle générique et leurs résultats ne figurent pas dans les rapports IA.

## Premiers essais avec un modèle local

Le profil `qwen` attend un serveur local de type Chat Completions sur le port 19856. Pour reproduire la configuration du premier essai, préparer la version CPU de [llama.cpp b13467](https://github.com/ggml-org/llama.cpp/releases/tag/b13467), les [poids quantifiés et leur projecteur multimodal](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/tree/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0) dans un répertoire local. Vérifier leurs licences et leurs empreintes. Depuis ce répertoire, exécuter le serveur au premier plan, en adaptant son chemin si nécessaire.

```sh
llama-server -m Qwen3.5-0.8B-Q4_K_M.gguf --mmproj mmproj-F16.gguf --alias Qwen3.5-0.8B-Q4_K_M -c 8192 -np 1 -t 5 --host 127.0.0.1 --port 19856 --no-webui --reasoning off --jinja --temp 0 --seed 42
```

Dans un autre terminal, depuis la racine du dépôt, contrôler l’alias puis démarrer une série courte avec trois appels du modèle par essai au maximum.

```sh
uv run python -m robobench.providers qwen
uv run robobench bench --profiles qwen --missions 2 5 --seed 42 --repeat 2 --level C --max-requests 3 --runs runs/vision
uv run robobench report --runs runs/vision --out reports/qwen
```

Arrêter ensuite le serveur local avec Ctrl+C. La limite du contexte de ce petit modèle peut être atteinte rapidement avec plusieurs images. Utiliser des dossiers différents pour des budgets différents. Les tarifs et la consommation électrique ne sont pas déduits des temps de calcul.
