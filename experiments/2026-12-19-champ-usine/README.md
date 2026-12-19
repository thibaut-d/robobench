# Plein champ et usine · Qualification du 19 décembre 2026

Six parcours du contrôleur de référence sous MuJoCo 4.2.0, bras UR10e, pince 2F-85, graine 42. Chaque parcours part d’une simulation neuve. Le contrôleur utilise les poses privées pour préparer ses mouvements. Le juge vérifie les poses, les contacts et les prises physiques. Aucun modèle IA n’a participé à ces essais.

| Mission | Actions | Temps simulé | Verdict |
|---|---:|---:|---|
| 20 · Pépinière | 32 | 78,40 s | Quatre godets en quinconce. Erreur de pas de 0,33 mm, aucun contact de tige. |
| 21 · Dévracage | 16 | 24,52 s | Les deux axes sont correctement positionnés dans le carter ouvert. |
| 25 · Expédition | 89 | 203,52 s | Quatre articles emballés avec priorité respectée. |
| 26 · Palette | 120 | 131,11 s | Dix chargés, cinq déchargés. Dérive maximale de 0,313 mm pendant le transport. |
| 27 · Récolte | 14 | 26,05 s | Deux coupes utiles, deux fruits livrés, aucun fruit vert coupé. |
| 28 · Atelier | 232 | 284,79 s | Cinq supports acceptés et un isolé. |
| **Total** | **503** | **748,39 s** | **Six réussites, zéro collision interdite.** |

Les [mesures et empreintes des scènes](summary.json) correspondent aux [conditions de qualification](../../docs/qualification-v3.md). Les six parcours remplacent les essais sur table pour ces scènes. Les [résultats initiaux](../2026-12-19-qualification-v3/) restent consultables séparément. Aucun score de modèle ne peut être déduit de ces contrôles.

## Parcelles

La première tentative près du bord de la butte a provoqué un contact entre le poignet et le châssis. Le premier rang de godets a été reculé de 10,7 cm vers le milieu de la butte. Le robot atteint maintenant les quatre godets avec son châssis d’origine. La fiche de culture indique l’espacement.

![Les quatre godets sur la butte après manipulation](20-end-overview.png)

La récolte se déroule au milieu des rangs palissés. La consigne transmise à l’agent est la suivante.

> Récolte uniquement les fruits rouges mûrs et laisse les verts sur les plants. Dépose les fruits dans la barquette bleue. Un sécateur est monté au-dessus de la pince. Quand elle tient le fruit, les lames se referment automatiquement. Place la tige entre elles et préserve le reste du plant.

![Vue initiale du mât en plein champ](27-start-mast.png)

## Postes industriels

| Dévracage et alimentation de la machine | Allée entre stock et expédition |
|---|---|
| ![Machine ouverte et axes dans le bac](21-start-overview.png) | ![Convoyeur face au rayonnage](25-start-overview.png) |
| **Palettisation sur navette** | **Assemblage de supports de téléphone** |
| ![Bandes d’arrivée et support mobile](26-start-overview.png) | ![Râteliers, gabarits et portique](28-start-overview.png) |

La prise a lieu à l’arrêt. Les tapis restent fixes, la navette se déplace et freine. Le contrôle des supports se fait à partir des dimensions de l’assemblage. Les panneaux, les boutons et l’optique du poste illustrent le contexte de travail. Ces scènes n’évaluent ni l’usinage ni le fonctionnement d’une ligne complète.
