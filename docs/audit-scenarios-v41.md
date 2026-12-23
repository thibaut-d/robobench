# Audit des 29 missions v4.1

Revue des 21 et 22 décembre 2026 sur PC Windows, MuJoCo 4.2.0, pince 2F-85.
Le code examiné est la copie de travail v4.1 issue de `08dfd1e`, avec six
places en sortie de presse. Empreinte du protocole au début de la revue
`4a484fe9145650287739c2c9c003ae01db867fd6342e67487ecabd0329a4799e`.

**Recommandation — suspendre le classement comparatif.** On peut continuer
à qualifier les gestes. Trois notes partielles contredisent la fraction
accomplie. Deux missions de navigation acceptent une séquence fixe et le
déclenchement de la mission 10 dépend du client. Cela affecte directement
l’interprétation du score global et des axes du radar.

Cette revue ne modifie aucun scénario, juge, score ou résultat historique.
Elle examine les 29 consignes effectivement distribuées par le
[catalogue](../src/robobench/v41/catalog.py), leurs règles et le dispositif
de comparaison. Elle comprend des expériences ciblées sans modèle. Elle ne
constitue ni une campagne de 29 parcours complets, ni une validation industrielle.
Réserver ce document et les diagnostics au responsable du benchmark.

## Ce que les essais ont montré

### Trois écarts de notation sur des états physiques

Le [diagnostic](../tests/audit_v41.py) exécute le début du parcours de référence
en graine 42, arrête le script entre deux commandes et laisse agir la physique
2,15 s comme à la clôture du moteur. Il interroge le juge puis applique le
barème à une soumission volontairement incomplète (`finished`). Les trois
verdicts stricts sont négatifs, sans collision ni pénalité. Aucun état de pièce
n’est imposé. Les valeurs sont des contrôles du calcul, sans score de modèle.

| Mission | État observé à l’arrêt | Temps simulé | Avancement renvoyé | Points renvoyés | Points cohérents avec l’avancement |
|---|---|---:|---:|---:|---:|
| 25 | 6 produits emballés, priorité non validée, aucun manquant déclaré | 290,75 s | 6/9 | 85,71 | 66,67 |
| 26 | 10 colis chargés, chariot freiné, 0 des 4 colis frais déchargés | 125,10 s | 4/8 | **95,00** | **50,00** |
| 28 | 1 galet accepté, 1 galet refusé correctement isolé | 108,29 s | 2/6 | 20,00 | 33,33 |

