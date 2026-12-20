# Audit contradictoire des neuf nouvelles missions

Le 19 décembre 2026, sur Windows, avec MuJoCo 4.2.0, l’UR10e et la 2F-85.
Le [résumé machine](summary.json) conserve les deux empreintes par parcours. La première série
correspond à `fdf6c61`. La seconde applique les corrections de cet audit.
Une simulation neuve par couple mission et graine. Les mesures de référence restent privées
pendant l’évaluation des modèles. Aucun appel de modèle ni score IA.

**18 réussites sur 18 après correction, aucune collision interdite sur les parcours de référence.**
La graine 42 totalise 794 commandes et 1 505,86 s simulées. La graine 43 totalise 778 commandes et
1 469,25 s simulées. Pour chaque couple, le fichier de commandes est identique octet par octet
avant et après correction. Les instantanés finaux sont identiques également.
Les 18 passages de contrôle avant correction ne constituent pas des répétitions indépendantes.

| Mission | Actions 42 / 43 | Budget | Contrôle complémentaire |
|---|---:|---:|---|
| 20 · Pépinière | 32 / 32 | 150 | Un pot immobile peut servir de repère. Un simple carré reste refusé. |
| 21 · Dévracage | 16 / 16 | 180 | Un axe inversé reste refusé malgré quatre appuis. Une approche trop haute du carter interrompt le bras. |
| 22 · Café | 61 / 61 | 320 | Repères opposés, tasse et pot de part et d’autre du milieu, alignement en profondeur. |
| 24 · Chambre habitée | 136 / 136 | 950 | Huit dépôts, casier vu vide puis occupé, distance minimale observée de 65,3 cm dans les deux parcours. |
| 25 · Commandes | 89 / 73 | 500 | Quatre produits en 42. Trois en 43 et un bleu manquant. Une reprise ne réécrit plus l’ordre de livraison. |
| 26 · Palette | 120 / 120 | 500 | Le départ attend le retrait de la pince. Le freinage précède les cinq déchargements. |
| 27 · Récolte | 14 / 14 | 300 | Deux coupes utiles, aucune coupe verte. Le contact fruit–bord est distingué du choc contre le plant. |
| 28 · Atelier | 232 / 232 | 800 | Gabarit symétrique utilisable après un demi-tour. Cinq supports acceptés et un refusé. |
| 29 · Mur | 94 / 94 | 550 | Les deux parcours normaux sont complétés par une reprise de la barre tombée en graine 42. |

## Ce que les contre-épreuves ont changé

- **Pépinière.** Un motif correct avec 1,835 mm d’erreur de pas était refusé lorsque le quatrième pot servait de repère. Sa distance maximale à sa position initiale doit rester dans 5 mm. Les autres doivent être soulevés de plus de 25 mm.
- **Café.** Le juge acceptait les deux objets du même côté avec 17 cm de décalage. Le seuil choisi pour cette révision est de 4 cm en profondeur. La fiche définit le côté de chaque objet dans le repère du convive.
- **Commandes.** Après avoir complété B puis A, reprendre et reposer le flacon effaçait l’horodatage de B. Le juge conserve la première complétion stable de chaque carton (0,5 s) et vérifie aussi son contenu final. La consigne précise le sens des compartiments, le repère du bloc gris et le format du signalement.
- **Palette et atelier.** Les consignes indiquent une remontée au-dessus de 95 cm. Les seuils de déclenchement sont respectivement de 93,4 et 94,6 cm. Un gabarit ou un socle symétrique retourné de 180° dans le plan est équivalent. L’ordre spatial des inserts reste contrôlé.
- **Récolte.** Une impulsion de test sur un fruit posé produit un contact avec la barquette, sans chute ni atteinte au plant. Un fruit lâché depuis 89 cm du sol dans la barquette reste compté comme tombé. L’arrachement et la coupe verte restent éliminatoires.
- **Mur.** Une force de 2 N appliquée pendant 40 ms fait tomber la première barre. Deux trajectoires exploratoires ont heurté le châssis ou le bras. Le test retenu reprend la barre à plat, la redresse dans l’espace libre, puis finit les 36 cases. Un effondrement et une reprise sont enregistrés. Cette perturbation physique est réservée au test.
- **Restitution.** Un verdict v3 ordinaire omettait le motif utilisé pour afficher le résultat natif. Les deux verdicts sont couverts par des tests logiciels avec données synthétiques. Le processus conserve aussi les métriques lors d’un arrêt de sécurité.

## Ce que ces mesures ne démontrent pas

Le contrôleur utilise les poses exactes. Les commandes enregistrées sont autorisées dès le niveau A.
La plateforme continue à simuler entre les appels. La référence attend aussi 1,8 s pour la navette et
0,2 s à certaines étapes de coupe et d’inspection. Le temps simulé n’est pas un budget de réflexion.
L’essai isolé de récolte passe par l’API publique de niveau C avec des cibles prédéfinies.

Pour chaque graine, les caméras sont examinées au départ et avant la première prise.
Les trois lectures rapprochées par graine montrent le pas de 20 cm et les quantités de trois A et deux B.
Elles utilisent le poignet incliné de 54°. Le bras peut masquer des pièces et les éléments derrière
la base nécessitent une exploration. La visibilité des cibles à tous les instants reste inconnue.
Les graines ne changent pas la géométrie des missions 20, 21, 27 et 28.
Les images natives rendent les changements de voyants. Rejouer uniquement les positions articulaires
ne suffit pas à restituer les couleurs de ces voyants dans une vidéo.

Les [commandes de reproduction](../../docs/qualification-v3.md) produisent une galerie locale et
les journaux. Les tests de perturbation sont distincts des parcours normaux. Une future comparaison
devra encore rejouer les 29 missions avec des conditions identiques par modèle.
