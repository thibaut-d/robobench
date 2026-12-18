# Vidéos locales des observations

Cette commande transforme les captures d’un essai en diaporama MP4. Elle s’exécute après l’expérience, sans démarrer le simulateur ni contacter le fournisseur. Les images du mât et du poignet peuvent contenir des informations privées. Choisir un répertoire local hors de tout dépôt Git et hors des dossiers synchronisés. Aucun téléversement n’est effectué.

## Exporter une mission

Installer FFmpeg avec l’encodeur `libx264` dans le `PATH`. Les autres bibliothèques nécessaires font partie des dépendances Python de RoboBench. Depuis la racine du projet, remplacer `ID_ESSAI` par le sous-dossier contenant `tools.jsonl`. L’exemple fonctionne sous PowerShell et Bash.

```sh
uv run python -m robobench.video "runs/ID_ESSAI" --out "$HOME/Videos/RoboBench/mission-07.mp4"
```

La commande crée le répertoire de sortie si nécessaire. Elle refuse les destinations dans un dépôt Git, les fichiers déjà présents, les captures manquantes et les journaux sans image. Pour faire un nouvel export, choisir un nom de fichier différent.

Pour vérifier le décodage complet du fichier sans l’afficher, utiliser la commande suivante.

```sh
ffmpeg -v error -xerror -i "$HOME/Videos/RoboBench/mission-07.mp4" -f null -
```

## Lire le montage

- Chaque vue reprend une capture PNG enregistrée par `observe`, ajustée au cadre sans recadrage. Le MP4 H.264 mesure 1280 × 720 pixels et ne contient pas de son.
- Chaque image reste affichée **quatre secondes**, quelle que soit la durée des actions. Les indications temporelles à droite proviennent de `sim_time` en secondes de simulation. Le film ne reconstitue aucun mouvement entre deux prises.
- Le panneau latéral indique la caméra et le numéro de l’appel courant. Les lignes en dessous résument les appels enregistrés depuis la capture précédente. Si plus de neuf appels les séparent, le panneau montre les huit derniers et le nombre d’appels antérieurs. Les actions après la dernière image ne figurent pas dans le montage.
- Si `result.json` existe, son en-tête fournit les identifiants disponibles de mission, modèle, moteur, niveau et graine. Les données de vérité terrain, le texte du modèle et les coordonnées demandées aux outils restent absents de la vidéo.
- Pour contrôler une action ou établir une réussite, consulter les journaux et le verdict du juge. Un diaporama ne permet pas de vérifier le maintien du contact entre deux images.

Les tests isolés se lancent avec `uv run pytest tests/test_video.py`. Le test de décodage nécessite aussi `ffprobe`.
