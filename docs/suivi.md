# Journal de reprise · 18 décembre 2026

## Environnement et portée

Les mesures ci-dessous proviennent d’un PC Windows 11 avec Intel Core i7-11800H, 32 Go de RAM et RTX 3060 Laptop 6 Go, pilote 528.92. UV 0.11.8 a installé Python 3.12.13 et MuJoCo 4.2.0. Les essais utilisent le solveur CPU et le rendu OpenGL. Aucun changement de pilote. Linux et les autres GPU restent à qualifier.

Les tests avec opérateur scripté servent à vérifier les mécanismes physiques. Seuls les appels aux modèles, avec une mission et un juge indépendant, donnent un résultat d’IA. Les parcours en coordonnées connues ne sont pas des compétences accessibles aux agents.

La suite complète a donné 109 tests réussis et 3 tests Isaac Sim ignorés en 91,41 s. Ruff, le contrôle du format et mypy ont réussi. Une installation isolée de la roue Python a chargé la scène fixe et avancé la simulation de 0,5 s.

## Qualification MuJoCo

| Essai | Observation |
|---|---|
| Démonstration sur base fixe | Avec fenêtre et hors écran, maintien bilatéral du cube pendant 1 s à 22,4 cm de hauteur, déplacement latéral de 22 cm, erreur de dépôt de 0,80 mm |
| Caméras et géométrie | Deux PNG 640 × 480 et cartes de profondeur. Prise à partir d’un pixel choisi manuellement, cube levé de 15 cm sur le banc, graine 42 |
| Mobilité | 39,8 cm au sol pour 40 cm commandés. Cap de 0,592 rad pour 0,600 demandé. Arrêt sur obstacle et glissement mesuré par rapport aux roues |
| Assemblage | Masse d’environ 156,75 kg dans le modèle numérique, marge statique d’environ 17,8 cm en posture repliée. Contrôle du centre de masse et des inerties |
| Empilage | Sur la graine 42, les trois cubes ont formé une tour avec un décalage horizontal maximal inférieur à 1 mm |
| Transport | Cube levé de plus de 20 cm, posture repliée, recul, demi-tour, avance et dépôt sur la table opposée. Les deux doigts restent en contact pendant le trajet |
| Tri | Trois cubes dans leurs bandes cibles, sans contact résiduel avec la pince |
| Perturbation | Impulsion appliquée au 30e appel, déplacement mesuré de 7,5 cm sur la graine 42 |
| MCP scripté | Mission 4, mouvement de 60 cm demandé par stdio, arrêt à environ 65 cm du bord et verdict positif du juge |

Reproduire ces contrôles avec `uv run robobench assets`, `uv run robobench demo --headless` et `uv run pytest -m mujoco -rs`. Les fichiers de contrôle sont dans `tests/test_mj_tasks.py`, `tests/test_mj_sensors.py`, `tests/test_mobile.py`, `tests/test_engines.py` et `tests/test_mcp_mujoco.py`. Les tests de la plateforme seule vérifient également que les roues ne propulsent pas la base dans le vide.

## GPT-6.3 Astra dans Codex

Deux essais de développement sur la mission 6, avec Codex CLI 0.177.3 connecté à ChatGPT et MuJoCo en niveau C. Après un premier démarrage annulé avant la mission faute d’approbation interactive, le lanceur a limité l’approbation des appels au serveur de simulation éphémère. Le modèle a sélectionné ses pixels, utilisé les mesures 3D et piloté le bras et la pince. Le juge a vérifié la levée, la stabilité et le contact sur la dernière demi-seconde. La graine détermine la disposition des cubes, sans garantir les mêmes décisions du modèle.

| Graine | Levée minimale finale | Actions | Temps de mission | Temps simulé | Collisions | Verdict |
|---|---:|---:|---:|---:|---:|---|
| 42 | 16,87 cm | 18 | 35,38 s | 23,69 s | 0 | Réussite |
| 43 | 15,98 cm | 18 | 42,09 s | 28,06 s | 0 | Réussite |

Les positions latérales commandées à la prise ont été respectivement +20,7 et −26,5 cm. Les deux traces montrent un maintien par les deux doigts. Pour le premier essai, la réponse et les compteurs de Codex ont été retranscrits à partir de la sortie du client. Le [lanceur final](agents.md#astra-avec-codex) les a enregistrés automatiquement au second essai. Ces résultats portent sur le couple Codex et Astra. La boucle générique OpenAI reste à qualifier. Deux essais ne permettent pas d’estimer le taux de réussite général.

## Autres essais de clients et de modèles

- **Claude Code** a utilisé une configuration éphémère, le serveur local llama.cpp et Qwen3.5-0.8B. Sur consigne explicite, le client a appelé `move_arm_to_pose` avec `home` sur la simulation fixe. Cet essai ne mesure pas un modèle Claude.
- **Codex** a obtenu un PNG 640 × 480 et déplacé le bras en posture `home` par les appels directs `mcpServer/tool/call` du serveur d’application. Le test distinct de `codex exec` avec le même petit modèle local a échoué. Le serveur llama.cpp a rejeté l’ordre des messages système et signalé des outils de type namespace non pris en charge. La boucle autonome Codex avec ce modèle reste à qualifier.
- **Boucle générique**. Quatre essais locaux avec Qwen3.5-0.8B Q4_K_M et son projecteur F16, niveau C, graines 42 et 43. Avec une limite de trois requêtes par essai, le modèle a donné deux comptages incorrects en mission 2. Il a épuisé les deux budgets en mission 5. La chaîne a bien traité des appels d’outils, des observations et des erreurs. Cet échantillon ne permet pas de classer les modèles.
- **Série à huit requêtes maximum**. Avec le même modèle, niveau C et graine 42, la localisation du cube a donné une erreur de 29,3 cm après quatre requêtes. En navigation, le contrôleur a refusé les commandes du bras dont l’orientation était invalide. L’attente du modèle a atteint le délai maximal de la mission après 240 s. Le rapport classe cette tentative sans verdict (`provider_error`). Sur les deux séries, cinq essais ont été évalués, aucun n’a réussi et un sixième reste sans verdict.
- Les autres connecteurs sont exercés sur réponses HTTP synthétiques. Aucune campagne d’inférence payante. Les coûts extrapolés affichés par un hôte pour un modèle local ne sont pas interprétés comme des dépenses.

## Second moteur

Le matériel et l’espace disponible sont sous les exigences publiées pour Isaac Sim 6.2. Les trois essais NVIDIA restent ignorés sur cette machine. La composition des références UR10e a été inspectée avec OpenUSD, sans rendu RTX ni pas PhysX. Sur une machine compatible, suivre [la qualification NVIDIA](isaac.md) en commençant par le tutoriel officiel en base fixe et la pince 2F-140. Le comportement des deux pinces et les résultats des deux moteurs ne sont pas interchangeables.

## Suite

1. Étendre les contrôles physiques à plusieurs graines et varier les masses, le frottement et les trajectoires. Examiner les limites de portée et les collisions lors d’approches non programmées.
2. Évaluer d’autres modèles de vision avec le même budget et le même contexte. Vérifier la robustesse aux changements d’éclairage et d’inventaire. Les missions de description et d’inventaire emploient encore des effectifs structurés.
3. Qualifier les clients natifs en environnement isolé. Conserver les séries de développement séparées. Vérifier sous Linux le rendu hors écran et les dépendances OpenGL.
4. Qualifier le second moteur et comparer les observations et les contrôleurs sur une scène étalon. Les niveaux D à F et le connecteur MHS restent à étudier.
