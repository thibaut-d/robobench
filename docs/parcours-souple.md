# Manipulation à effort régulé · v5.1-dev

Les missions 31 à 33 isolent trois difficultés du tri. Elles reprennent le
[banc à cinq rigidités](prehension.md), son régulateur, son poste fixe et
ses capteurs. Elles restent en qualification physique, hors classement.

| Position | Opération | Identifiant source | Actions / secondes réelles |
|---|---|---|---|
| 1 à 29 | Parcours historique | v4.3, numéros inchangés | Selon mission |
| 30 | Désherbage | v5-dev 30 | Selon le pilote |
| 31 | Transférer un bloc fragile | v5.1-dev 31 | 35 / 180 |
| 32 | Classer par souplesse | v5.1-dev 32 | 85 / 480 |
| 33 | Déballer deux modules électroniques | v5.1-dev 33 | 95 / 540 |
| 34 | [Convoyeur mixte](tri-souple.md) | v5.1-dev 34 | 420 / 2 400 |

## Reproduire les essais et les films

Utiliser un dossier neuf, les assets locaux et FFmpeg avec FFprobe. La
commande de référence de cette version accepte les positions 30 à 34.
Sans sélection elle joue uniquement les trois nouveaux exercices.
Les [29 références historiques](v43.md) gardent leur propre procédure.

```powershell
uv sync --locked
uv run --locked robobench assets
uv run --locked robobench missions --version v5.1-dev
uv run --locked robobench reference --version v5.1-dev --mission 31 32 33 --seed 42 --images --out reports/parcours
foreach ($n in 31,32,33) {
    uv run --locked python -m robobench.softcourse.film "reports/parcours/$n"
}
uv run --locked robobench reference --version v5.1-dev --mission 32 --seed 43 --images
uv run --locked pytest tests/test_softcourse.py tests/test_softbench.py -rs
```

Le manifeste `index.json` associe chaque position à sa version et à son
numéro d’origine. Le convoyeur mixte garde la graine 42 et ajoute
trois mousses au lot. L’ancienne commande `--version v5-dev --mission 31`
lance toujours le convoyeur à 30 objets rigides.

Pour chaque nouvel exercice, `course.json` donne le verdict, les métriques
et les empreintes des poses et des mesures. Les fichiers `course.npz` et
`trace.jsonl` échantillonnent le même état toutes les 10 ms simulées. Le
montage utilise une pose commune pour les trois caméras, tous les 12 pas
de trace à 25 images/s. Les films 31 et 32 comptent 1,2 s de pause initiale. La mission 33 ajoute
des pauses explicatives. Les trois films réservent 4 s au bilan. Les mesures de compression sont réservées au juge
et à la vidéo. Conserver les traces privées et les MP4 hors dépôt.

## Ce que chaque exercice vérifie

1. **Fragilité.** Un bloc de 55 g et 2,8 kPa doit franchir une traverse
   de 88 mm. La référence demande 1,25 N par doigt. Le juge tolère au plus
   15 % de compression. Il mesure la réduction de la distance entre centres
   des faces par rapport au repos, distincte de l’ouverture des patins.
   Le seuil représente un dommage conventionnel. La matière récupère sa
   forme dans cette simulation élastique sans rupture.
2. **Comparaison tactile.** Les trois blocs violets ont même masse et même
   géométrie nominale. Les modules de 2,8, 6 et 28 kPa sont permutés selon
   la graine. Le contrôleur palpe chaque pièce une fois à 1,25 N puis
   relâche, avant toute levée. L’ouverture la plus petite désigne la pièce
   la plus souple. Il refuse de conclure si deux lectures diffèrent de
   moins de 0,25 mm. Il règle le transport d’après la courbe du banc et
   vise les marques de une à trois bandes. Le juge vérifie indépendamment
   le rang réel, deux prises par pièce, dont une première d’au moins
   24 mesures consécutives à la consigne de palpation, et la chronologie.
   Les deux permutations testent la dépendance à la position. La gravité
   peut encore produire de faibles différences de forme au repos.
