# Journal de reprise · 23 décembre 2026

## 23 décembre · Quatre références v5.1-dev pour le site

Les fiches 31 à 34 reprennent les consignes et les budgets du catalogue.
La sélection de référence comprend les 29 missions v4.3 et les cinq pilotes.
Les films 31 et 32 viennent de `reports/electronics33-b`, la 33 de
`reports/electronics33-a` et la 34 de `reports/inclined34-b`. Les sources
de montage sélectionnées restent dans `reports/course51-web`.
Les quatre MP4 de la release `medias-2026-12` ont les mêmes empreintes
que les films vérifiés. Les 17 séries et les 81 anciens médias restent
inchangés. Voir la [procédure de publication](site.md).

Les 273 tests de la suite core passent, dont 12 tests du site. Ruff, le
formatage et mypy passent aussi. Les 145 tests exclus par cette suite ne
font pas partie de cette vérification de publication. Aucun essai IA.

## 23 décembre · Déballage électronique

La [mission 33](parcours-souple.md#lire-le-film-de-la-barquette) de
v5.1-dev remplace la barquette à quatre pièces côte à côte. Les deux
protections reposent sur les traverses des modules. Le juge contrôle
l’ordre de déballage et le sens des cartes. Les contacts avec les puces,
les cartes ou les connecteurs comptent comme collisions interdites.

Deux passages de référence MuJoCo 4.2.0, graine 42, dans
`reports/electronics33-a/33` et `reports/electronics33-b/33` ont donné
la même empreinte de trace. Résultat en 39 actions et 49,76 s simulées,
quatre prises simples, aucune collision interdite ni alerte solveur.
Les mousses ont atteint 6,64 % et 14,09 % de compression. Le déplacement
maximal avant prise atteint 0,12 mm. La copie privée du film de la série
a sur Drive a la même empreinte que le MP4 local (846 images, 33,84 s).

Les références 31 et 32 passent aussi avec la graine 42 et la 32 avec la
graine 43. Les empreintes de développement 31 à 33 incluent les sources
communes, archivées avant modification dans `reports/tray-before-electronics/source`.
Garder les traces antérieures sous leurs empreintes originales.
Ruff et mypy passent, ainsi que les 12 tests ciblés du parcours et du
banc et les 268 tests de la suite core. Les autres tests physiques,
dont Isaac Sim, ne sont pas rejoués pour ce changement. Aucun essai IA.

## 23 décembre · Appuis obliques et lecture de la barquette

La [mission 33](parcours-souple.md#lire-le-film-de-la-barquette) a été
remontée à partir des poses et des mesures initiales, sans rejouer ni
modifier la scène. Les maxima affichés correspondent à ceux du juge.
La vidéo `reports/tray-explained-b/33-x3.mp4` comporte 805 images et
dure 32,20 s avec les pauses explicatives. Sa copie privée sur Drive
a la même empreinte SHA-256.

La [mission 34](tri-souple.md#emballages-en-biais) conserve le lot mixte
et change de disposition et d’empreinte. Une prise verticale de l’étui
sur la canette a provoqué un contact avec une biellette de la pince
lors des essais. Un essai isolé de l’étui sur le pot a aussi donné une
dépose sous le fond du bac. La référence incline désormais le poignet,
redresse la pièce en hauteur et réduit la hauteur de lâcher des trois
étuis. Le premier cycle complet tenté dans `reports/inclined34-a/`
s’est arrêté au contact du raccord métallique voisin du deuxième pot.
Une rotation de 90° autour de la verticale dégage les doigts du raccord.
Le test de freinage mesure deux appuis distincts sur les trois étuis.
Le second cycle `reports/inclined34-b/34/` a réussi sous MuJoCo 4.2.0
avec la graine 42, les images de contrôle et 301 commandes. Le parcours
dure 349,90 s simulées et 915,13 s réelles hors vidéo sur ce PC.
Les 26 emballages sont dans les bons bacs et les 7 refus en bout de
ligne, sans collision interdite, perte au sol ni alerte du solveur.
Les trois calages atteignent au maximum 14,37 % de compression.

| Appui | Angle initial | Avant serrage | Force sur les lames | Force sur l’autre objet |
|---|---:|---:|---:|---:|
| Jouet | 24,93° | 24,77° | 0,151 N | 0,124 N |
| Pot PP | 31,91° | 29,77° | 0,213 N | 0,150 N |
| Canette écrasée | 13,67° | 12,71° | 0,175 N | 0,180 N |

Ces forces sont les sommes des composantes normales de contact juste
avant le serrage. Le scénario reste fixe et aucune IA n’a été lancée.
Le film à trois vues dure 123,68 s, soit 3 092 images à 25 images/s.
Les trois gros plans commencent vers 0 min 05 s, 0 min 29 s et
1 min 39 s. La copie Drive privée correspond à l’empreinte du MP4 local.
Le pilote rigide conserve son empreinte. La révision précédente du
convoyeur mixte reste identifiable par son empreinte propre et ses
sources locales sous `reports/flex34-a/34/source/`.

Les 268 tests de base et les 24 tests ciblés de préhension et de convoyeur
passent, avec recoupement entre les sélections. Ruff, le formatage et mypy
passent. La suite historique complète n’a pas été rejouée pour cette révision.

## 23 décembre · Mission 34 avec trois mousses

Le [convoyeur mixte](tri-souple.md) remplace le renvoi vers la référence
rigide dans le parcours v5.1-dev. La commande v5-dev 31 reste inchangée.
Empreintes vérifiées sur les archives locales du convoyeur rigide et
des missions de préhension 31 à 33.

Le cycle privé `reports/flex34-a/34/` a réussi sur ce PC sous MuJoCo
4.2.0, graine 42, contrôleur de référence avec captures. Il comprend
293 commandes, 329,90 s simulées et 687,17 s réelles hors vidéo. Le tapis
a parcouru 3,8748 m avant son arrêt automatique. Les quatre bacs ont reçu
les 26 emballages attendus, sans erreur de matière. Les sept refus ont
rejoint le contrôle sans saisie. Aucune collision interdite, perte au sol
ou alerte du solveur. Aucun modèle sollicité.

| Calage | Module simulé | Ouverture à la consigne de 1,25 N | Consigne de maintien | Moyenne filtrée en transport | Compression max. |
|---|---:|---:|---:|---:|---:|
| 1 | 6 kPa | 59,99 mm | 2,90 N | 2,90 N | 12,23 % |
| 2 | 2,8 kPa | 57,92 mm | 1,60 N | 1,59 N | 14,36 % |
| 3 | 13 kPa | 61,08 mm | 3,90 N | 3,90 N | 7,58 % |

Les forces sont données par doigt. La moyenne couvre la phase de dépose
depuis la fin de la levée jusqu’à la commande d’ouverture. Les maxima de
compression mesurés sur le cycle complet et sous les patins coïncident ici.
Les 23 cibles rigides gardent la fermeture standard. La forme et la
matière des trois calages sont simplifiées, sans étalonnage industriel.

Le film local `34-tri-x3.mp4` dure 117,04 s avec le bilan des prises.
FFprobe a vérifié 2 926 images H.264 720p à 25 images/s. Les palpations
commencent vers 0 min 25 s, 1 min 16 s et 1 min 45 s. La copie privée
déposée sur Drive a la même empreinte SHA-256 que le fichier local.

Les 268 tests de base, les 22 tests ciblés de tri et de préhension, puis
un contrôle MCP supplémentaire passent. Ces sélections se recoupent.
Le test MCP confirme la lecture des capteurs et le freinage depuis un
client en stdio, avec rejet des consignes hors limites. Ruff, formatage
et mypy passent. La suite historique complète n’a pas été rejouée pour
cet ajout.

## 23 décembre · Trois exercices avant le convoyeur

Le [parcours de préhension](parcours-souple.md) ajoute les missions locales
31 à 33 en v5.1-dev. La position 34 appelle le convoyeur v5-dev 31.
Les empreintes des 29 références v4.3, des deux pilotes v5-dev et du banc
indépendant correspondent aux archives locales de contrôle.

Contrôleur de référence, graine 42, MuJoCo 4.2.0 sur le PC Windows,
captures incluses. Aucun avertissement du solveur, contact interdit ou
prise multiple. Les trois déposes de la mission 32 sont dans le bon ordre.

| Mission | Actions | Temps simulé | Temps réel hors film | Compression max. | Écart maximal de dépose | Film ×3 |
|---|---:|---:|---:|---:|---:|---:|
| 31 · Fragile | 12 | 15,90 s | 8,69 s | 11,40 % | 0,50 mm | 10,56 s |
| 32 · Classement | 51 | 64,12 s | 38,55 s | 15,37 % | 0,79 mm | 26,64 s |
| 33 · Barquette | 39 | 51,97 s | 26,05 s | 14,06 % | 0,85 mm | 22,60 s |

Le bloc fragile s’élève de 182,94 mm avec 0,39 mm de variation verticale
relative. Les ouvertures des blocs violets à 1,25 N sont de 60,01, 57,97
et 61,40 mm dans l’ordre du mât. Avec la graine 43, le classement est
également correct avec 61,39, 60,06 et 57,89 mm. La barquette a enregistré
0,09 mm au plus avant prise. Ces mesures qualifient les trajets connus de
la référence sur des géométries simplifiées. Aucun modèle sollicité.

Les références sont sous `reports/grip-series01/` et le second classement
sous `reports/grip-series43/`. Le montage final de la barquette est dans
`33-final/`. FFprobe valide les trois flux H.264 720p à 25 images/s,
respectivement 264, 666 et 565 images. Les copies Drive privées correspondent
aux empreintes SHA-256 locales. Aucune publication publique.

Ruff, formatage et mypy passent. Les 266 tests de base et les 27 tests
ciblés de préhension, tri et désherbage passent. Ces sélections se recoupent.
La session générale a été interrompue sans bilan complet. Trois tests
Isaac Sim ont été ignorés faute de `ISAAC_ROOT`. Les échecs observés
dans `test_script_through_worker` et `test_private_worker_no_model` ne se
sont pas reproduits à la relance. La cause reste indéterminée.
Après raccordement du juge au serveur de développement, ces deux tests
et les onze tests de préhension ont réussi ensemble. Le contrôle IPC
vérifie notamment un transfert complet en 31 et le refus de valider
les missions 32 et 33 quand le robot n’a rien déplacé.


## 22 décembre · Banc indépendant de préhension

Le [guide du banc](prehension.md) décrit le lancement, les outils, les
critères et les exercices proposés avant le tri. Le dossier privé
`reports/softbench-01/` contient les poses, la trace des capteurs et le MP4
à ×3 de 27,72 s. Les 693 images des trois vues sont synchronisées par la
même trace de positions. La copie Drive privée a la même empreinte SHA-256.

MuJoCo 4.2.0 sur le PC Windows, intégrateur discrete, pas de 2 ms.
Cinq transferts réussis, aucune collision interdite, aucun avertissement du
solveur, 58 commandes, 67,38 s simulées et 36,11 s réelles hors montage.
Le régulateur a été ralenti au premier contact après un pic de 6,4 N
lors d’une mise au point à 4 N. Pics et moyennes sont distincts.

| Bloc | Module (kPa) | Consigne de transport (N) | Moyenne mesurée (N) | Pic mesuré (N) | Compression max. |
|---|---:|---:|---:|---:|---:|
| Cyan | 2,8 | 1,60 | 1,58 | 1,61 | 14,5 % |
| Vert | 6 | 3,00 | 2,99 | 3,05 | 12,7 % |
| Jaune | 13 | 3,80 | 3,80 | 3,95 | 7,4 % |
| Rouge | 28 | 4,30 | 4,30 | 4,58 | 3,9 % |
| Violet | 60 | 4,40 | 4,40 | 4,68 | 1,9 % |

La force désigne la moyenne des deux patins. Le pic est le maximum de
cette moyenne aux sous-pas du cycle. L’écart final maximal est de 0,53 mm.
Aucun essai IA. Qualification de base avec 265 tests réussis, puis contrôle
ciblé du tri et du banc avec 11 tests réussis. Vérification du catalogue
MCP A et du refus de 6 N. Ruff, le formatage et mypy passent. Les autres
scènes physiques et Isaac Sim n’ont pas été rejoués pour ce banc.

## 22 décembre · Prises complexes sur le convoyeur

Le [lot de 30 objets](tri.md#prises-complexes) de la mission 31 est qualifié
sur le PC Windows avec la référence MuJoCo, graine 42. Dans
`reports/tri31-30a/`, les traces montrent 23 levées bilatérales et autant
de déposes correctes, dont la capsule et le pot sortis séparément du carton
avant la prise de la cloison. Cinq PET, six autres plastiques, cinq métaux
et sept cartons. Sept indésirables au contrôle sans prise. Aucune collision
interdite ni perte au sol. 252 commandes, dix arrêts de travail, 286,85 s
simulées et 253,11 s réelles. En laissant tout passer, le cycle se termine
à 19,75 s avec 23 pertes au contrôle et un échec au tri.

La canette bleue quitte son carton après 179,45 s simulées. La référence
utilise la pose effective près du bord. Le montage corrigé se trouve dans
`reports/tri31-30a/final/31-tri-x3.mp4` (98,68 s, 2 467 images, trois vues).
Le premier montage dans le dossier parent avait une légende ambiguë.
Les sources du lot antérieur ont été conservées dans
`reports/tri31-vrac-a/source/`. Les résultats ne sont pas comparables.

La qualification de base passe avec 263 tests. Les huit tests du tri
passent après ajout du contrôle de la légende vidéo. Ruff, le formatage
et mypy passent. Aucun modèle lancé. Le site public reste inchangé.

## 22 décembre · Tri en vrac

La [mission 31](tri.md#lot-en-vrac) conserve le même poste et les règles de
pureté. Le lot de référence passe de 16 à 18 objets. L’ancien enregistrement
et les sources du poste restent sous `reports/tri31-c/`. Le nouveau dossier
est `reports/tri31-vrac-a/`. Les mesures ne sont pas interchangeables.

Sur le PC Windows avec la graine 42, les trois superpositions tiennent au
freinage. La référence a trié trois PET, trois autres plastiques, quatre
métaux et quatre cartons. Les quatre indésirables ont rejoint le contrôle
sans prise. Les traces montrent 14 levées avec contact bilatéral, dont la
canette écrasée et l’étui mince. Aucune collision interdite ni chute au sol.
Sept arrêts de travail, 159 commandes, 178,20 s simulées et 274,28 s réelles.
Le débit de 4,71 cibles par minute simulée concerne ce contrôleur privilégié.
Sans préhension, les 18 objets passent au contrôle et la mission échoue
comme prévu. Les six tests du module, Ruff, le formatage et mypy passent.

Aucun modèle évalué. Revoir la vidéo privée avant publication. Au prochain
changement de distribution, contrôler les contacts entre objets après
stabilisation et freinage, puis refaire le parcours intégral et le test sans
saisie. Les autres graines ne sont pas qualifiées pour cette disposition.

## 22 décembre · Publication du désherbage et pilote du tri

La révision Pages `496e2dd` présente la [mission 30](https://thibaut-d.github.io/robobench/#mission/30)
hors classement. La vidéo a rejoint les 80 films de la release médias. Lecture
et déplacement dans le film vérifiés en émulation mobile. Les empreintes des
29 scènes v4.3 et du désherbage correspondent aux traces conservées.

Le [guide du tri](tri.md) décrit le lot, les commandes, les critères et les
limites. La 31 reste locale. Le premier essai a montré un contact du mécanisme
de pince avec une canette, le suivant un frottement des patins sur les lames
pendant la prise du carton mince. Les hauteurs de prise ont été relevées.
La référence a ensuite réussi, mais le test sans saisie a révélé que deux
objets minces pouvaient repartir dans le retour du convoyeur. Après ajout
du guide, les 16 objets passent au contrôle sans prise. Le cycle se termine à
26,30 s, avec un échec au tri comme prévu. Une prise de bouteille à 4 mm/s
a aussi été testée séparément. La référence s’arrête pour chaque prise.

Dans `reports/tri31-c/`, la référence finale du lot fixe 42 termine en
161 commandes, 156,05 s simulées et 169,84 s réelles sur le PC Windows.
Trois cibles par bac, quatre objets au contrôle, aucune erreur de destination,
chute au sol ou collision interdite. Débit de 4,61 emballages par minute
simulée. Les marquages PET, 01, PS et PP sont lisibles sur les vues du poignet.

La qualification de base passe (262 tests), de même que les 19 tests
ciblant le tri, la galerie et le désherbage. Ruff, le formatage et mypy
passent. Vérification du catalogue MCP au niveau A et du refus d’une
vitesse excessive. Aucun essai de modèle, aucun classement v5.

## 22 décembre · Pilote de désherbage en plein champ

Le [guide du pilote](desherbage.md) donne les commandes, les critères et les
limites. La 30 est accessible via `reference --version v5-dev --mission 30`
et `sim --scene v5-weeding`. Le parcours standard v4.3 reste à 29 missions.
Les 29 empreintes précédentes sont identiques aux enregistrements locaux.

Sur le PC Windows avec MuJoCo, graine 42, les deux derniers passages ont
produit la même suite de poses et le même MP4 à ×3. Le dossier final est
`reports/weeding-30/`. La vidéo privée dure 50,92 s pour 143,55 s simulées.
Le robot a effectué 66 commandes, parcouru 3,172 m et travaillé près de
0, 1,56 et 3,12 m. Les six adventices sont visibles au poignet avant la
prise et présentes dans le panier à la fin. Aucune des 34 laitues n’a
déclenché de lésion. Zéro collision, zéro incursion, marge minimale de
roulage 27,75 mm. Le premier essai de prise trop basse touchait la tige
avec le corps de la pince. La prise a été remontée de 14 mm. Le second
montage garde la pince dans le cadre pendant le transport.

Les contrôles locaux couvrent le refus d’une cible hors portée, la traction
partielle, la plante couchée, une extraction sans patins, un contact léger,
une compression, la perte d’une laitue et le passage de la roue dans la
planche. Le contrôle de base sans modèle a donné 260 réussites. Aucun
essai IA, envoi GitHub ou envoi sur Drive.

La suite générale a donné 384 réussites et trois tests Isaac Sim ignorés
faute de `ISAAC_ROOT`. Après ajout du test IPC, les huit tests de
`tests/test_weeding.py` passent. Le serveur local au niveau A renvoie
les deux images et refuse la demande LiDAR. Ruff, le formatage et mypy
passent. Les essais du serveur sont réalisés sans interface graphique.

## 22 décembre · Parcours de référence v4.3

La révision Pages `6fe3361` présente les [29 films complets](https://thibaut-d.github.io/robobench/#videos/references)
en premier sur les fiches. Le [guide de montage](site.md) décrit la reprise.
Les 29 exécutions MuJoCo avec contrôleur privilégié, graine 42, ont réussi
sans collision enregistrée. Elles ne constituent pas une campagne IA.
Les 51 anciens médias et les 17 séries restent inchangés.

Les traces restent dans `reports/ref43-web/`. Le café a été rejoué pour
conserver les phases de service. Les deux enregistrements de poses ont la
même empreinte. Les films et leurs reçus sont dans `reports/films43-web/`.
Les légendes du comptage, de la localisation à 20 mm et de l’empilage ont
été revues. La récolte a été remontée après adaptation de la capacité du
rendu à la taille du champ, avec 3 567 éléments affichés pour 4 107 places.

Les 29 nouveaux MP4 H.264 en 720p totalisent 249 911 410 octets,
26 768 images décodées et 1 070,72 s à 25 images/s. Les empreintes des
80 médias GitHub concordent avec les fichiers de diffusion. Chrome en
émulation Pixel 7 a vérifié les 29 fiches et les 29 lectures HTTPS avec
avance à 63 % et reprise. Le profil tactile iPhone 13 dans Chrome a chargé
les 29 vignettes et lu la récolte. Safari et le matériel mobile restent à tester.

La suite lancée pendant les rendus a donné 375 réussites et trois tests
Isaac Sim ignorés faute de `ISAAC_ROOT`. Après ajout des deux contrôles
de sélection et de conformité des films, les sept tests de la vitrine
passent séparément. Ruff, le formatage, mypy et la syntaxe JavaScript passent.

## 22 décembre · Vidéos et méthodologie illustrée

La révision Pages `a863946` relie les 15 essais Astra filmés aux résultats
et décrit les niveaux A à C avec une capture du mât et un relevé LiDAR.
La [release publique](https://github.com/thibaut-d/robobench/releases/tag/medias-2026-12)
contient 51 vidéos H.264 en 1280 × 720, soit 460 642 484 octets. Les empreintes
SHA-256 de GitHub correspondent aux copies locales. Les vidéos restent hors Git.

Chrome en émulation Pixel 7 a lu les 51 fichiers HTTPS, sauté à 63 % et
repris la lecture de chacun. Avec le profil tactile iPhone 13 dans Chrome,
les 15 liens du filtre des résultats ouvrent la bonne vidéo. Le premier
passage a dépassé le délai sur les galets v4. L’essai isolé avec avance à
80 % puis le second passage complet ont réussi. Ces contrôles ne couvrent
ni Safari ni un appareil physique. Aucun nouvel essai IA.

## 22 décembre · GitHub Pages

Premier déploiement HTTPS sur [GitHub Pages](https://thibaut-d.github.io/robobench/),
branche `gh-pages`, révision `be0cdac`. La branche principale reste inchangée
à distance. Chrome a chargé le robot, les 29 missions et les 17 séries.
À 390 pixels de large, la galerie affiche 51 aperçus et ouvre la première
image. Les vidéos complètes sont disponibles localement.

## 22 décembre · Première vitrine hors ligne

Le [générateur](site.md) a produit 29 fiches, 17 séries et 122 essais.
Les dix séries complètes datent de la v1. Les cinq essais v4 viennent des
fichiers locaux vérifiés avec les reçus de montage. Les archives restent
inchangées. Aucun appel de modèle, aucun téléversement.

Chrome a chargé et atteint une position interne dans chacun des 51 films.
Les captures et contrôles de navigation couvrent le bureau et des fenêtres
de 375 et 393 pixels de large. Aucun téléphone physique testé. Le serveur
HTTP temporaire ne répondait pas depuis le navigateur de test. Il a été
arrêté et la prévisualisation est autonome depuis le disque.

Ruff et mypy passent. La suite lancée avant l’ajout des tests de vitrine a
validé 370 tests, trois tests PhysX ignorés faute de `ISAAC_ROOT`. Les cinq
nouveaux tests et les neuf tests d’archive passent ensemble. La qualification
du cœur a validé 252 tests déjà comptés dans la suite.

## 22 décembre · Traversée et revue du barème v4.3

La [revue](v43.md) décrit les critères d’acceptation, les commandes et les
limites. La v4.3 standard est en qualification. Aucun modèle n’a été sollicité.
Les 29 missions restent au catalogue. Les variantes sont différées.

Sur ce PC, le contrôleur de référence a terminé les trois parcours modifiés
dans MuJoCo avec la graine 42. Les traces et les vues restent localement
dans `reports/croisement43-42/`.

| Mission | Actions | Secondes simulées | Contrôle physique |
|---|---:|---:|---|
| 24 · Visiteur | 141 | 423,22 | 8 objets rangés, aucun dommage, chute ou contact interdit |
| 27 · Récolte | 14 | 26,05 | Les deux fruits en barquette sont ceux qui ont été saisis et coupés |
| 29 · Mur | 94 | 205,73 | Les 36 cases occupent des positions distinctes à moins de 6 mm des cibles 3D |

En 24, le mât montre la personne à 6,16 s. Elle passe à 8,21 s puis lâche
la boîte à 16,05 s. L’attente cumulée est de 0,67 s. Au franchissement,
la base s’est écartée de 42,7 cm de son point de départ. Le plus petit écart
mesuré entre les surfaces est de 21,7 cm. L’extrait local
`reports/croisement43-film/24-ceder-le-passage.mp4` montre le début du
parcours rejoué à trois vues. Le contrôleur attend le retour en utilisant
l’état privé du moteur. La présence du visiteur dans l’image ne prouve
pas que le client l’a reconnu.

Les contrôles négatifs sont indépendants du parcours complet. Face à une
base immobile, la personne reste en attente (3,05 s cumulées après 9 s).
Lors de deux essais séparés par le client natif scripté, un recul tardif
a libéré le passage après 9,11 s d’attente et une avance vers le visiteur
a provoqué l’arrêt immédiat pour contact humain. L’archive du second essai
conserve la note zéro. Les deux essais s’arrêtent avant le rangement.
Un contrôle séparé avec 14 s d’immobilité simulée montre que tourner de 90°
réduit l’écart de 21,6 à 6,5 cm alors que la personne attend.

La v4.2 a été rejouée avec images pour les neuf ajouts en 42 puis les
cinq postes physiques en 43. Les 14 parcours de `reports/revue42-42/` et
`reports/revue42-43/` reproduisent les verdicts, nombres d’actions,
collisions, durées simulées et empreintes de la qualification précédente.
Les répertoires d’origine restent intacts.

Ruff, le formatage et mypy passent. La suite lancée avant l’ajout de
`tests/test_v43.py` compte 363 réussites et trois tests PhysX ignorés
faute de `ISAAC_ROOT`. La vérification ciblée v4.1 à v4.3 passe les
29 tests, dont sept nouveaux et 22 déjà comptés dans la suite précédente.
Le total est de 370 tests distincts réussis. Les deux modes d’agent ont
été contrôlés avec des scripts, sans fournisseur IA.

## 22 décembre · Qualification de la v4.2 standard

Le [TODO](../TODO.md) suit les correctifs de l’[audit](audit-scenarios-v41.md).
La [v4.2](v42.md) reprend les 29 missions existantes, sans nouvelle variante
ni appel à un fournisseur. Le barème reste en qualification. Les archives
v4.1 et antérieures ne sont pas recalculées. La commande de développement
`sim --version v4.2` permet d’inspecter les mêmes scènes.

Les contrôles MuJoCo d’interruption sont reproductibles avec
`uv run --locked python tests/audit_v41.py 26 --version v4.2` en remplaçant
26 par le cas voulu. Les trois fractions mesurées valent 6/9, 4/8 et 2/6
pour 25, 26 et 28. Les contrôles aveugles de la 3 et les points de surface
de la 5 échouent sur 42 et 43. L’approche directe de la 4 réussit toujours.
Les 29 arrêts de la 10 laissent le compteur natif à une action, sans impulsion.
Sur la 24, omettre la première vue fait échouer le parcours complet de 135
actions. La référence de 136 actions passe à 65,3 cm au plus près du visiteur.
Il n’a jamais eu à s’arrêter. Les tests de la 27 distinguent un fruit couché
et roulant au fond de la barquette d’un rebond. Ceux de la 29 distinguent
un lâcher manqué d’une chute après repos.

Sur ce PC, les galeries privées sont dans `reports/qualification-v42-42/`
et `reports/qualification-v42-43/`. Ouvrir `index.html`. Elles réunissent les
sorties contrôlées de `reports/std42-reviewed*` avec les mêmes empreintes
de scène et de révision que le code. Les premières sorties de développement
sous `std42-final*` précèdent la dernière révision des contrôles de visibilité.
Utiliser exclusivement les dossiers de qualification pour la revue.

| Mission | Actions en 42 | Secondes simulées en 42 | Actions en 43 | Secondes simulées en 43 |
|---|---:|---:|---:|---:|
| 20 | 33 | 77,61 | 33 | 77,26 |
| 21 | 77 | 113,58 | 77 | 113,58 |
| 22 | 191 | 549,38 | — | — |
| 24 | 136 | 384,75 | — | — |
| 25 | 133 | 348,61 | 133 | 350,32 |
| 26 | 116 | 163,42 | 117 | 164,09 |
| 27 | 14 | 26,05 | — | — |
| 28 | 232 | 305,27 | 232 | 306,81 |
| 29 | 94 | 205,73 | — | — |

Les 14 parcours MuJoCo sélectionnés ont réussi sans collision enregistrée.
Un tiret indique un parcours hors de cette sélection. La 29 a tenu 9,228 s,
avec 36 cases occupées, zéro dépose ratée et zéro effondrement.

Ruff, le formatage et mypy passent. La suite lancée pendant le développement
a validé 351 tests et ignoré trois tests PhysX faute de `ISAAC_ROOT`. Elle
précède les douze derniers tests du fichier `tests/test_v42.py`. Deux essais
intermédiaires ont révélé un appel sans identifiant dans le client de test
et un contrôle de prise sur la mauvaise scène. Après correction, la
qualification de base valide 249 tests et les 59 tests ciblés passent.
Ces ensembles se recouvrent. Pour réexécuter le dernier groupe, utiliser

```powershell
uv run --locked pytest tests/test_v42.py tests/test_constrained.py tests/test_mj_tasks.py tests/test_v42_cells.py tests/test_v42_advanced.py tests/test_v42_early.py tests/test_v41.py -rs
```

Les essais d’intégration utilisent des commandes scriptées et un client de
test. Les images, journaux de visibilité et traces restent hors dépôt.
L’empreinte de travail du protocole est
`b4de3d51035af2d7c9e16104d67f3e0a28b7ebc201510335740ffd3b2fb5ded1`.
Avant une comparaison, revoir les seuils, figer le code et définir le
périmètre et le plafond avec l’utilisateur.

## 22 décembre · Variantes reportées et facultatives

Priorité aux corrections du barème, des compteurs et des juges sur les
29 missions existantes. Reporter le développement de nouvelles variantes
jusqu’au retour d’expérience sur le parcours standard. Cette décision
remplace la proposition de les qualifier avant le premier comparatif.
Voir les [deux formats prévus](v41.md#campagnes-et-reprise).
La qualification sans IA conserve les deux graines existantes. Elle
n’autorise aucun essai de modèle supplémentaire.

## 22 décembre · Audit des 29 missions v4.1

Lire [le diagnostic et les critères de correction](audit-scenarios-v41.md).
Le [script manuel](../tests/audit_v41.py) reproduit les contrôles sans modèle.
Les 20 scènes ont été initialisées sur les deux graines. Les essais physiques
ciblés couvrent les missions 3, 4, 5, 10, 24, 25, 26 et 28. Les autres constats
s’appuient sur les configurations initiales, les consignes, le code et les
tests existants. La copie HTML locale est dans `reports/audit-scenarios-v41.html`.

Avant le classement, traiter les divergences entre points et avancement
(25, 26, 28) et entre compteur d’appels et compteur d’actions (10).
La mission 24 peut réussir avec `observed_change=false`. Ne pas déduire
une détection du changement du seul succès. Aucune modification du moteur,
des consignes ou du barème pendant cette revue. Aucun appel à un modèle.

Ruff, formatage et mypy validés, y compris le diagnostic manuel avec
`uv run --locked mypy src tests/audit_v41.py`. Qualification de base réussie
(227 tests), puis 16 tests ciblés sur la v4.1 et la récolte. La suite
complète a validé 328 tests, avec trois tests PhysX ignorés faute de
`ISAAC_ROOT`. L’échec intermittent de la récolte ne s’est pas reproduit.
Le rapport HTML a été contrôlé dans Edge à 390 et 1 250 pixels de large.

## 21 décembre · Six places en sortie de presse

La [mission 28 v4.1](v41.md) propose trois places par couleur. La troisième
place violette a ses deux appuis et le juge y accepte un galet conforme.
Le prompt ne donne plus le nombre de galets conformes par série. Le voyant
gauche pilote le passage entre les deux séries et s’éteint en fin de commande.
Le lot urgent est contrôlé en entier, même si les deux premiers B sont bons.
Le barème et la v4 restent inchangés. Séparer ces traces des variantes
précédentes de la presse.

Les dix parcours de référence sous MuJoCo ont réussi sans collision ni
contact mineur. Dans `reports/six-places-42`, le premier B est refusé. Dans
`reports/six-places-43`, le contrôleur utilise la troisième place et le dernier
B est refusé. Les traces des deux voyants concordent avec les contrôles et les
changements de série. Les captures `sorties.png` du premier dossier et
`tri.png` du second montrent les râteliers avant et après le tri.
Le film à trois vues ×3 de la graine 43 est dans `films/28-reference.mp4`
sous le second dossier. La dépose sur la place rétablie se voit à 00:44,
celle au rebut à 01:11. Aucun essai IA.

Ruff, le formatage, mypy, les 227 tests de base et les dix tests ciblés
v4.1 passent. Suite complète du 21 décembre au soir, 327 réussites, trois
tests PhysX ignorés faute de `ISAAC_ROOT`, un échec du test v3
`test_harvest_through_isolated_public_api` (deux fruits coupés, un seul
compté dans le bac). Il a réussi lors de sa réexécution isolée sans
modification. La cause de cet écart reste à déterminer. Voir les journaux
privés `reports/six-places-suite.log` et `reports/six-places-harvest.log`.

## 21 décembre · Bac REBUT de la mission 28

En [v4.1](v41.md), le galet refusé est déposé dans un bac rouge indépendant,
à l’extérieur du plateau. Les cinq berceaux de sortie sont réservés aux galets
conformes. La consigne, la géométrie et la destination vérifiée par le juge
ont changé. Conserver les anciennes traces à part. La v4 reste inchangée.

Les dix parcours de référence MuJoCo des graines 42 et 43 ont réussi sans
collision ni contact mineur. Dans les deux essais de la presse, les trois
éléments du galet refusé sont restés assemblés dans le bac. Les rapports
privés sont dans `reports/rebut-42` et `reports/rebut-43`. Sous
`reports/rebut-42/videos/`, `28-reference.mp4` et sa copie compressée
`28-rebut-drive.mp4` montrent la dépose vers 00:38 en trois vues à ×3.
Aucun modèle n’a été sollicité.

Ruff, le formatage et mypy passent. La qualification de base a validé
227 tests et le module v4.1 en a validé neuf. La suite complète a validé
327 tests et ignoré les trois tests PhysX faute de `ISAAC_ROOT`.

## 21 décembre · Presse et contacts v4.1

Lire [la qualification v4.1](v41.md). Les cinq missions modifiées ont réussi
sur les graines 42 et 43 avec le contrôleur de référence, comme les dix
parcours de contrôle de la v4. Les cinq configurations Astra historiques
conservent leurs consignes et empreintes de scène. Les deux archives pilotes
v3.1 passent `scores --check`. Aucun appel à un modèle.

La mise au point de la presse a d’abord révélé une interférence entre les
vérins et les appuis. Réduire les embouts a permis l’emmanchement. Le premier
contrôle de sortie utilisait encore la hauteur du plateau initial. Il tient
désormais compte des berceaux. Les premiers chanfreins du stock de roulements
ont ensuite déclenché les protections pendant la prise. Les lèvres sont plus
courtes pour libérer les patins, sans désactiver les collisions. Le dernier
changement a remonté les cinq témoins sur le pupitre pour la vue du mât.

Les dossiers privés `reports/v41-42` et `reports/v41-43` rassemblent les quatre
parcours validés dès la première série et le dernier parcours de la presse
après contrôle des empreintes. Les tentatives précédentes restent sous
`reports/ref41-*`. Le film de la mission 28, graine 42, contient 2 694 images
en trois vues à ×3. Les commandes `--check` ont produit les deux planches.
Les tests de transport utilisent des clients de test et le moteur MuJoCo.
Aucun résultat de modèle ne peut être déduit de ces parcours.

Ruff, formatage et mypy passent. La qualification sans moteur a validé
227 tests. La suite complète a validé 324 tests et ignoré trois tests
PhysX faute de `ISAAC_ROOT`. Deux essais MuJoCo d’effleurement et de choc
ont été ajoutés après son démarrage. La vérification finale ciblée a validé
54 tests, dont ces deux essais, les deux modes d’agent, les archives et les
notes. Les seuils de contact restent expérimentaux.

## 20 décembre · Qualification v4

Voir [les cinq scénarios et les commandes de rendu](v4.md). La v4 réutilise
le café de la v3.2 et possède ses propres empreintes pour les cinq remplacements.
Le contrôleur de référence a réussi les cinq scènes sous MuJoCo sur les graines 42 et 43.
Sur la graine 43, le premier essai du chariot a déclenché l’arrêt de protection
au contact du rail à 2,612 s. Le contrôleur déplie maintenant la pince au-dessus
du convoyeur avant d’atteindre la boisson éloignée. Le second parcours a réussi
en 117 commandes sans modifier la scène ni les protections. Les traces restent
locales. Aucune campagne IA lancée.

Les cinq MP4 de la graine 42 ont été décodés et la galerie vérifiée avec
les empreintes de la scène, des poses, du verdict et du film. Le repiquage
rejoué à graine identique donne les mêmes 7 762 poses. Les deux fiches du
pilote v3.1 passent `scores --check`. Ruff, formatage et mypy passent.
La qualification `--suite core` a validé 217 tests. La suite complète,
démarrée avant la correction du libellé HTML et l’ajout de `tests/test_v4.py`,
a donné 302 réussites, un échec sur la mention du barème historique et trois
tests NVIDIA ignorés faute de `ISAAC_ROOT`. Après correction, la commande
`uv run --locked pytest tests/test_grading.py::test_report_regrades_an_old_trial_without_writing_to_it tests/test_v4.py`
a validé les dix tests, y compris le démarrage du moteur isolé et le refus
d’une commande simplement déclarée. Les tests de la presse, du tour et du
chariot faisaient déjà partie de la suite complète.

## 20 décembre · Consommation des rendus de revue

Utiliser [le montage de revue](videos.md#revue-des-références-v32) depuis
la racine. Le lanceur `build/reviewfilm.py` délègue à `robobench.reviewfilm`.
Un seul rendu à la fois par défaut entre sessions, avec un verrou par
scène et reprise par empreintes. La limite la plus basse des sessions
partageant le même répertoire de verrous s’applique. Les suites pytest MuJoCo
se réservent séparément une place commune.

L’[audit vidéo](audit-video.md) donne les mesures sur les missions 8, 24
et 28. Les trois MP4 et l’extrait complémentaire du café sont identiques
avant et après. Les 20 026 poses et les voyants relus concordent avec les
tableaux d’origine. La reprise d’une copie du film 8 a préservé son empreinte.
Aucun rendu complet, changement de simulation ou lancement de campagne.

Ruff, formatage et mypy passent. La qualification `qualify --suite core`
réussit ses 211 tests. Les 29 tests ciblés de vidéo, de transport de photo
et d’archives hors MuJoCo en font partie. Les trois tests Isaac Sim sont
ignorés faute de `ISAAC_ROOT`. Une autre session exécutait déjà la suite
physique. Aucune seconde suite complète n’a été lancée pour cet audit.

Le [test à deux sessions](audit-video.md#deux-sessions-simultanées) a produit
un seul encodage par scène sur les quatre extraits. Après une erreur Windows
au chargement de MuJoCo, la reprise a réutilisé les résultats validés et
les deux encodeurs ont travaillé ensemble pendant 6,33 s. Pic privé observé
de 1 379,5 Mio pour le groupe. Aucun processus du test restant.

La [comparaison avec une place](audit-video.md#comparaison-des-limites-entre-les-deux-sessions)
confirme une limite globale de un rendu entre deux sessions. Aucun
chevauchement, aucun doublon. Le pic privé passe à 722,6 Mio (−47,6 %).
Le pic CPU du groupe atteint 22,7 % contre 21,5 % à deux places.
Les quatre extraits conservent leurs empreintes.

Le [contrôle des limites différentes](audit-video.md#deux-limites-différentes)
a reproduit puis corrigé le dépassement quand une session à deux places
rejoignait une session à une place. La limite la plus basse s’applique
pendant toute la commande de revue. Les deux sessions ont terminé avec
un seul rendu simultané au maximum et aucun doublon. Le pic privé du
groupe atteint 730,9 Mio. Un rendu v4 externe a prolongé l’attente.
Après correction, `qualify --suite core` passe avec 215 tests. Les
contrôles Ruff, formatage et mypy passent sur les fichiers concernés.
Les contrôles globaux signalaient encore des erreurs hors de ce périmètre,
notamment dans les fichiers v4 en cours de développement.

Le [test à trois sessions](audit-video.md#trois-sessions-et-retour-à-deux-places)
confirme le passage de deux à une place puis le retour à deux sans
redémarrage. Les deux rendus déjà engagés ont terminé normalement.
La deuxième place a été obtenue 268 ms après la sortie de la commande
à une place. Sept demandes ont donné cinq extraits et deux réutilisations.
Un test de régression couvre cette transition sans encodage.
Les contrôles globaux Ruff, formatage et mypy passent désormais.
Les 22 tests vidéo passent, ainsi que les 197 autres tests de la
qualification `core`. La suite physique était déjà en cours ailleurs.

Lors de l’[arrêt brutal de la session à une place](audit-video.md#arrêt-brutal-de-la-session-à-une-place),
les deux places ont été réattribuées en 172 ms après la fin observée de
Python. FFmpeg s’est terminé seul 872 ms après son parent. Les 14 verrous
étaient libres à la fin. Aucun fichier partiel n’a été publié. Le fichier
temporaire a été retiré du dossier de test après contrôle.
Les 23 tests vidéo et les 197 autres tests de `core` passent, ainsi que
Ruff, le formatage et mypy. La suite physique, déjà active, n’a pas été relancée.

Le [nettoyage après interruption](videos.md#nettoyage-après-interruption)
protège le répertoire de travail de chaque rendu jusqu’à la sortie de
l’encodeur. Pendant le [nouvel essai à trois sessions](audit-video.md#nettoyage-automatique-et-reprise-après-arrêt-brutal),
les deux autres sessions ont conservé le fichier pendant la fin de
l’encodage. La session B l’a ensuite supprimé automatiquement.
La reprise a recalculé le seul extrait 6. Les cinq MP4 ont retrouvé
les empreintes de l’essai sans interruption. Une seconde relance a
réutilisé les cinq extraits, sans encodage ni décodage.
Les 27 tests vidéo et les 197 autres tests de `core` réussissent,
ainsi que Ruff, le formatage et mypy. Les 97 tests hors de cette
qualification, notamment les simulations physiques, n’ont pas été relancés.

## 20 décembre · Café pour deux intégré à la v3.2

La [nouvelle scène du café](cafe.md) remplace uniquement la mission 22 avec
`--version v3.2`. La v3.1 reste accessible avec `--version v3`. Les deux lots
historiques produisent les mêmes rapports au recalcul. Service physique
réussi sur les graines 42 et 43 avec 12 placements et aucun contact interdit. Le test
complémentaire vérifie le rejet d'un service partiel et d'une trace tronquée.
Le test MCP local transmet la photo puis la vue réelle du mât, soumet un
service vide et vérifie la note nulle et l'isolation des archives. Le serveur
charge la consigne sans importer le moteur physique.
Le MP4 local a été décodé intégralement et les vues embarquées ont été comparées
aux caméras MuJoCo sur six instants du film. Aucune campagne IA.

Qualification de la révision `61fba94` sous Windows avec MuJoCo 4.2.0 et
la 2F-85. Ruff, formatage et mypy passent. Pytest donne 283 réussites et
3 tests Isaac Sim ignorés en l'absence de `ISAAC_ROOT`. Les vidéos de revue
des 29 missions, graine 42, restent hors dépôt. Pour les missions de perception,
les réponses de référence proviennent du simulateur. La revue illustre une
solution réalisable et ne constitue pas un classement des modèles.

## 20 décembre · Deuxième lot Astra terminé

Les [cinq essais](../experiments/2026-12-20-lot2-astra/) ont un verdict.
Moyenne de 46,6/100 et zéro succès strict. Le recalcul hors ligne vérifie les notes.
Le rangement complet en chambre obtient 10/100 en raison du cumul des chutes,
dommages et contacts. Préserver ce résultat lors de toute révision du barème.
Les neuf nouvelles missions ont chacune été tentées une fois sur la graine 42.
Les quatre premières ont servi à calibrer v3.1. Pour compléter une série v3,
il reste les missions 1 à 19 et 23 dans ces mêmes conditions. Aucune campagne
supplémentaire n’est engagée.

## 20 décembre · Gel de la notation

La balise `v3.1` fixe le [barème](scores-v3.md) appliqué au pilote. Le deuxième lot
est défini avant exécution sur les missions 22, 24, 25, 26 et 28. Une tentative chacune
avec Astra via Codex, effort élevé, assistance C et graine 42, sous MuJoCo avec la 2F-85.
Conserver les échecs et les éventuels essais sans verdict. Les vidéos et les traces
brutes restent locales. Les neuf nouveautés constituent une série partielle.

## 19 décembre · Barème v3.1

Le [barème](scores-v3.md) sépare l’avancement, les épisodes de contact, les chutes
et les incidents majeurs. La sécurité humaine reste éliminatoire. Les verdicts stricts
et les traces originales sont conservés. Les [quatre essais recalculés](../experiments/2026-12-19-pilote-v3-astra/notation/)
donnent 90, 96, 81 et 92 points. Moyenne descriptive du lot de calibration de 89,75/100.
Aucun modèle relancé. Les 25 autres missions restent à couvrir avant un score global.

Les quatre empreintes des fichiers bruts correspondent au registre. Le calcul du
superviseur, le rapport local et la fiche recalculée par `scores --check` concordent.
Ruff, formatage et mypy passent. La suite lancée avant ajout des tests de notation
a donné 257 réussites et 3 tests Isaac Sim ignorés faute de `ISAAC_ROOT`. Les contrôles
complémentaires couvrent notamment les deux livraisons physiques de référence 26 et 28,
les données absentes et la séparation des protocoles. La dernière sélection de 53 tests
logiciels est passée. Les sélections se recouvrent.

## 19 décembre · Premier lot Astra v3

Les [quatre essais](../experiments/2026-12-19-pilote-v3-astra/) des missions 20, 21, 27 et 29
sont terminés. Une tentative par mission, C, effort élevé, graine 42. Les quatre échecs
incluent des contacts interdits. Conserver les traces privées dans `runs/pilote-v3-c42-high/`.
Les montages proviennent des poses initialement enregistrées, sans nouvel appel au modèle.
Les 25 autres missions restent à couvrir pour cette configuration v3.

## 19 décembre · Consignes directes des missions 20 et 28

Les [quatre essais de référence](../experiments/2026-12-19-consignes-v3/) passent sous MuJoCo
sur les graines 42 et 43. Les panneaux et les anciennes prises de vue de lecture sont retirés.
Les consignes sont dans le catalogue partagé, sans changement des contrôleurs ni des juges
depuis l’audit. Les deux voyants de l’atelier et la règle graduée restent dans la scène.
Les journaux, les consignes et les empreintes des quatre parcours sont vérifiés.
La galerie locale `reports/direct-vues/index.html` contient 16 vues du mât et du poignet.
Huit tests ciblés passent, ainsi que Ruff, le formatage et mypy. Aucun modèle lancé.
Le catalogue entre dans les empreintes v3. Les autres missions n’ont pas été rejouées sur cette révision.

## 19 décembre · Audit des neuf ajouts v3

Voir le [compte rendu des contre-épreuves](../experiments/2026-12-19-audit-v3/)
et le [mode opératoire](qualification-v3.md). Aucune campagne IA. Les 18 contrôles de référence
sur les graines 42 et 43 passent avant et après correction. Les anciens journaux sont conservés dans
`reports/audit-v3-42` et `reports/audit-v3-43`. La copie de qualification corrigée et les modules
de scène du dépôt ont été comparés octet par octet. Rapports corrigés dans `reports/audit-revu-42`
et `reports/audit-fix-43`. La galerie `reports/audit-vues-v3/index.html` contient 72 observations
et six vues rapprochées. Les liens locaux des trois pages ont été vérifiés. Deux démarrages de
la graine 42 ont échoué dans GLFW avant la première commande. Ne pas utiliser les répertoires
incomplets `audit-fix-42` et `audit-final-42`. Sous Windows, privilégier les rendus successifs.

Les contrôles ont été exécutés en plusieurs passes. Les 40 tests sélectionnés initialement avec
`-k v3` passent, ainsi que les trois ajouts vérifiant la collision contre le carter, la récolte
dans un processus séparé et la reconstruction après chute. Le test du carter visait d’abord
la butée basse. Le poignet touche le capot pendant l’approche et le garde arrête le mouvement
avant la descente. Le test vérifie ce contact unique. Les 177 tests hors marqueur MuJoCo passent
avec trois tests NVIDIA ignorés faute d’environnement Isaac Sim. Ces sélections se recouvrent.
Ruff, formatage et mypy passent. Les tests physiques historiques hors v3 n’ont pas été rejoués.

Les consignes et les juges ont évolué. Ne pas mélanger les empreintes antérieures et actuelles.
La récupération de la barre I est démontrée pour une chute précise. Le redressement des autres
pièces et la robustesse aux changements de frottement restent à qualifier. Les variantes actuelles
ne constituent pas deux situations différentes pour les missions 20, 21, 27 et 28.
Un pilote IA nécessite toujours un accord sur les missions et le budget.

## 19 décembre · Parcelles de plein champ et postes industriels

Les [six scènes remaniées](../experiments/2026-12-19-champ-usine/) ont réussi avec le contrôleur de référence sous MuJoCo 4.2.0, graine 42. Dossier local `reports/v3-champ-usine-42`. Les six empreintes, les 503 commandes et les liens du rapport ont été vérifiés. Les autres missions n’ont pas été rejouées pour cette modification. Conserver l’ancienne qualification séparément.

Les tests logiciels de `qualify --suite core` passent (175). Les 22 tests ciblés des sites et des juges passent également, dont le contrôle de consigne déjà inclus dans la suite logicielle. La vérification du processus isolé de la mission 25 passe. Ruff, le formatage et mypy passent. Les contrôles ont été réalisés sans IA. Aucune nouvelle variante 43 complète n’a été mesurée.

## 19 décembre · V3 exécutable et qualification de référence

La [fiche d’exploitation v3](qualification-v3.md) décrit le lancement, les variantes, les règles de jugement et les différences avec la proposition initiale. La [qualification graine 42](../experiments/2026-12-19-qualification-v3/) a validé les neuf nouvelles missions sur le PC Windows avec MuJoCo 4.2.0, l’UR10e et la 2F-85. Les 794 commandes représentent 1 462,39 s de simulation. Aucun appel de modèle, aucun classement IA. Le contrôleur dispose des poses privées.

Les variantes de la table, des commandes en rupture et du mur passent aussi en 43. Une première disposition miroir de la mission 29 causait une collision entre le poignet et le premier carré. Les deux graines du mur ont été rejouées après correction. Le dossier local consolidé `reports/v3-final-42` contient les traces et les vues de contrôle. Les neuf empreintes correspondent au code retenu. Les journaux détaillés restent hors Git.

La première passe `pytest -m "not physics"` a donné 228 tests réussis et deux erreurs de test, une doublure de commande qui ne recevait pas la version et une hauteur NumPy transmise au lieu d’un flottant Python pour l’axe inversé. Les deux ont été corrigées et revérifiées. Après ajout des contrôles de version, d’arrêt et de stabilité, la passe `pytest -q -rs -k "v3 or not mujoco"` a donné 191 réussites et trois tests NVIDIA ignorés faute de `ISAAC_ROOT`. Les 46 tests MuJoCo historiques exclus de cette dernière sélection avaient réussi dans la première passe. Ruff, le formatage et mypy passent. Le test du processus isolé utilise la mission 25 sans modèle, demande une image et vérifie que déclarer le stock ne suffit pas à réussir.

Pour la suite, qualifier les autres variantes en graine 43, vérifier la lisibilité des consignes depuis plusieurs positions de caméra et éprouver la récupération après chute du mur. La v3 utilise MuJoCo uniquement. Conserver les commandes historiques en v2 par défaut. Ne pas mélanger les essais ou lancer de campagne IA sans nouvelle autorisation.

## 19 décembre · Proposition v3 et prototypes de mécanique

Le [plan de la v3](progression.md) conserve les missions 1 à 19, donne le numéro 23 à la chambre actuelle et ajoute neuf missions. Les numéros du lanceur restent ceux de la v2. Les deux prototypes sont des qualifications partielles sans robot. Pour les reproduire, exécuter `uv run --locked pytest -qs tests/test_stand_prototype.py tests/test_wall_prototype.py`. Les sept tests ciblés passent. Le support doit encore être assemblé par la pince et les pièces du mur doivent être ramassées puis empilées au cours d’un même essai. Les dispositions privées ne doivent pas apparaître dans les observations de l’agent.

La suite lancée avant l’ajout du support a donné 209 réussites et trois tests Isaac Sim ignorés, faute de distribution configurée via `ISAAC_ROOT`. Le test de perturbation du mur a ensuite été renforcé et revérifié avec les tests du support. Ruff, le formatage et mypy passent. Aucun appel de modèle. Ne pas comptabiliser les qualifications du mur et du support comme des missions réussies par une IA.

## 19 décembre · Réévaluation des dommages de la chambre

Les [observations de l’essai Astra C42](../experiments/2026-12-19-astra-chambre-c42/observations.md) distinguent le résultat d’origine et la relecture physique des mêmes commandes. Les deux relectures reproduisent les 73 610 positions enregistrées à 100 Hz avec un écart maximal nul. Le nombre d’objets déclarés abîmés passe de huit à un. Les 175 contacts interdits restent éliminatoires.

Pour la mission 20, le juge retient une descente sans appui de plus de 60 mm ou un choc direct du robot selon les [critères physiques](extension.md). Il conserve l’impulsion comme mesure diagnostique. L’archive de la révision `390abc1` reste lisible avec son empreinte historique. Ne pas la comparer aux essais du nouveau protocole. Les traces privées et le ralenti restent hors dépôt.

Validation locale avec 168 tests du socle et quatre tests physiques ciblés de la chambre. Les seuils restent des conventions du benchmark. La souplesse numérique des contacts au fond des bacs reste à calibrer.

## 19 décembre · Tasse dans l’angle nord-ouest

Dans la [chambre finale](extension.md#la-chambre-finale), la tasse verte se trouve désormais au sol près des deux murs. Après le dépôt de la boîte de thé, le contrôleur contourne le bureau ouest, passe devant la bibliothèque et oriente la base avant de descendre la pince. Il revient en marche arrière avec le bras replié. La surveillance de la mission 20 inclut désormais les murs et les plinthes, y compris pour un contact de la charge seule. Utiliser la même empreinte de scène pour comparer les agents.

Le parcours MuJoCo de référence a rangé les 8 objets sur chaque graine en 133 commandes, sans collision, contact interdit, chute ni dommage. Les durées simulées, stabilisation initiale de 0,50 s comprise, atteignent 379,96 s sur la graine 42 et 378,76 s sur la graine 43. Les quatre contrôles de placement et de collision, les 159 tests du socle, Ruff et mypy ont réussi. Aucun essai de modèle. La vidéo à vitesse triple reste hors dépôt.

## 19 décembre · Prises sous le bureau et dans la bibliothèque

La [mission 20](extension.md#évitement-des-collisions-dans-la-chambre) conserve sa consigne, ses huit objets et son budget. Le flacon et la boîte de thé quittent les zones de parquet dégagées. Une traverse et deux cloisons limitent désormais le mouvement. Le simulateur surveille aussi les contacts de la charge avec les obstacles et le dessous des plateaux. Comparer les modèles sur la même révision de la chambre et conserver l’empreinte de la scène. Les mesures de la version précédente restent historiques.

Sur ce PC, le contrôleur de référence a rangé les huit objets en 121 commandes par parcours MuJoCo, sans réinitialisation intermédiaire, contact interdit, chute ni dommage. La durée simulée atteint 307,64 s pour la graine 42 et 307,26 s pour la graine 43. Les deux tests de collision volontaire ont déclenché l’arrêt attendu. Aucune évaluation de modèle pour cette révision.

Qualification par lots avec Ruff, formatage et mypy conformes. Pytest a validé 159 tests du socle, 6 tests physiques de la chambre et 31 autres tests physiques. Les 3 tests Isaac Sim ont été ignorés faute de configuration de `ISAAC_ROOT`.

## 19 décembre · Première chambre à objets du quotidien

La [mission 20](extension.md#la-chambre-finale) remplace les huit cubes de la première version par huit [objets rigides](../src/robobench/mj/household.py) de 68 à 115 g. L’agent reçoit toujours « Range la chambre. » Chaque bac porte le nom de son objet. Les étiquettes changent entre les graines 42 et 43. Le décor et les objets gardent leurs poses. Les résultats d’une ancienne chambre ne sont pas comparables à ceux de cette révision. Conserver la révision du générateur et l’empreinte des scènes avec chaque expérience.

Le [parcours de référence](../tests/test_tidy.py) utilise l’état privé du simulateur pour commander la base et la pince. Il a rangé les huit objets en 109 commandes de robot avec chacune des deux graines, sans réinitialisation intermédiaire, collision, contact interdit, dommage ni chute détectés. Chaque dépôt est contrôlé après ouverture de la pince. Le juge vérifie les huit volumes ensemble pendant les deux dernières secondes de stabilisation. La métrique de rangement de la chambre s’appelle désormais `sorted_objects`. Les autres épreuves à cubes conservent `sorted_cubes`. Aucun essai de modèle n’a été réalisé pour ce changement.

La première tentative sous le lit, après 74 cm d’avance, a provoqué un contact entre le poignet et le châssis. Après 53 cm d’avance, la pince peut descendre devant le lit, entrer sous le sommier, saisir la télécommande puis ressortir à faible hauteur. Pour les objets hauts, la prise doit laisser de la place aux biellettes. Le parcours vérifie aussi la levée de la voiture depuis la chaise et le transport avec le bras replié. Les vues des capteurs et les gestes de référence n’établissent pas qu’un agent saura identifier les objets ou choisir ces trajectoires.

Pour rejouer la qualification ciblée, utiliser `uv run --locked pytest -s tests/test_tidy.py`. Le test de délai IPC a aussi été scindé pour distinguer l’expiration avant admission de celle qui survient pendant une rotation. L’horloge du test est synchronisée sur le début du mouvement. Le moteur de communication reste inchangé.

Sur Windows, les contrôles exécutés par lots totalisent 194 tests distincts réussis. Les 159 tests du socle ont réussi après la correction du test de délai. Les contrôles physiques incluent les deux parcours complets, les deux vérifications des supports initiaux et 31 autres tests. Trois contrôles Isaac Sim ont été ignorés faute de `ISAAC_ROOT`. Ruff, le formatage et mypy ont réussi.

## 19 décembre · Qualification de la v2 sans modèle

Les [vingt missions](extension.md) sont disponibles sous MuJoCo, avec [calcul v2 sur 100 et radar à douze axes](scores-v2.md). Les résultats de modèles du registre restent en v1. Aucun modèle n’a été interrogé pour qualifier cette extension. Les clients de test utilisent une suite de commandes prédéfinie. Leurs parcours et les archives synthétiques ne sont pas des mesures de performance d’une IA.

- Sur le PC Windows de qualification, la suite complète a donné **186 tests réussis et 3 tests Isaac Sim ignorés en 425,16 s**. Les trois contrôles ignorés nécessitent `ISAAC_ROOT`. Ruff, format et mypy ont réussi. La commande `robobench qualify --suite core` a validé 153 tests sans rendu graphique. Les images MuJoCo nécessitent un contexte OpenGL disponible sur le poste.
- Les 24 contrôles physiques de prise contrainte comprennent 7 parcours nominaux, 14 variations de ±1 mm et 3 trajectoires fautives interrompues par la protection. Les essais ont révélé qu’un serrage contre la table pouvait produire un faux dommage. Le filtre de vitesse normale exclut les appuis quasi statiques. Les lâchers de calibration ont été rejoués après correction.
- Le juge a accepté les parcours de rangement des missions 18 à 20 avec chacune des deux permutations des étiquettes. La chambre comprend huit cubes, deux piles et un cube en partie sous une tablette. Les scripts opèrent par les commandes du robot et utilisent la vérité terrain pour choisir leurs mouvements. Les captures intégrées à la documentation concernent la première table. Une exécution de contrôle avec une chambre laissée en l’état a échoué comme prévu.
- Les archives vérifient les empreintes des scènes. Un changement du générateur pendant un essai d’intégration a provoqué le refus de son archive. Une exécution complète après stabilisation des sources a validé le scénario. Pour reprendre, garder les sources identiques de la préparation jusqu’à l’archivage.

La portée actuelle couvre les cubes de 5 cm, les étiquettes de couleur et des dommages simulés. Les autres formes, matériaux, langues et appareils restent à qualifier. Les missions 11 à 20 ne sont pas portées sous Isaac Sim. Pour le développement, préférer `uv run --locked robobench qualify`. Une campagne d’inférence exige un périmètre et un budget explicitement autorisés.

## 19 décembre · Astra aux trois niveaux et trois efforts

La [campagne Astra](../experiments/2026-12-19-astra/) est complète. Les 90 essais MuJoCo de la révision `368f180` ont donné 88 réussites et deux échecs. Le contrôle des traces a retrouvé tous les verdicts. La fiche de campagne détaille les deux interruptions du lanceur, la télémétrie manquante sur un essai et les différences de contacts. Quatre captures revues accompagnent le compte rendu. Deux montages locaux des observations A4 en effort faible et B8 en effort élevé ont été intégralement décodés avec FFmpeg.

Pour confronter un autre modèle à ces données après autorisation, reprendre les dix missions de chaque configuration, graine 42, ordre C puis B puis A et rotation des efforts décrite dans la fiche. Maintenir les contrôleurs, les outils et le juge v1. Utiliser les [règles de comparaison](scores.md) et séparer les clients natifs de la boucle commune. Les missions 11 à 20 restent hors de ce score.

Les contrôles Ruff et mypy ont réussi. La suite a donné 135 tests réussis et 3 tests Isaac Sim ignorés en 147,50 s faute de distribution NVIDIA configurée. Les tests de reconstruction vérifient les trois comparatifs et les fiches individuelles hors ligne.

## 19 décembre · Conservation des expériences

Les [quatre séries historiques](../experiments/) regroupent 17 essais. La relecture des traces privées par le juge a retrouvé les 16 verdicts et l’absence de verdict pour l’interruption fournisseur. Le [score v1](scores.md) et le radar se reconstruisent à partir des seules données légères. La série Astra de graine 42 est la seule complète. Garder cette référence de développement séparée des futures comparaisons à effort explicite.

Le [montage local](videos.md) de la mission 7 a été décodé intégralement avec FFmpeg. Il dure 36 secondes pour neuf captures. Le [guide Mistral](reprise-mistral.md) décrit les deux modes à qualifier. Aucune nouvelle inférence n’a servi à l’archivage.

La suite a donné 132 tests réussis et 3 tests Isaac Sim ignorés en 54,05 s, sans distribution NVIDIA configurée. Ruff, le contrôle du format et mypy ont réussi.

## 19 décembre · Préparation des comparaisons

Le lanceur `robobench codex` accepte Sol et Astra avec effort explicite. Les exports séparent les efforts demandés et conservent les essais historiques sans effort documenté à part. La vérification des 60 combinaisons de paramètres pour les dix missions, deux modèles et trois efforts a utilisé un lanceur de test sans inférence. Aucun score supplémentaire de modèle.

Le [projet d’extension](extension.md) conserve les dix missions existantes et réserve la chambre à la fin. Deux contrôles MuJoCo scriptés dans `tests/test_slot.py` reproduisent un contact bloquant et une extraction réussie par rotation de la pince. Les autres scènes contraintes, les bacs étiquetés, le juge de dommages et la chambre restent à réaliser. Le protocole expérimental des missions 1 à 10 est inchangé.

La suite du 19 décembre a donné 120 tests réussis et 3 tests Isaac Sim ignorés en 42,33 s. Ruff, le contrôle du format et mypy ont réussi.

## 18 décembre · Environnement et portée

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

### Missions 1 à 5 et bilan de la graine 42

Pour compléter la série, cinq essais de développement ont été exécutés successivement avec la révision `fd42da2`, GPT-6.3 Astra dans Codex CLI 0.177.3, MuJoCo 4.2.0 et le niveau C. Chaque mission est repartie de zéro. Les plafonds en actions et en temps sont ceux du [protocole v1](science.md). Les mesures 3D par pixel et le LiDAR étaient disponibles.

| Mission | Actions | Temps réel | Temps simulé | Collisions | Verdict | Réponse ou mesure |
|---|---:|---:|---:|---:|---|---|
| 1. Décrire le mobilier | 13 | 29,03 s | 44,80 s | 0 | Réussite | 2 tables, 2 chaises, 1 étagère |
| 2. Compter les objets rouges | 19 | 66,16 s | 68,92 s | 0 | Réussite | 3 objets rouges signalés |
| 3. Explorer et inventorier | 20 | 60,92 s | 57,84 s | 0 | Réussite | 2 tables visitées · 3 cubes, 1 boîte, 1 bouteille, 1 tasse |
| 4. Rejoindre une table | 8 | 18,17 s | 17,57 s | 0 | Réussite | Bord à 65,21 cm · écart de cap de 0,03° |
| 5. Localiser le cube rouge | 5 | 11,59 s | 9,73 s | 0 | Réussite | Erreur de localisation de 1,59 mm |

En mission 3, les distances minimales du centre du robot au bord de chaque table étaient de 70,18 cm et 67,05 cm, pour un maximum autorisé de 1 m. En mission 4, le juge a contrôlé la stabilité de la base pendant la dernière demi-seconde simulée. La commande de sécurité `stop` est hors budget. Le journal de cette mission contient donc neuf appels robotiques pour huit actions décomptées.

Sur la graine 42 uniquement, les missions 1 à 10 ont donné **10 réussites sur 10**, 238 actions et aucune collision enregistrée. La somme des temps de mission atteint 542,80 s, hors démarrage et arrêt des simulations. Les verdicts recalculés à partir des traces privées concordent avec les résultats initiaux. L’autre essai de saisie, avec la graine 43, reste hors de ce bilan.

Ces observations concernent une seule disposition par mission. Les quantités de mobilier et les catégories d’objets sont fixes. Elles ne suffisent pas à établir la robustesse du système ou les performances du modèle seul. Aucun coût n’est déduit du nombre de jetons communiqué par Codex.

### Missions 7 à 10

Un essai par mission, avec la révision `f53d359`, le modèle `gpt-6.3-astra` piloté par Codex CLI 0.177.3, MuJoCo 4.2.0, la graine 42 et le niveau C. Chaque essai a utilisé une nouvelle simulation et une conversation indépendante. Le modèle a choisi ses mesures et ses actions sans intervention de l’opérateur. Les durées réelles excluent le démarrage du simulateur.

| Mission | Actions | Temps réel | Temps simulé | Collisions | Verdict | Mesure |
|---|---:|---:|---:|---:|---|---|
| 7. Empilage | 36 | 73,06 s | 66,80 s | 0 | Réussite | Décalage maximal de 5,23 mm pour une tolérance de 12 mm |
| 8. Transport | 38 | 89,14 s | 89,03 s | 0 | Réussite | Levée de 20,38 cm et dépôt sur la table opposée |
| 9. Tri | 46 | 92,70 s | 90,23 s | 0 | Réussite | 3 cubes sur 3 dans leurs bandes |
| 10. Relocalisation | 35 | 66,64 s | 43,46 s | 0 | Réussite | Déplacement de 75,35 mm, erreur 3D de 2,10 mm |

La tour était constituée des cubes vert, rouge et bleu, du bas vers le haut. En transport, les points de prise et de dépôt étaient séparés de 2,84 m dans le plan horizontal. Les 481 échantillons entre le premier et le dernier contact bilatéral ont tous montré un contact avec les deux doigts. Pour la mission 10, le modèle connaissait le numéro de l’appel déclenchant l’impulsion. La mesure porte sur la relocalisation après une perturbation annoncée.

Pour reproduire un essai avec le quota du compte, utiliser la commande ci-dessous en remplaçant le numéro de mission par 7, 8, 9 ou 10. Choisir un répertoire neuf pour une nouvelle série. Les traces restent privées. Ces mesures décrivent quatre exécutions individuelles en mode développement. Il faut d’autres graines et répétitions pour estimer la fiabilité du système.

```sh
uv run robobench astra --mission 7 --seed 42 --level C --allow-remote --runs runs/astra-7-10
uv run robobench report --runs runs/astra-7-10 --out reports/astra-7-10
```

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
