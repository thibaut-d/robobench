# Prévisualisation locale de RoboBench

Depuis la racine du dépôt, avec Python et uv, exécuter les commandes suivantes.

```powershell
uv sync --locked
uv run --locked python -m robobench.showcase
```

Ouvrir `reports/site-local/index.html` dans un navigateur. Les chemins
relatifs fonctionnent hors ligne. Le seul lien externe de navigation mène
au dépôt GitHub. Les essais, montages et copies générées restent hors Git.
Un clone sans films permet de parcourir les archives et les consignes.

## Missions

Le [catalogue](https://thibaut-d.github.io/robobench/#missions) présente
29 missions standard et cinq pilotes. Chaque fiche associe une consigne,
des budgets et une seule démonstration de référence. Le filtre de recherche
accepte un numéro, un titre ou une catégorie.

La vue à 360° utilise 24 angles de la pose enregistrée dans
`reports/revue32/7.npz`. Installer les assets avec `uv run --locked robobench assets`
avant sa première génération. Elle demande OpenGL. Faire glisser le robot
ou utiliser les flèches du clavier. La pose est isolée du décor pour la
présentation. Elle ne sert à aucune mesure.

## Résultats

La page [Résultats](https://thibaut-d.github.io/robobench/#resultats)
présente uniquement les séries du protocole standard actif. Le générateur
lit `experiments/*/trials.json`, contrôle la version et l’empreinte,
puis compare le score recalculé au fichier `score.json` adjacent.
En l’absence de série admissible, la page le signale sans afficher de score.
Les dossiers privés de campagne ne sont jamais explorés pour alimenter le site.

## Vidéos

La [vidéothèque](https://thibaut-d.github.io/robobench/#videos/references)
montre les 34 références complètes en trois vues à ×3. Les sources
nécessitent FFmpeg et FFprobe. La mission 30 suit la [procédure de
désherbage](desherbage.md) avec le dossier `reports/weeding-30`.
Les numéros 31 à 34 utilisent le lot `reports/course51-web`.
Les fichiers hors catalogue ne sont ni copiés ni référencés.

### Régénérer les références v4.3

Depuis un dépôt de développement avec les tests, les assets et les outils
FFmpeg installés, utiliser des dossiers de sortie vides pour les captures.
Conserver à part toute série antérieure. Le premier appel enregistre aussi
les voyants des cinq postes physiques. Le second s’appuie sur les parcours
privilégiés de qualification, dont les séquences de mouvement de `tests/`.
Ces commandes ne sollicitent aucun modèle.

```powershell
uv run --locked robobench assets
uv run --locked robobench reference --version v4.3 --mission 20 21 25 26 28 --seed 42 --images --out reports/ref43-web
uv run --locked python -m robobench.showcase.reference 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 22 23 24 27 29
uv run --locked python -m robobench.showcase.films 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29
```

Le montage valide le verdict, la version, la consigne et les empreintes
avant de relire les poses. Les trois vues sont calculées sur le même état
MuJoCo. À 25 images par seconde, un pas de 12 échantillons à 100 Hz
donne ×3. La dernière pose est toujours incluse. L’image initiale reste
affichée 1,2 s de plus et la dernière 1,8 s de plus. Aucun déplacement
n’est coupé. Les contrôleurs connaissent la scène, y compris les réponses
attendues pour les missions de perception.

Après décodage et comptage des images, le montage écrit les MP4 et leurs
reçus dans `reports/films43-web/`. Relancer la dernière commande reprend
les films manquants. Pour remonter un film déjà validé, déplacer ensemble
son MP4 et son reçu hors du dossier avant de relancer. Le site refuse
une série v4.3 partielle. Les fichiers de poses, journaux et reçus restent
locaux. Les MP4 publics sont identifiés par mission et empreinte.

### Références 31 à 34

Les [exercices de manipulation](parcours-souple.md) et le [convoyeur
mixte](tri-souple.md) utilisent `v5.1-dev`. Conserver les dossiers
de simulation avec leur film à côté des traces. Pour reconstruire le lot
sur une machine équipée, utiliser un nouveau dossier de sortie.

```powershell
uv run --locked robobench reference --version v5.1-dev --mission 31 32 33 34 --seed 42 --images --out reports/course51-web
foreach ($n in 31,32,33) {
    uv run --locked python -m robobench.softcourse.film "reports/course51-web/$n"
}
uv run --locked python -m robobench.flexsort.film reports/course51-web/34
```

Le générateur accepte un lot complet avec la référence 30 déjà présente.
Il contrôle les consignes, le verdict, les empreintes des scènes, les
poses, les reçus de montage et les MP4. La mission 33 montre le déballage
des modules électroniques et la 34 comprend les calages souples et les
objets inclinés. Le convoyeur historique v5-dev 31 reste distinct.
Après un nouveau rendu, vérifier les noms des quatre MP4 et leurs empreintes
sur la release avant de déployer le site. Une réinstallation peut produire
un encodage différent.

## Version publique

Le [site public](https://thibaut-d.github.io/robobench/) utilise la racine
de la branche `gh-pages`. Les 34 fichiers MP4 H.264 en 720p sont hébergés sur
la [release médias](https://github.com/thibaut-d/robobench/releases/tag/medias-2026-12).
L’export public exige les 34 missions dans l’ordre et rejette les anciennes
références, les lots incomplets et les résultats des protocoles retirés.

La [méthodologie](https://thibaut-d.github.io/robobench/#methode) explique
les niveaux A, B et C à partir d’une observation indépendante des essais.
Le générateur lit une capture du mât, cinq mesures ponctuelles et 180
distances LiDAR obtenues avec l’API du robot dans MuJoCo, graine 123.
La légende et le viseur sont ajoutés par la page pour le lecteur.

Pour reconstruire la version avec vidéos, utiliser les mêmes sources
locales et les assets MuJoCo, puis exécuter dans cet ordre les commandes
suivantes. La dernière rattache les liens à une release déjà publiée.

```powershell
uv run --locked python -m robobench.showcase.sensors
uv run --locked python -m robobench.showcase
uv run --locked python -m robobench.showcase.pages --release medias-2026-12
```

La sortie locale contient plusieurs gigaoctets de MP4, ainsi que des résultats
de développement. Ne pas déployer ce répertoire sur GitHub Pages.
Sans `--release`, la commande prépare une galerie de vignettes dans
`reports/pages-public/` sans publier. Elle utilise les licences
des deux modèles dans le cache MuJoCo et rejette les fichiers inattendus.
Sur le PC de développement, ce dossier a son propre dépôt Git. Sur une autre
machine, cloner la branche `gh-pages` dans ce dossier avant régénération.
Contrôler le diff, les nouvelles données et les médias avant tout envoi.
Le [TODO](../TODO.md) suit ces travaux. Aucune action de déploiement
automatique n’est configurée par ce générateur.
