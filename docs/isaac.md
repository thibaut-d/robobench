# Isaac Sim et qualification du robot

## Distribution visée

Au 18 décembre 2026, [la documentation courante](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html) décrit Isaac Sim 6.3. Ce projet cible précisément la **distribution standalone 6.2.0 x86-64** du [tutoriel UR10e avec pince Robotiq 2F-140](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/robot_setup_tutorials/tutorial_pickplace_example.html). La compatibilité avec 6.3 reste à qualifier.

NVIDIA indique pour [6.2](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/requirements.html) Windows 11 ou Ubuntu 22.04/24.04, 32 Go de RAM, SSD de 50 Go et RTX 4080 avec 16 Go de VRAM au minimum. Les pilotes testés sont 595.97 sous Windows et 595.58.03 sous Linux. Prévoir aussi de la place pour les caches. Installer la [distribution NVIDIA](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html) selon ses conditions, lancer le vérificateur de compatibilité et effectuer un premier démarrage. Contrôler l'accès aux [assets en ligne ou locaux](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/accessing_assets.html).

Définir `$env:ISAAC_ROOT = 'C:\isaacsim'` dans PowerShell ou `export ISAAC_ROOT="$HOME/isaacsim"` sous Linux. Le répertoire désigné contient directement `python.bat` ou `python.sh`. Le simulateur utilise [Python 3.12](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_python.html) et les bibliothèques de Kit. Le processus de pilotage utilise UV. Ne pas injecter le paquet PyPI `usd-core` dans Kit.

## Ordre des essais

Depuis la racine du dépôt, après `uv sync`, exécuter chaque étape sur une machine compatible. Les trois tests physiques lancent chacun un processus indépendant. Arrêter au premier échec avant de lancer une campagne.

