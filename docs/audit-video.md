# Rendus vidéo · mesures du 20 décembre 2026

Sur trois extraits de la revue, le pic privé par rendu baisse de **44 à 46 %**.
Le temps CPU cumulé passe de **55,49 à 45,59 s**. La durée totale observée
reste voisine de 72 s. Les trois MP4 avant et après sont identiques octet
par octet. Le [mode opératoire](videos.md#revue-des-références-v32) décrit les
verrous, la configuration et la reprise.

## Diagnostic

Le signalement initial faisait état d’environ 3,3 Gio privés et de listes
de scènes communes à plusieurs sessions. Lors du relevé de processus, ces
rendus étaient déjà terminés. Une suite pytest du dépôt occupait environ
894 Mio privés à ce moment. Son lanceur Python occupait moins de 1 Mio.
Les relations parent-enfant distinguent lanceurs, interpréteurs actifs
et outils d’autres projets. Aucun processus préexistant n’a été arrêté.
Le pic de 3,3 Gio reste une observation du diagnostic initial.

À la révision `61fba94`, ni script suivi ni générateur de `build/reviewfilm.py`
n’a été retrouvé dans la copie de travail ou l’historique Git disponible.
L’original local avait pour SHA-256
`ae6bf758f84165c19e3cf6f472c48060e6356c1baafb1dc1fbce4fd8260836e2`.
`reviewrec.py` produit les données, `reviewold.py` instancie les anciennes
scènes et `gallerydata.py` lit les titres. Le [Studio du café](../src/robobench/cafe/film.py)
et [Rig](../src/robobench/v3/runtime.py) étaient déjà suivis.
Le [montage](../src/robobench/reviewfilm.py), les [vues](../src/robobench/review_frames.py)
et le [lecteur](../src/robobench/review_poses.py) sont désormais dans le paquet.
Seul le petit lanceur de compatibilité fait exception à l’exclusion de `build/`.

| Poste | Observation et changement |
| --- | --- |
| Plusieurs sessions | Deux processus pouvaient tester la même absence puis écrire dans le même `N.fast.mp4`. La réservation par scène précède la vérification et couvre la publication. Le nombre de rendus simultanés est plafonné séparément. |
| Import de NumPy | Sur ce PC, Python passe d’environ 6 à 498 Mio privés à l’import, contre 16 Mio avec un fil OpenBLAS. Les deux commandes de montage 3D choisissent un fil par défaut, sans écraser un réglage existant. Les simulations et juges ne reçoivent aucun nouveau réglage du projet. |
| Trajectoires | L’ancien code matérialisait les deux tableaux avant de vérifier la sortie. Le NPZ de la mission 28 pèse 37,8 Mio. Le lecteur parcourt les membres NPY en ordre chronologique, conserve une ligne par tableau et n’ouvre les voyants que si nécessaire. Les fichiers sont fermés même sur erreur. |
| Bandeaux | Les 120 entrées de 1 280 × 120 × 3 octets pouvaient retenir 52,73 Mio par processus. Une seule entrée de 0,44 Mio suffit aux images consécutives. Elle est libérée en fin de scène. |
| Images | Un seul tampon RGB de 5,93 Mio est réutilisé après chaque écriture synchrone. Les poses, les couleurs des voyants, les trois caméras, les ombres et l’anticrénelage sont conservés. Le studio et le robot sont fermés dans cet ordre. |
| FFmpeg | Les arrêts de 78 et 80 images sont produits par `tpad` après conversion YUV. Le trafic évité entre Python et FFmpeg représente 156 copies RGB, soit 925,49 Mio par film. La fermeture du tube, l’attente, les erreurs, les interruptions et la validation sont gérées [au même endroit](../src/robobench/film_io.py). |

## Comparaison sur trajectoires enregistrées

Windows, Python 3.12.13, NumPy 2.5.5, MuJoCo 4.2.0, FFmpeg 9.0.1.
Un processus neuf par scène et par version. Les extraits utilisent 47 indices
répartis sur la plage de montage, puis la dernière pose. Pour les reproduire,
prendre `r = range(0, last, 4 * speed)`, puis
`r[round(j * (len(r) - 1) / 46)]` pour `j` de 0 à 46 inclus.
Les trois extraits comportent chacun 204 images avec les arrêts, soit
8,16 s. La copie de mesure seule sélectionne ces indices. Le montage normal
conserve chaque pas d’origine, les vitesses ×1, ×2 et ×3 et les transitions.

Le pic est le maximum de la somme des octets privés de Python et de ses
enfants actifs, échantillonnée toutes les 10 ms via `GetProcessMemoryInfo`.
Le CPU cumule les temps utilisateur et noyau via `GetProcessTimes`, enfants
inclus. Le chronométrage inclut les imports du montage, le calcul des
empreintes RGB, l’encodage et la validation. Il exclut le démarrage de
l’interpréteur. Les colonnes indiquent **avant → après**.

| Mission | Pic privé (Mio) | CPU (s) | Temps écoulé (s) |
| --- | ---: | ---: | ---: |
| 8 · Transfert entre tables | 1 234,00 → 682,50 | 17,88 → 14,30 | 25,33 → 22,93 |
| 24 · Chambre habitée | 1 292,89 → 692,34 | 19,22 → 15,95 | 20,45 → 23,87 |
| 28 · Atelier avec voyants | 1 255,64 → 700,68 | 18,39 → 15,34 | 26,56 → 25,40 |

Un seul passage réussi par configuration, sur une machine partagée. Les
erreurs Windows de chargement de MuJoCo avant encodage ont nécessité des
relances et ne figurent pas dans les durées. La mission 24 prend 3,42 s
de plus malgré la baisse du CPU. Les arrêts occupent une fraction élevée
des extraits. Ces écarts ne prédisent ni le temps d’un film entier ni le
pic de plusieurs sessions. Le coût GPU et le chemin NVENC n’ont pas été mesurés.

## Reprise et contrôles

| Mission déjà produite | Pic privé (Mio) | CPU (s) | Temps écoulé (s) |
| --- | ---: | ---: | ---: |
| 8 | 522,39 → 12,23 | 1,25 → 0,17 | 3,93 → 0,69 |
| 24 | 547,47 → 12,25 | 1,28 → 0,33 | 4,27 → 0,98 |
| 28 | 557,29 → 12,21 | 1,20 → 0,30 | 7,27 → 0,52 |

- Les reprises avec fiche ne lancent ni MuJoCo ni FFmpeg. Une copie de
  l’ancien film 8 a aussi passé une validation intégrale sans réencodage
  puis deux reprises par les deux points d’entrée.
- Les 20 026 poses du calendrier vidéo des 27 trajectoires compatibles et
  leurs éventuels voyants ont été comparés octet par octet à la lecture
  NumPy d’origine. Les nombres d’images attendus correspondent aux durées
  archivées localement. Aucun film complet n’a été recalculé.
- Les empreintes SHA-256 des 48 images RGB successives et des MP4 concordent
  pour chaque paire. Le décodage confirme le H.264, 1 920 × 1 080, 25 i/s,
  YUV 4:2:0 et la matrice BT.709. Le préréglage x264 `superfast`, le CRF 18
  et le GOP de 50 sont inchangés.
- Un extrait supplémentaire du café, avec huit vues calculées et 231 images
  encodées, conserve exactement le MP4 et les chapitres. Il utilise toujours
  son profil x264 `veryfast` CRF 16. Aucune campagne IA, aucun nouveau score.

## Deux sessions simultanées

Deux interpréteurs indépendants ont partagé le répertoire de sortie et les
verrous du dépôt avec `--jobs 2`. Seule la sélection des 48 poses par extrait
était réduite comme ci-dessus. Chaque passage est parti d’une barrière commune.

1. A a demandé 8 et 24, B a demandé 8 et 28. Les deux demandes pour 8
   sont arrivées à 5 ms d’intervalle. B a attendu le verrou 16,86 s puis
   réutilisé le résultat de A. Windows a renvoyé `WinError 6` à B au chargement
   de MuJoCo pour 28, avant le calcul des images. A a terminé 8 et 24.
2. La reprise a conservé les deux extraits validés et leurs fiches.
   A a demandé 8, 24 et 26, B a demandé 8, 28 et 26. Les encodeurs de 26
   et 28 ont fonctionné ensemble pendant 6,33 s. B a réutilisé 26. Les
   deux processus ont terminé avec le code 0 et aucun enfant actif.

| Passage | Pic privé cumulé des processus | Pic CPU des sessions | Temps CPU | Durée |
| --- | ---: | ---: | ---: | ---: |
| Premier, interrompu pour B | 721,4 Mio | 31,1 % | 26,89 s | 24,49 s |
| Reprise, deux encodeurs simultanés | 1 379,5 Mio | 21,5 % | 28,75 s | 20,64 s |

Un groupe de processus Windows regroupe Python, ses lanceurs, FFmpeg et
FFprobe. Le pic privé est la plus grande somme observée au même instant.
Windows a aussi enregistré un pic de mémoire engagée de 1 385,6 Mio pour
le groupe à la reprise. Les pics CPU sont rapportés aux 16 processeurs
logiques, sur les fenêtres glissantes disponibles d’au moins une seconde
(1,01 s et 1,15 s pour les deux maxima). La machine entière a atteint 100 %
pendant les deux passages. L’échantillonnage irrégulier sous charge peut
masquer des pointes plus brèves. Les mesures commencent à la barrière.

Le comptage des lancements de FFmpeg distingue les encodages des décodages.
Sur les deux passages réunis, chacune des scènes 8, 24, 26 et 28 a donné
exactement **un encodage et un décodage de contrôle**. Les quatre extraits
ont chacun 204 images, soit 8,16 s en 1 920 × 1 080 à 25 i/s. Les empreintes
des trois extraits déjà mesurés en série concordent avec celles de cet essai.

### Comparaison des limites entre les deux sessions

L’essai avec `--jobs 1` reprend les conditions du passage réussi à deux
places, avec A sur 8, 24 et 26 et B sur 8, 28 et 26. Les deux sessions
démarrent ensemble. Seuls les extraits 8 et 24 et leurs fiches étaient
présents au démarrage. Chaque essai calcule 48 poses de la scène 26 et
48 de la scène 28. Le passage interrompu pour B est exclu de la comparaison.

| Mesure pour les deux sessions et leurs enfants | `--jobs 1` | `--jobs 2` |
| --- | ---: | ---: |
| Pic privé mesuré au même instant | 722,6 Mio | 1 379,5 Mio |
| Pic de mémoire engagée du groupe Windows | 731,9 Mio | 1 385,6 Mio |
| Pic CPU sur 16 processeurs logiques | 22,7 % | 21,5 % |
| CPU moyen | 3,6 % | 8,7 % |
| Temps CPU cumulé | 27,92 s | 28,75 s |
| Durée du passage | 47,89 s | 20,64 s |
| Rendus simultanés au maximum | 1 | 2 |
| Chevauchement des deux encodeurs | 0 s | 6,33 s |

Avec une place, B a demandé le rendu de 28 pendant que A occupait la
place pour 26. B a attendu 13,68 s. A a libéré le verrou à 14,145 s,
après le contrôle du MP4, puis B l’a acquis à 14,294 s. Les intervalles
de réservation et ceux des encodeurs sont disjoints. Un seul encodage par
nouvel extrait, réutilisation de 26 par B et aucun processus restant.
Les quatre MP4 ont les mêmes empreintes SHA-256 dans les deux configurations.

La place unique réduit le pic privé de 656,9 Mio (47,6 %). Le pic CPU
observé augmente de 1,2 point. La machine entière a atteint 100 % pendant
les deux essais. Avec un passage par configuration et des fenêtres de
pic de 1,25 s et 1,15 s respectivement, on ne peut pas attribuer ce faible
écart au seul réglage de concurrence.

### Deux limites différentes

Avant correction, un test avec deux processus sans images a reproduit une
asymétrie. Si A occupait la place 0 avec `--jobs 1`, B pouvait réserver la
place 1 avec `--jobs 2`. Dans l’ordre inverse, A attendait. Chaque processus
connaissait seulement son propre plafond.

La revue déclare maintenant sa limite pour toute la commande. Avant chaque
admission, un verrou commun protège la lecture des limites actives, le
comptage de toutes les places occupées et la réservation. Le plafond est
le minimum des limites actives. Les déclarations sont des verrous du système
et cessent de compter dès que le processus se termine. Les [tests de
régression](../tests/test_reviewfilm.py) couvrent les deux ordres, deux
limites à 2, l’intervalle entre deux scènes, une place de numéro supérieur
encore occupée et un arrêt brutal.

Pour le contrôle vidéo, A a demandé 8, 24 et 26 avec `--jobs 1`, et B a
demandé 8, 28 et 26 avec `--jobs 2`. Le test a imposé l’ordre qui révélait
le défaut. Les extraits 8 et 24 étaient déjà validés. Chaque nouvel
extrait est limité à 48 poses et 204 images encodées.

| Événement vérifié | Temps depuis le départ |
| --- | ---: |
| A réserve la place pour 26 | 1,404 s |
| B demande une place pour 28 | 1,452 s |
| A libère la place après validation | 58,662 s |
| B obtient la place pour 28 | 154,633 s |
| B libère la place après validation | 191,249 s |
| B réutilise la vidéo 26 produite par A | 210,285 s |

Un seul rendu actif au maximum. Aucun chevauchement des deux encodeurs.
Les scènes 26 et 28 ont été encodées une fois chacune. Les deux sessions
ont terminé avec le code 0 et aucun enfant actif. Les quatre empreintes
MP4 sont identiques à celles des deux configurations précédentes.

Le groupe des deux sessions a atteint 730,9 Mio privés et 12,3 % de CPU
observé sur 16 processeurs logiques, avec 30,64 s de CPU cumulé. La machine
a atteint 100 % de charge et l’intervalle entre mesures a parfois atteint
2,51 s. Un rendu v4 indépendant a utilisé le même répertoire de verrous
pendant l’attente de B. La durée de 212,12 s inclut cette attente. Les
processus externes sont exclus des compteurs du groupe.

### Trois sessions et retour à deux places

Deux commandes de revue ont demandé les scènes 8, 26, 28 pour A et
24, 28, 26 pour B, toutes deux avec `--jobs 2`. La troisième, C, a
déclaré `--jobs 1` pour la scène 6 après le démarrage des deux premiers
encodeurs. Les trois processus utilisaient le même répertoire de verrous,
isolé des autres travaux de la machine, et une destination initialement vide.
Des points de synchronisation ont fixé l’ordre des demandes sans modifier
les décisions du gestionnaire. Les temps partent du signal de départ.

| Temps | Événement observé | Plafond |
| ---: | --- | ---: |
| 0,240 s | A et B ont obtenu les deux places pour 8 et 24. | 2 |
| 8,248 s | C déclare sa limite. Les deux rendus déjà engagés continuent. | 1 |
| 21,929 s | Le rendu 8 a libéré une place à 21,767 s. Le rendu 24 suffit à bloquer C. | 1 |
| 21,976 s | La dernière des deux places est libérée. | 1 |
| 22,207 s | C obtient une place pour 6. Les demandes de A et B sont bloquées. | 1 |
| 35,605 s | C libère sa place et reste inscrite pour vérifier la limite entre scènes. | 1 |
| 35,728 s | A obtient une place pour 26. | 1 |
| 35,871 s | B se voit encore refuser une place pour 28. | 1 |
| 35,884 s | C termine sa session. | 2 |
| 36,153 s | B obtient la deuxième place sans redémarrage de A ou B. | 2 |

La baisse s’applique aux nouvelles admissions, sans interrompre les
rendus en cours. Après la sortie de C, les deux encodeurs ont fonctionné
ensemble pendant 5,74 s. Le délai observé de 268 ms avant l’admission de
B dépend de la boucle d’attente et de la charge de la machine.

Les sept demandes ont donné cinq encodages et deux réutilisations
croisées pour 26 et 28. Chaque extrait de 48 poses a passé le contrôle
du flux et le décodage de 204 images en 1 920 × 1 080 à 25 images/s.
Les empreintes SHA-256 des quatre MP4 déjà mesurés sont inchangées.
Les trois commandes ont terminé avec le code 0 et aucun enfant actif.

Sur 46,61 s, le groupe a consommé 66,20 s de CPU et atteint 1 402,4 Mio
privés et 33,9 % du CPU sur 16 processeurs logiques (fenêtre de 1,004 s).
Les 202 relevés sont espacés en moyenne de 232 ms, avec un intervalle
maximal de 1,41 s. La charge totale de la machine a atteint 100 %.
Les admissions ont été horodatées directement dans les trois processus.
Les attentes imposées et la charge externe limitent la comparaison des durées.

### Arrêt brutal de la session à une place

Même répartition des scènes et mêmes limites, avec un dossier de verrous
commun aux trois processus et réservé au test. Un premier essai a échoué
au chargement de MuJoCo dans C (`WinError 6`), avant le lancement de son
encodeur. Les mesures suivantes proviennent du second essai, après chargement
de MuJoCo dans les trois processus avant le signal de départ.

Le superviseur a appelé `TerminateProcess` sur le seul interpréteur de C
après 12 écritures d’images complètes pour la scène 6. Il a gardé un
accès en lecture aux compteurs de son FFmpeg pour observer sa fin sans
l’interrompre. A et B avaient déjà reçu des refus pour les scènes 26 et 28.

| Temps depuis le départ | Observation |
| ---: | --- |
| 4,194 s | C déclare sa limite pendant les rendus 8 et 24. |
| 13,559 s | C obtient seule la place de rendu. |
| 16,267 s | Le superviseur demande l’arrêt forcé de C. |
| 17,628 s | Windows signale la fin de Python, code 87. |
| 17,631 s | Les deux déclarations de limite à 1 et le verrou de la scène 6 ont pu être repris. |
| 17,774 s | B obtient la première place. |
| 17,800 s | A obtient la seconde place. |
| 18,489 s | Le superviseur constate la fin de FFmpeg, code 0. |
| 18,890 s puis 19,861 s | Les deux nouveaux encodeurs démarrent. |

Les deux places ont été réattribuées **172 ms après la fin observée de
Python**, soit 1,533 s après la demande d’arrêt. Les deux nouveaux encodeurs
ont travaillé en parallèle pendant 4,42 s. Les 14 fichiers de verrouillage
ont tous pu être verrouillés simultanément à la fin du test.

FFmpeg a continué brièvement après la mort de C. Les heures de sortie
Windows des deux processus donnent un écart de **872 ms**. L’encodeur s’est
terminé seul avant le démarrage du suivant. Aucun processus du groupe
n’est resté actif. L’arrêt brutal a laissé un MP4 temporaire de 1 387 107
octets, retiré après vérification. La scène 6 n’a ni vidéo publiée ni reçu
de validation. Les quatre extraits terminés ont les mêmes empreintes que
lors de la sortie normale. Les scènes 26 et 28 ont été réutilisées une
fois chacune.

Le [test de régression](../tests/test_reviewfilm.py) envoie trois images
synthétiques de 64 × 64 à FFmpeg, puis quitte Python sans exécuter les
blocs de nettoyage. Il vérifie la fin du flux, la reprise du verrou de
scène et la disponibilité des deux places.

### Nettoyage automatique et reprise après arrêt brutal

Le même test Windows a été répété après ajout du
[nettoyage automatique](videos.md#nettoyage-après-interruption).
Les sessions A et B ont demandé respectivement 8, 26, 28 et 24, 28, 26
avec `--jobs 2`. C a rejoint les deux sessions avec `--jobs 1` pour la
scène 6. Les trois processus partageaient un répertoire de verrous isolé
et une même destination vide au départ. Chaque extrait était limité à
48 poses. Le superviseur a arrêté le seul Python de C après 12 images.

| Temps depuis le départ | Observation |
| ---: | --- |
| 25,972 s | Le contrôle laisse le dossier actif intact. Le superviseur demande l’arrêt de C. |
| 26,119 s | Windows signale la fin de Python. Son FFmpeg continue à écrire. |
| 26,183 et 26,248 s | B puis A examinent le fichier de 786 480 octets et le conservent. |
| 26,969 s | Le superviseur constate la fin autonome de FFmpeg, code 0. |
| 34,841 s | B supprime automatiquement le dossier abandonné et son MP4 de 1 387 107 octets. |

Les deux places ont été reprises **127 ms après la fin observée de Python**.
Les heures de sortie fournies par Windows donnent 902 ms entre la fin de C
et celle de son encodeur. Les deux encodeurs suivants ont travaillé ensemble
pendant 5,51 s. Les 14 verrous communs ont pu être repris simultanément.
Aucun processus du groupe, fichier temporaire, ni résultat partiel publié
ne subsistait à la fin de cette phase.

| Passage sur les scènes 8, 24, 6, 26 et 28 | Encodages | Réutilisations | Durée de la commande |
| --- | ---: | ---: | ---: |
| Reprise après l’arrêt | 1 (scène 6) | 4 | 8,49 s |
| Relance à chaud | 0 | 5 | 0,28 s |

Les temps vont du signal de départ de la commande à sa sortie, hors
chargement des modules. Les quatre vidéos déjà validées et leurs reçus
ont conservé des dates de modification antérieures à la reprise.
L’extrait 6 a passé la vérification du flux et le décodage de 204 images.
Les cinq MP4 ont les mêmes empreintes SHA-256 que les extraits sans
interruption. La relance à chaud a préservé les dix fichiers sans
exécuter FFmpeg ni FFprobe.