3. **Déballage électronique.** Une barquette à deux compartiments arrive
   au poste de préparation. Chaque module de 55 g porte une mousse de
   calage turquoise de 55 g. Deux traverses rigides soutiennent la mousse
   au-dessus des puces. Les mousses sont libres et déformables, avec des
   modules de Young de 6 et 2,8 kPa. Elles reposent sur les traverses par
   gravité. Les quatre pièces se déplacent uniquement par contact.

### Lire le film de la barquette

Le robot récupère les deux mousses sur les emplacements bleus. Une pause
après la première levée montre la carte, les deux traverses et le connecteur
blanc. À 1,55 N par doigt, la seconde protection se comprime davantage.
Pour chaque module, le contrôleur décale sa prise de 14 mm vers les
repères verts du boîtier, serre à 2,2 N par doigt et le dépose sur un
emplacement vert, carte vers le haut. Les trois caméras restent synchronisées
pendant les arrêts sur image et le mouvement à ×3.

Le juge exige que les deux mousses soient sur leurs cibles, pince dégagée,
juste avant le premier contact des patins avec un module. Les emplacements
de même couleur sont interchangeables. Le dernier échantillon doit montrer
les deux cartes à l’endroit (composante verticale de la normale supérieure
à 0,99). Un contact de la pince avec le circuit imprimé, les puces ou le
connecteur est une collision interdite. Les broches sont représentées
visuellement et le connecteur possède un seul volume de collision.
La simulation ne mesure ni les dégâts électriques ni les décharges
électrostatiques.

Le déplacement 3D de chaque pièce avant sa première prise bilatérale est
limité à 5 mm. Le bandeau affiche le maximum cumulé de ce déplacement et
celui de la compression, sur toutes les mesures à 100 Hz. La force affichée
est la mesure filtrée de la pince.

## Verdict et limites

Le [juge](../src/robobench/softcourse/judge.py) ignore les étapes annoncées
par la référence. Une levée doit dépasser 120 mm. Entre le premier et le
dernier passage du centre à plus de 41 mm au-dessus du poste, la pince doit
tenir la pièce des deux côtés avec moins de 5 mm de variation verticale
relative. Pour les mousses déjà surélevées de la mission 33, ce suivi
commence lorsque la pièce dépasse de 15 mm sa hauteur initiale. Le juge exclut les contacts simultanés des patins avec plusieurs
pièces et les levées simultanées. Il compte des épisodes à 100 Hz.

La compression maximale admise est de 20 % aux missions 32 et 33.
Les boîtiers rigides ont une déformation nulle par construction. Chaque
pièce doit retrouver sa forme à moins de 2 %, être à moins de 10 mm de sa
cible dans le plan, à moins de 3 mm de sa hauteur attendue et varier de
moins de 1 mm sur chaque axe pendant les 50 dernières mesures. Pince
libérée, budgets respectés, aucune collision interdite ni alerte solveur.

Les positions de travail sont connues du contrôleur de référence. L’ordre
de classement en mission 32 dépend uniquement des mesures. Pour piloter
en développement, choisir `grip-fragile`, `grip-rank` ou `grip-tray`.

```powershell
uv run --locked robobench sim --scene grip-rank --seed 42 --level C --headless
# Dans un autre terminal
uv run --locked robobench call --softbench get_gripper_width
uv run --locked robobench mcp --softbench --level C
```

Le serveur limite la session au budget de l’exercice. La durée court
depuis l’ouverture du serveur jusqu’à la dernière commande terminée.
Pour conclure avant cette limite, créer un fichier vide `end` dans le
dossier affiché au lancement ou utiliser Ctrl+C. Le serveur enregistre
`measurements.jsonl` et le verdict privé `verdict.json` avec le même
juge physique que la référence. La campagne IA, la note globale et la
publication restent à qualifier.
