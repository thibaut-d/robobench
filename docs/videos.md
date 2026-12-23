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

## Revue des références v3.2

Le [montage de revue](../src/robobench/reviewfilm.py) utilise les enregistrements
locaux de la graine 42. Chaque scène nécessite son verdict et ses événements
dans `reports/revue32/N.json` et ses poses à 100 Hz dans `N.npz` (tableau
`q` et, pour les voyants, `lights`). Préparer les [assets MuJoCo](mujoco.md),
OpenGL, FFmpeg et FFprobe. Les enregistrements et les vidéos restent privés.
Depuis la racine, la première commande produit une planche de six vues par
scène. La seconde produit ou reprend les MP4 demandés.

```powershell
uv run --locked python -m robobench.reviewfilm check 8 24 28
uv run --locked python -m robobench.reviewfilm go 8 24 28 --jobs 1
```

Le lanceur historique `uv run --locked python build/reviewfilm.py go 8 24 28`
appelle le même module. Les options `--source` et `--dest` remplacent les
répertoires par défaut `reports/revue32` et `../RoboBench-videos/Revue-32`.
Le mode `nv` conserve le profil NVENC sur machine compatible. Le [café 22](cafe.md)
et la récolte 27 ont des montages dédiés. La revue les laisse intacts, car
le café utilise ses chapitres et la récolte enregistre également l’état des
fruits. Le mode `check` recrée explicitement les planches, même si le MP4 existe.

### Plusieurs sessions

Par défaut, un seul rendu est admis à la fois pour la revue, le café et les
diaporamas. Chaque commande parcourt sa liste en série et élimine les doublons.
`--jobs` remplace `ROBOBENCH_RENDER_JOBS` pour la commande de revue concernée.
**La plus petite limite des sessions actives s’applique à toutes.** Avec
`--jobs 1` et `--jobs 2`, une seule place est disponible, quel que soit
l’ordre de démarrage. La limite déclarée par la revue reste active pendant
l’attente et entre deux scènes. Une nouvelle limite plus basse laisse les
rendus déjà engagés finir et bloque toute admission tant que le nombre de
rendus actifs atteint ou dépasse le nouveau plafond. Les places redeviennent
disponibles dès que la session restrictive se termine, même après un arrêt brutal.

Pour autoriser deux rendus distincts entre terminaux, définir
`$env:ROBOBENCH_RENDER_JOBS = "2"` dans chacun d’eux. Une scène déjà occupée
attend la libération de son verrou avant de revérifier son fichier.
Les suites pytest contenant des tests MuJoCo ont un verrou
distinct pour éviter deux qualifications physiques simultanées.

Les processus d’une même copie du dépôt partagent `.robobench/locks`.
Pour plusieurs copies ou worktrees, définir `ROBOBENCH_RENDER_LOCKS` sur
le même dossier local accessible à toutes les sessions. Les fichiers vides
peuvent rester en place. Le système libère le verrou à la fermeture du
processus, y compris après un arrêt brutal. Ne pas supprimer ces fichiers
pendant un rendu. Les anciens processus déjà démarrés ne participent pas
à cette coordination.

### Reprise

Relancer la même commande. Pour un ancien MP4 sans fiche de validation,
le programme compare les dates des sources, contrôle le format, la cadence,
la durée et le nombre d’images puis décode entièrement la vidéo. Cette
vérification ne permet pas de retrouver la provenance exacte d’un ancien
montage. Pour les suivants, `NN-reference.mp4.json` associe les empreintes
SHA-256 du MP4, du JSON et du NPZ à la scène, au profil et à la version du
montage. Les reprises vérifient ces empreintes en flux, sans charger les
tableaux ni ouvrir le moteur graphique. Incrémenter `FORMAT` en cas de
changement du montage ou des paramètres visuels.

Une sortie absente, altérée ou périmée est reconstruite dans un répertoire
temporaire du même volume. Elle remplace la précédente après validation
et nouvelle vérification des sources. Le diaporama et le café conservent
leur règle de refus d’écrasement. Voir les [mesures CPU, mémoire et fidélité](audit-video.md).

### Nettoyage après interruption

Chaque rendu utilise un dossier privé `.robobench-render-…` dans le
répertoire de destination. La revue, le café, les diaporamas et les vidéos
v4 vérifient ces dossiers à l’ouverture et à la fermeture de leur espace
temporaire. La revue le fait aussi quand un MP4 valide est réutilisé.
Si tous les processus ont été interrompus, le nettoyage aura donc lieu
au prochain passage dans ce répertoire.

Le verrou privé protège les fichiers tant que Python ou l’encodeur les
utilise. Un dossier occupé ou inaccessible est laissé en place pour un
passage ultérieur. Le nettoyage ne parcourt aucun sous-dossier et ignore
les liens, les dossiers sans marqueur et les contenus inconnus, notamment
les anciens dossiers génériques `tmp…`. Les fichiers publiés et les
verrous communs dans `.robobench/locks` restent intacts.

Après une interruption, relancer la même commande. La revue réencode la
scène inachevée depuis le début et réutilise les scènes déjà validées.
