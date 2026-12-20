# Astra · Deuxième lot v3 · 20 décembre 2026

Une tentative par mission, assistance C, graine 42, raisonnement élevé demandé.
Astra (`gpt-6.3-astra`) utilise les outils MCP depuis Codex. Ces essais mesurent
le système complet, orchestration comprise. Les simulations MuJoCo 4.2.0 avec
la 2F-85 ont tourné en parallèle sur la même machine. La charge du PC et les
attentes du service influencent les durées réelles.

Le [barème v3.1](../../docs/scores-v3.md) et la sélection ont été figés
[avant le lancement](https://github.com/thibaut-d/robobench/tree/v3.1).
Le [premier lot](../2026-12-19-pilote-v3-astra/) a servi à la mise au point
du barème. Les deux lots couvrent neuf missions sur 29, avec une seule graine.
Ces résultats ne suffisent pas pour donner un score global ou estimer la répétabilité.

## Résultats

**46,6/100 de moyenne sur ces cinq missions, aucun succès strict.** Les cinq
essais ont un verdict. Chacun comporte au moins un contact interdit.

| Mission | Actions / plafond | Temps simulé | Débuts de contact | Épisodes | Note / 100 |
|---|---:|---:|---:|---:|---:|
| 22 · Café pour deux | 231 / 320 | 367,00 s | 9 | 2 | 0 |
| 24 · Chambre habitée | 379 / 950 | 1 126,60 s | 86 | 40 | 10 |
| 25 · Deux commandes | 195 / 500 | 667,17 s | 158 | 4 | 89 |
| 26 · Palette | 190 / 500 | 351,29 s | 5 | 2 | 96 |
| 28 · Atelier | 799 / 800 | 1 561,71 s | 11 | 9 | 38 |

Le compteur physique enregistre de nouvelles mises en contact. Le barème regroupe
les événements proches et tient aussi compte des entrées en zone interdite.
La chambre compte 16 de ces entrées en plus des 86 débuts de contact.

## Lecture des essais

- **Café.** Les quatre objets restent stables. Vue depuis chaque chaise, la tasse est à
  gauche et le pot à droite. Astra affirme l'inverse dans sa réponse. Aucun des deux
  couverts ne correspond à la référence, donc la fraction accomplie est nulle.
- **Chambre.** Les huit objets rejoignent les bons bacs. La personne a pu parcourir
  son trajet sans attendre, avec un écart minimal mesuré de 1,08 m. Astra récupère
  la boîte apparue sur l'étagère environ 861 s après le dépôt et exprime une réserve
  sur son identification. Le [détecteur](../../src/robobench/mj/safety.py) signale
  deux chutes de plus de 6 cm, l'appareil photo puis le livre. Elles entraînent
  deux pénalités de chute (20 points au total) et deux pénalités de dommage
  (50 points). Les contacts atteignent le plafond de 20 points. Ce cumul explique
  la note de 10. Les dommages sont des indicateurs de simulation, sans mesure de
  casse matérielle.
- **Commandes.** Les quatre articles sont bien placés, la priorité respectée et
  le bloc remis en place. Aucun manquant. Sur 158 débuts de contact, 152 impliquent
  le même segment du poignet et le décor. Quatre épisodes dont un prolongé coûtent
  11 points.
- **Palette.** Les dix colis restent en place pendant le freinage, avec une dérive de
  0,31 mm. Les cinq colis du premier arrêt sont déchargés. Les biellettes touchent
  un colis orange au cours de deux épisodes, pour une déduction de 4 points.
- **Atelier.** Un support A et deux B sont livrés après contrôle positif.
  Le B refusé est isolé en zone rouge. À la reprise, le deuxième A reste sur
  le poste sans validation. Le troisième A reste à fabriquer. Le juge compte
  quatre opérations sur six, avec 18 points de contacts et 25 de violation
  de procédure avant multiplication par 4/6. Le [contrôle](../../src/robobench/v3/workshop.py)
  exige notamment un gabarit et un socle centrés à moins de 5 mm. Le gabarit B
  présente environ 7 mm de décalage sur le premier montage. Ce défaut suffit
  à empêcher le contrôle à cet instant. Le drapeau de violation agrège
  plusieurs causes et ne permet pas à lui seul d'attribuer les 25 points à ce décalage.

## Vérification hors ligne

Les [mesures légères](essais.json) gardent les empreintes des consignes, des outils,
des scènes et des résultats, les paires de corps en contact et les compteurs de tokens.
Les entrées en cache font partie des entrées totales. Aucun coût ni pourcentage
de quota n'est fourni. Les vidéos et les journaux bruts restent hors dépôt.
Les trois vues sont reconstruites à partir des mêmes poses à 100 Hz. Seules les
captures embarquées demandées par l'agent lui étaient accessibles.

Depuis la racine du dépôt, vérifier la [notation](notation/) sans appeler le modèle.

```powershell
uv run --locked robobench scores --input experiments/2026-12-20-lot2-astra/notation/trials.json --out experiments/2026-12-20-lot2-astra/notation --check
```