1. `uv run pytest -x -s tests/test_isaac.py -m physics -k tutorial` lance le [script NVIDIA fourni](https://github.com/isaac-sim/IsaacSim/blob/v6.2.0/source/standalone_examples/tutorials/manipulation/tutorial_9_pick_place_cumotion.py) avec `--headless --test`. Le script contrôle la distance finale du cube à la cible, tolérance 5 cm. Par défaut, la description cinématique cuMotion est celle de l'UR10, l’USD celle de l’UR10e du tutoriel. Pour la variante PINK, lancer `uv run python -m robobench.isaac.tutorial "$env:ISAAC_ROOT" --controller pink` sous PowerShell ou remplacer la variable par `"$ISAAC_ROOT"` sous Linux.
2. `uv run pytest -x -s tests/test_isaac.py -m physics -k fixed` utilise le contrôleur du projet sur base fixe. La scène reproduit le cube de 5 cm à (0,50 m, 0, 0,025 m). Le test exige une levée avec contact à une hauteur supérieure ou égale à 15 cm puis un dépôt à moins de 5 cm du point visé.
3. `uv run pytest -x -s tests/test_isaac.py -m physics -k navigation` vérifie la dérive au repos, les caméras, le balayage, un déplacement de 40 cm avec erreur maximale de 8 cm et un virage de 0,6 rad avec erreur maximale de 0,2 rad. Les deux tests du projet rejettent tout contact imprévu comptabilisé.
4. Avant les mesures, examiner en interface graphique les scènes bench et room. Vérifier les trajectoires, les efforts, les doigts, la stabilité avec charge, les collisions internes, la synchronisation RGB-D et la sensibilité aux frottements. Refaire les mesures sur plusieurs graines. Conserver les erreurs et les journaux du processus.

Les tests marqués `physics` sont **ignorés si ISAAC_ROOT est absent**. Leur absence de résultat ne prouve rien sur le fonctionnement du robot.

## Assemblage

[Le catalogue des robots à roues](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_robots_wheeled.html) référence notamment Nova Carter, Carter et iw.hub. [Les manipulateurs mobiles](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_robots_mobile_manipulator.html) incluent Ridgeback avec UR5 ou Franka. Aucun de ces assemblages ne fournit directement le couple bras et pince retenu. Pour contrôler le gabarit et les inerties, le premier châssis est construit en OpenUSD. La capacité de charge des alternatives reste à étudier.

Le montage mobile remplace l'ancrage mondial du bras par une liaison fixe avec le châssis, à 50 cm du sol. Le robot constitue une seule articulation flottante. Plateforme de 80 × 59 × 50 cm, entraxe longitudinal de 48 cm, voie de 53 cm, quatre roues de rayon 12 cm. La masse de l'ensemble plateau et mât est fixée à 115 kg, celle de chaque roue à 3 kg. Ce sont des hypothèses de conception. PhysX calcule les inerties de ces formes à partir de leur géométrie. Le bras et la pince conservent leurs données NVIDIA.

`Rig.verify()` vérifie masses positives, tenseurs d'inertie définis positifs et projection du centre de masse avec marge statique de 3 cm dans le rectangle des roues. Ce calcul exclut les objets saisis. Une inclinaison de plus de 0,15 rad interrompt la simulation mobile. Les auto-collisions de l'articulation restent désactivées comme sur l'asset d'origine. Le contrôle réactif des [contacts](https://docs.omniverse.nvidia.com/kit/docs/omni_physics/latest/extensions/runtime/source/omni.physx/docs/dev_guide/contact_reports.html) compte les débuts de contact du robot sauf roues au sol et interactions pince-objet. Les contacts pince-objet alimentent séparément le journal privé. Ce décompte n'est ni un nombre d'accidents distincts ni une mesure d'effort.

## Commandes et repères

- Base différentielle à quatre roues motrices avec glissement latéral. Les consignes de vitesse passent par les articulations des roues. L'odométrie intègre les vitesses mesurées. Le virage est particulièrement sensible au glissement. La base exige la posture `stow`. La manipulation exige des roues pratiquement immobiles.
- L'IK différentielle utilise le jacobien PhysX du lien de base de la pince, une pseudo-inverse amortie, des limites d'articulation et une vitesse de référence plafonnée à 0,8 rad/s. Le contrôleur ne planifie pas de contournement. Demander des points intermédiaires dégagés. La pince reçoit une consigne de 0 ou 0,5 rad sur `finger_joint`. Une commande de fermeture terminée ne garantit pas la prise.
- `robot` a pour origine le centre au sol de la plateforme, X avant, Y gauche et Z haut. `world` est le repère initial estimé par odométrie. Les positions représentent le centre de prise nominal à 18,5 cm sur +Z du lien de base de la pince. Le quaternion [0, 0, 1, 0] vise verticalement vers le bas. Cet offset doit être étalonné.
- Les [caméras RTX](https://github.com/isaac-sim/IsaacSim/blob/v6.2.0/source/standalone_examples/api/isaacsim.sensors.experimental.rtx/create_camera_basic.py) produisent 640 × 480 pixels, focale nominale 320 pixels. La caméra du mât est à 1,40 m, la seconde est solidaire de la pince. La profondeur axiale et le point 3D se rapportent à la dernière image observée avec cette caméra. Réobserver après mouvement. Vérifier le retard de rendu en conditions dynamiques.
- Le LiDAR 2D idéal utilise 180 [rayons PhysX](https://docs.omniverse.nvidia.com/kit/docs/omni_physics/latest/extensions/runtime/source/omni.physx/docs/dev_guide/scene_queries.html) espacés de 2° depuis X vers Y, hauteur 32 cm, portée 8 m. Il ignore les propres colliders du robot et mesure la géométrie de collision.

## État de validation

La composition USD fixe et mobile a été contrôlée hors ligne avec OpenUSD après lecture temporaire des couches publiques NVIDIA 6.2. Les chemins des joints, la racine d'articulation, les corps rigides et l'attache de pince ont été inspectés. Les tests CPU couvrent le châssis, l'odométrie, les calculs d'IK, les garde-fous sur les masses et les calculs de caméra. **Aucun démarrage de Kit, rendu RTX, essai PhysX ou résultat de manipulation n'est validé à ce stade.** Les seuils de qualification sont des objectifs. Les assets NVIDIA ne sont pas inclus.