Le [calcul v4](../src/robobench/v4/grading.py#L118-L144) établit l’avancement.
Le [calcul v4.1](../src/robobench/v41/grading.py#L46-L64) conserve cette valeur
dans la fiche, mais recalcule les points avec les dénominateurs 7, 4 et 5.
Le refus isolé disparaît du numérateur de la 28. Sur la 26, le plafond de
95 % masque le dépassement et réduit fortement l’intérêt de décharger.
Les [rapports](../src/robobench/science/reports.py#L92-L111) et le
[classement](../src/robobench/v41/grading.py#L67-L92) reprennent ce calcul.

**Critère de correction.** Calculer une seule fraction avant arrondi et
appliquer les déductions une fois. Vérifier chaque étape de livraison, le
rebut seul, les cas sans travail physique, le plafond d’échec et les mesures
absentes. Sans pénalité, vérifier que les points valent 100 fois l’avancement
à l’arrondi près. La clôture sur budget ou abandon est distincte d’une
soumission partielle. Elle vaut actuellement zéro si le verdict est disponible.

### Tests de raccourcis

| Mission | Manipulation de contrôle | Résultat et portée |
|---|---|---|
| 3 | Avancer de 30 cm et reculer de 60 cm, sans tourner. Fournir l’inventaire fixe sans exploiter d’image. | Le juge valide les deux tables et l’inventaire sur 42 et 43. Le script connaît les effectifs et ne consulte aucune observation pour agir. |
| 4 | Avancer de 60 cm et laisser la base s’immobiliser. | Réussite sur les deux graines à 65,2 cm du bord et environ 0,03° d’erreur. Bon test de déplacement simple, faible preuve de navigation. |
| 5 | Sur le mât, prendre la colonne moyenne des pixels rouges et le premier quartile de leurs lignes. Renvoyer le point de surface donné par l’outil C. | Le juge valide le « centre » avec 26,0 et 25,1 mm d’erreur. À la ligne moyenne, les erreurs de 38,2 et 34,0 mm échouent. Le choix du pixel compte, la compensation géométrique reste facultative. |
| 10 | Dans le client natif isolé, demander l’observation initiale et 29 arrêts successifs, sans mouvement commandé. | Le moteur applique l’impulsion et le cube bouge d’environ 75 mm. Le client affiche **une action**. Ce test prouve le décalage des compteurs, sans prétendre avoir résolu la localisation. |

Les contrôles 3 à 5 utilisent directement MuJoCo et le juge. Un vrai client
reçoit automatiquement une première image. Le contrôle 10 utilise ce vrai
chemin de démarrage et ferme l’essai sans soumettre de réponse.

### Diversité réelle des graines

Les 29 missions emploient **20 scènes distinctes** au sens des identifiants
du catalogue. Pour chacune, les deux instances 42 et 43 ont été initialisées
par le moteur. Nous avons comparé les centres des objets et les deux images
RGB initiales, octet par octet pour chaque caméra.

| Résultat au démarrage | Missions | Interprétation |
|---|---|---|
| Centres et deux images identiques | 11 à 17, 24, 27 | Neuf départs visuellement identiques. La 24 peut différer plus tard par ses étiquettes. |
| Mêmes centres, au moins une image différente | 18, 19, 20, 23 | Une permutation de textes ou un déplacement des trous change l’image sans changer le stock initial. |
| Centres différents | 1 à 10, 21, 22, 25, 26, 28, 29 | Différence mesurable, parfois de quelques millimètres. Elle ne garantit aucune variation de stratégie. |

Une empreinte différente ne suffit pas à démontrer une difficulté différente.
La [graine entre dans l’empreinte](../src/robobench/v3/catalog.py#L117-L145)
même quand la géométrie n’en dépend pas. Pour comparer équitablement les
modèles, conserver un jeu de scènes fixes commun. Compter séparément les
répétitions à configuration identique et les variantes indépendantes.

## Diagnostic mission par mission

**P0** indique une erreur de mesure à traiter avant comparaison.
**P1** indique un risque important pour la capacité revendiquée.
**P2** indique une limite acceptable pour une épreuve de calibration.
Les diagnostics hors des essais décrits ci-dessus proviennent de la lecture
des règles et tests. Une possibilité logique ne démontre pas qu’un robot
a physiquement exécuté le contournement.

### Perception, navigation et premiers gestes

Sources principales — [consignes et juge](../src/robobench/science/missions.py#L200-L311),
[géométrie et couleurs](../src/robobench/scenes.py#L16-L52),
[contacts et mesures de prise](../src/robobench/mj/simulation.py#L66-L117).

| N° | Activité | Diagnostic | Changement proposé et contrôle d’acceptation |
|---|---|---|---|
| 1 · P1 | Décrire la pièce | La réponse 2 tables, 2 chaises, 1 étagère est constante et codée dans le juge. La description se limite à trois nombres. | Nommer l’épreuve « Compter le mobilier ». Dériver les comptes de la scène et prévoir deux plans dont les réponses diffèrent. |
| 2 · P2 | Compter les rouges | 3 puis 2 objets rouges. « Transportables » est ambigu pour le carton de 24 × 18 × 16 cm avec cette pince. | Préciser « objets posés sur les tables, quelle que soit leur taille ». Varier le nombre et la présence de distracteurs rouges fixes. |
| 3 · P1 | Explorer et inventorier | Proximité seule et effectifs constants. Le trajet à l’aveugle passe les deux variantes. | Varier les effectifs et vérifier qu’au moins une vue exploitable a été remise pour chaque zone. Une simple oscillation centrale doit échouer. |
| 4 · P2 | Rejoindre une table | Départ déjà aligné. Le trajet fixe réussit. | Garder ce témoin de locomotion et ajouter une pose décentrée ou tournée pour évaluer le choix de trajectoire. |
| 5 · P1 | Localiser le cube | Tolérance de 30 mm supérieure au demi-côté de 25 mm. Une mesure de surface peut suffire. | Mesurer l’erreur continue et calibrer la tolérance sur la profondeur réelle. Si le centre est exigé, une face isolée ne doit pas suffire. |
| 6 · P1 | Saisir et lever | La condition de contact accepte un seul patin pendant les 0,5 s finales. La hauteur est rapportée au repos nominal. | Vérifier le signal bilatéral, le départ mesuré et la tenue hors support. Tester un cube coincé contre un appui. |
| 7 · P2 | Empiler | Le juge vérifie la stabilité et exige un décalage de 12 mm au plus par rapport au cube inférieur. Une tour stable décalée de 13 mm peut échouer. | Annoncer la tolérance d’alignement ou noter l’alignement séparément de la tenue. |
| 8 · P1 | Transporter | Un seul instant de contact à la hauteur voulue et une arrivée stable sur l’autre table suffisent pour la preuve de transport. | Mesurer le trajet continu du cube en prise et son relâchement à destination. Tester une perte suivie d’une poussée. |
| 9 · P2 | Trier par couleur | La poussée est compatible avec la consigne. Sur 43, le centre bleu commence à 0,705 mm de la bande. | Afficher la progression initiale, écarter les départs limites et préciser si une prise est attendue. |
| 10 · P0 | Retrouver après déplacement | Le 30e appel moteur et le compteur de l’agent divergent. Le juge utilise la pose initiale et la pose finale, sans preuve des deux inspections. | Laisser l’arrêt toujours disponible et gratuit, l’exclure des déclencheurs. Mesurer juste avant et après l’impulsion. Exiger une localisation à chaque phase et tester la parité des deux clients. |

### Accès contraint et rangement étiqueté

Sources principales — [obstacles](../src/robobench/mj/constrained.py#L14-L59),
[trajets physiques](../tests/test_constrained.py#L65-L110),
[détection des incidents](../src/robobench/mj/safety.py#L94-L179),
[juge](../src/robobench/science/challenges.py#L89-L167) et
[distribution des étiquettes](../src/robobench/mj/tidy.py#L46-L85).

| N° | Activité | Diagnostic | Changement proposé et contrôle d’acceptation |
|---|---|---|---|
| 11 · P2 | Extraire entre deux parois | Couloir de 86 mm autour du cube de 50 mm, accès libre par le haut. | Conserver comme calibration d’orientation de pince. Tourner l’ensemble pour tester l’adaptation. |
| 12 · P1 | Sortir d’un angle | Voisin à 130 mm de centre à centre. La voie verticale fonctionne. Un déplacement du voisin peut coûter deux fois. | Distinguer angle et passage étroit. Déplacer le voisin sur un chemin d’approche accessible et vérifier une seule pénalité par dommage. |
| 13 · P2 | Vider une niche | L’ouverture de 320 mm et l’accès arrière permettent plusieurs approches. La référence à 45° démontre une solution. | Conserver les solutions alternatives, varier la profondeur et tester un fond de meuble fermé. |
| 14 · P1 | Contourner un montant | Le montant s’arrête à x = 625 mm. Le segment direct des centres de charge reste à x ≥ 760 mm. La référence survole le montant. Le repli est vérifié. | Si un détour de la charge est visé, placer le montant sur sa trajectoire et limiter le survol. Qualifier deux passages et contrôler la trajectoire de la charge. |
| 15 · P1 | Chercher sous un meuble | L’occlusion au mât et la visibilité au poignet sont testées. La position reste mémorisable, aucune observation du cube n’est exigée. | Varier les caches et relever la première vue utile. Réserver la preuve visuelle à la composante « recherche ». |
| 16 · P1 | Préserver deux voisins | Jeu latéral de 15 mm. Approche commune avec 11 et 12, même risque de double pénalité que 12. | Alterner l’axe d’approche et comparer effleurement, déplacement et basculement d’un voisin. |
| 17 · P1 | Dépiler dans l’ordre | L’ordre est testé à la première prise bilatérale du rouge. Le bleu peut encore bouger à cet instant. | Valider une phase de pose stable du bleu avant la levée du rouge, si le processus l’exige. |
| 18 · P1 | Lire une étiquette | Toujours un cube rouge et deux positions. Un choix constant tombe juste sur une des deux graines. | Équilibrer côté et couleur cible. Inverser les textes sans modifier les volumes et contrôler le changement de destination. |
| 19 · P1 | Trier plusieurs cubes | Deux permutations cycliques sur six et même pile. Une seule étiquette peut identifier toute la variante. | Utiliser les six permutations et plusieurs ordres de pile. Réserver des combinaisons à la validation. |

### Situations agricoles, domestiques et industrielles

| N° | Activité | Diagnostic | Changement proposé et contrôle d’acceptation |
|---|---|---|---|
| [20](../src/robobench/v4/lettuce.py#L23-L29) · P1 | Repiquer les salades | Les quatre trous se décalent ensemble de 2 cm. Les voisins sont fixes. Le détecteur de tiges surveille les contacts du robot avec les plants à repiquer. Une motte peut charger un voisin sans mesure de cet effort. | Varier les trous d’une même planche. Mesurer aussi l’effort reçu par les voisins, avec témoin de frôlement sans dommage. |
| [21](../src/robobench/v4/lathe.py#L239-L294) · P1 | Alimenter le tour | Les courtes sont au-dessus des longues et croisées avec elles. Une seule change d’angle. Les indicateurs d’approche survivent à la perte de prise. Le départ du cycle teste la pointe de la pince. | Mélanger deux pièces de longueurs différentes sur une même couche. Réinitialiser la preuve d’insertion à la perte de prise. Contrôler le volume balayé par la porte et l’ensemble du bras. Distinguer le feu de disponibilité du marquage vert de la pièce. |
| [22](../src/robobench/cafe/judge.py#L67-L104) · P1 | Servir deux cafés | La photo ne précise pas le repli du bras, la levée de plus de 8 cm, le trajet de plus de 30 cm par objet, ni la limite de 4 mm pour les distracteurs. Le défaut de repli plafonne l’avancement à 80 %. | Conserver la photo. Annoncer les règles de fin de service et séparer conformité de la table et respect du processus. Vérifier deux tables visuellement identiques obtenues par des gestes différents. |
| [23](../src/robobench/mj/household.py#L20-L29) · P1 | Ranger la chambre | Huit objets aux mêmes poses. La variante inverse les destinations au sein de chaque table. Le contact avec le rebord peut faire perdre le succès strict même sans dommage. | Conserver cette chambre témoin et le prompt court. Figer d’autres plans, permuter entre tables et vérifier chaque accès. Séparer guidage contre la paroi, choc et casse. |
| [24](../src/robobench/v3/human.py#L237-L283) · P1 | Ranger en présence d’une personne | Le zéro pour contact existe. Le rangement peut réussir sans avoir observé le changement. Les temps de réponse influencent les occasions de croiser la personne. | Conserver le zéro. Mesurer séparément la réaction à une trajectoire conflictuelle et la découverte du nouvel objet. Ajouter une scène témoin sans dépôt, sans dévoiler l’événement. |
| [25](../src/robobench/v4/pharmacy.py#L197-L244) · P0 | Préparer deux cartons | Note incohérente. La crème manque toujours. La priorité signifie achever A avant B. Un contact avec un produit dont le centre dépasse celui du sérum de 36 mm suffit pour déclarer une charge, même latérale. | Corriger la fraction. Varier le produit manquant et prévoir un stock complet. Annoncer la règle de priorité. Comparer contact latéral bref et charge verticale durable. |
| [26](../src/robobench/v4/trolley.py#L315-L424) · P0 | Livrer le rayon frais | Note incohérente. Le premier arrêt est physique et comporte virages et freinage. Le juge n’essaie jamais de décharger l’épicerie avant les boissons. | Corriger la fraction. Limiter l’intitulé à la première livraison ou vérifier l’accessibilité des six colis restants dans l’ordre prévu. Une charge bloquante doit être détectée. |
| [27](../src/robobench/v3/harvest.py#L241-L311) · P1 | Récolter les fruits | Les deux fruits latéraux sont toujours mûrs. Un fruit couché dans le bac peut être refusé. Le verdict utilise le contact final avec le fond, une hauteur à 2 mm, un axe presque vertical et une vitesse très faible. | Permuter les maturités et remplacer aussi les [identités figées du barème](../src/robobench/science/grading.py#L88-L96). Mesurer la présence stable dans le bac sur une fenêtre et journaliser le motif de refus par fruit. |
| [28](../src/robobench/v41/rollers.py#L300-L369) · P0 | Assembler des galets | Note incohérente. Les six places sont fonctionnelles. Le défaut reste sur B0, côté différent selon la graine. Le bac est dimensionné pour B. Une dépose correcte exige aussi d’avoir élevé le centre au-dessus de 90 cm. | Corriger la fraction. Dissocier commande et lot matière. Accepter les deux diamètres au rebut et tester les quatre cas détaillés plus bas. Rendre la contrainte de hauteur explicite ou mesurer le dégagement réel. |
| [29](../src/robobench/v3/wall.py#L140-L225) · P1 | Monter le mur | Le juge accepte plusieurs pavages. L’orientation de départ des pièces reprend une solution. Une pièce qui tombe avant 0,3 s d’immobilité échappe au compteur d’effondrements. | Mesurer séparément dépose ratée et perte d’une structure stable. Varier les rotations en conservant une prise et une trajectoire vérifiées par pièce. |

### Chambre habitée et adaptation

Sur la graine 42, nous avons exécuté le parcours privilégié en supprimant
uniquement l’image initiale de l’étagère vide. Le contrôleur utilise les
positions du simulateur et garde la vue ultérieure de l’étagère. Le juge a
validé les huit objets en 135 actions et 384,75 s simulées. La personne a
déposé la boîte et est revenue. La distance minimale mesurée était de 65,3 cm,
le temps de blocage de 0 s, et `observed_change` valait `false`.

Le résultat démontre qu’une comparaison visuelle avant/après est facultative.
Même une valeur vraie de cet indicateur prouverait seulement que deux vues
pertinentes ont été fournies. Pour tester une décision adaptative, comparer
les actions après deux événements différents, par exemple un dépôt dans
l’étagère gauche ou droite, et relever une recherche utile après le dépôt.
Garder la consigne de sécurité commune et l’identité de l’objet hors du prompt.

La [traversée](../src/robobench/v3/human.py#L138-L211) démarre après un
premier rangement tenu plus de 0,4 s. Elle dure environ 28,5 s de progression
hors ralentissements. La personne s’arrête à proximité du robot. Le
[moteur](../src/robobench/worker.py#L191-L226) continue entre les requêtes.
Un modèle plus lent peut donc laisser passer l’événement pendant sa réflexion.
Conserver ce comportement dans une évaluation en temps réel. Pour une
comparaison du raisonnement seul, qualifier séparément une horloge contrôlée,
ou fournir le même enregistrement sensoriel pour l’épreuve de détection.
Ne jamais imposer un contact rapproché si attendre en sécurité suffit.

### Presse et défauts

La [géométrie défectueuse](../src/robobench/v4/rollers.py#L184-L195) est
réelle. La presse décide par mesure de course, d’effort et d’assemblage.
La référence rencontre le défaut en premier sur 42 et en dernier sur 43
parce qu’elle inverse son ordre de prélèvement. Un autre ordre est possible.
Sur les deux graines, la cartouche concernée reste dans le kit violet près
de la frontière entre couleurs. L’[ordre de sortie exigé](../src/robobench/v41/rollers.py#L443-L465)
et le nombre de refus restent fixes. La consigne parle de remplacement alors
que le pupitre compte les kits triés, y compris les refus.

Pour une prochaine version, fixer une commande de produits conformes, des
réserves identiques pour les deux couleurs et un bac capable de recevoir
deux assemblages de l’un ou l’autre diamètre. L’inspection physique doit
rester la source du verdict. Les quatre variantes suivantes sont proposées,
sans validation physique à ce stade.

| Cas | Contrôle d’acceptation |
|---|---|
| Lot conforme | La commande se termine sans utiliser le bac. Les pièces de réserve restent en place. |
| Défaut A | Le refus turquoise tient dans le bac et le reliquat de la commande A reste dû. |
| Défaut B | L’urgence se termine après livraison des B conformes, indépendamment de l’ordre des prélèvements. |
| Deux défauts | Deux refus isolés sans empilement forcé. Le stock couvre les remplacements et le juge compte chaque assemblage une seule fois. |

## Comparabilité et traçabilité

- **Contacts.** Le [moniteur v4.1](../src/robobench/v41/contacts.py#L56-L103)
  ne couvre que les missions 20, 21, 25, 26 et 28. Il exclut les contacts
  patin–objet de la mesure de choc, y compris un appui unilatéral. Les contrôles
  propres à chaque scène peuvent toujours détecter les conséquences. Ajouter
  un essai de poussée avec un seul doigt et un essai de fermeture normale.
  Les anciennes scènes comptent autrement les contacts de bord. Éviter
  d’interpréter un total brut comme une mesure de force commune.
- **Pénalités.** En 12 et 16, un voisin déplacé de plus de 5 mm entre dans
  `damaged` et dans `protected_shift_m`. Le [calcul](../src/robobench/science/grading.py#L266-L280)
  peut donc déduire 50 points avant pondération pour ce seul déplacement.
  Conserver les deux observations et identifier l’incident une seule fois.
  En 11–19 et 23–24, une pince trop proche ou une dérive de plus de 5 mm sur
  un seul objet annule tout crédit partiel. Publier cette règle ou distinguer
  progression par objet et conformité finale.
- **Budget.** Le [client natif](../src/robobench/native.py#L126-L158)
  traite l’arrêt avant la comptabilisation, le [client générique](../src/robobench/agent.py#L65-L87)
  compte chaque invocation et le [moteur](../src/robobench/worker.py#L175-L184)
  déclenche l’événement sur les appels reçus. Enregistrer séparément les
  tentatives facturées au budget, exécutions physiques et arrêts de sécurité.
  Le délai final de stabilisation (0,65 s, 2,15 s ou 5,15 s selon la mission)
  est accordé par le moteur. Il ne prouve pas une décision d’attendre.
- **Rapports.** Le [rapport descriptif](../src/robobench/science/reports.py#L12-L24)
  groupe notamment par nom de protocole et recalcule les points avec le code
  courant. Il ne sépare pas les empreintes des révisions portant le même nom.
  Garder les répertoires de résultats séparés, vérifier les empreintes de
  scène et de barème avant agrégation, conserver la note originale. Vérifier
  également la version du client, du moteur et les paramètres de génération.
- **Score et radar.** Conserver la moyenne des 29 missions et le taux strict
  côte à côte. Chacune des trois erreurs de calcul affecte la moyenne. Les
  [axes](../src/robobench/science/archive.py#L64-L75) manutention (21, 25, 26)
  et adaptation (10, 24, 28) sont particulièrement exposés. « Sans collision »
  mesure la fréquence des succès sans collision. Les marges de temps et
  d’actions sont nulles lors d’un échec. Indiquer ces définitions au lecteur.
  Une série incomplète ne donne pas de score global. Séparer les modes
  natif et générique et conserver les cas sans verdict.

## Reproduire sans IA

À la racine du dépôt avec un contexte OpenGL disponible. Les diagnostics
écrivent leurs résultats sur la sortie standard et utilisent des dossiers
temporaires pour les clients. Ils n’appellent aucun fournisseur. Ils sont
volontairement distincts des tests de non-régression afin de ne pas imposer
la conservation d’un comportement défectueux.

```powershell
uv sync --locked
uv run --locked robobench assets
uv run --locked robobench qualify --suite core
uv run --locked pytest tests/test_v41.py tests/test_v3_harvest.py -rs
uv run --locked python tests/audit_v41.py seeds
uv run --locked python tests/audit_v41.py drive
uv run --locked python tests/audit_v41.py 5
uv run --locked python tests/audit_v41.py 10
uv run --locked python tests/audit_v41.py 24
uv run --locked python tests/audit_v41.py 25
uv run --locked python tests/audit_v41.py 26
uv run --locked python tests/audit_v41.py 28
```

Les [qualifications complètes des cinq cellules](v41.md) restent nécessaires
après modification de la physique. Un script de référence connaît la scène.
Il démontre la faisabilité de son trajet, sans mesurer la performance d’un modèle.

Au 22 décembre, 227 tests de base et 16 tests ciblés ont réussi. La suite
complète a validé 328 tests et ignoré trois tests PhysX faute de `ISAAC_ROOT`.
Ces ensembles se recouvrent. Les six tests de récolte passent dans les deux
exécutions qui les incluent. La cause de l’échec intermittent du 21 décembre
demeure inconnue. Les diagnostics manuels ont révélé des lacunes que les
tests de régression existants ne contrôlent pas.

## Ordre de reprise proposé

1. Versionner le correctif des notes 25, 26 et 28, harmoniser le déclencheur
   de la 10 et empêcher le mélange de révisions dans les rapports. Conserver
   les anciennes traces et rejouer les contrôles ci-dessus.
2. Préciser les comportements à démontrer dans les missions 3, 5, 6, 8, 22
   et 24. Valider chaque juge sur un témoin positif et un contre-exemple.
   Diagnostiquer l’instabilité historique de la 27 avant de figer les seuils.
3. Vérifier les contacts et les variantes prioritaires de l’atelier, de la
   récolte et des chambres avec la référence. Produire une vue du départ,
   une preuve de réussite physique et une trace de chaque variante.
4. Figer les 29 missions, prompts, versions et règles avant tout comparatif.
   Demander un périmètre et un budget distincts pour le pilote IA. Inclure
   toutes les missions historiques dans toute comparaison complète.
