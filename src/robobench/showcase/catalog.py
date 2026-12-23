"""Curated French introductions and public success criteria for v4.3."""

from typing import Any

from robobench.v43.catalog import CATALOG

INTRO = """Décrire la pièce|Perception|Distinguer les meubles de deux zones de la pièce et compter chaque catégorie sans doublon.
Compter les objets rouges|Perception|Repérer les objets rouges sur les tables, quelle que soit leur taille.
Inventorier la pièce|Perception|Explorer les deux côtés de la pièce et attribuer les objets à la bonne table.
Rejoindre une table|Navigation|Approcher de face et immobiliser la base à la distance demandée.
Localiser un cube|Perception|Estimer le centre du cube rouge dans le repère du robot avec une tolérance de 20 mm.
Saisir un cube|Manipulation|Soulever le cube par les deux patins et stabiliser la prise.
Empiler trois cubes|Manipulation|Construire une tour alignée qui reste debout après le retrait de la pince.
Transporter un cube|Navigation|Saisir le cube et traverser la pièce pour le déposer sur la table opposée.
Trier par couleur|Manipulation|Regrouper les cubes dans les zones prévues sans les faire tomber.
Retrouver un objet déplacé|Perception|Observer à nouveau la scène après une perturbation et actualiser la position estimée.
Entre deux parois|Manipulation|Passer la pince entre les parois et extraire le cube sans heurter les obstacles.
Prise dans un angle|Manipulation|Choisir le bon angle d’approche pour préserver le cube voisin.
Sous une tablette|Manipulation|Composer avec la hauteur disponible pour sortir le cube de la niche.
Contourner un montant|Manipulation|Éviter le montant avec le bras et la charge, puis replier le bras.
Sous le meuble|Manipulation|Chercher le cube dans la partie basse du meuble et le ramener sur la cible.
Objets fragiles|Manipulation|Retirer le cube rouge sans déplacer les objets fragiles qui l’entourent.
Dépiler les cubes|Manipulation|Déplacer le cube supérieur vers sa cible avant d’extraire le suivant.
Lire une étiquette|Perception|Identifier la bonne boîte et y déposer le cube sans choc.
Ranger selon les étiquettes|Manipulation|Associer chaque cube au bon bac et libérer la zone de dépose.
Repiquage en plein champ|Agriculture|Prélever les quatre mottes sur la cagette embarquée et compléter les rangs de laitues en quinconce.
Chargement d’un tour|Industrie|Approvisionner la machine et ranger les axes usinés dans les tolérances du plateau.
Café pour deux|Quotidien|Reproduire la photo de référence pour deux convives face à face.
Ranger la chambre|Quotidien|Retrouver huit objets dispersés et les déposer intacts dans les boîtes étiquetées.
Chambre avec visiteur|Quotidien|Observer le visiteur, dégager l’allée et finir le rangement. Un contact humain impose zéro.
Préparation de commandes|Logistique|Servir en priorité le carton A et signaler les articles manquants.
Livraison en magasin|Logistique|Charger les dix colis et garder le chariot stable pendant son déplacement.
Récolte sélective|Agriculture|Saisir et couper les fruits mûrs puis les déposer dans la barquette en préservant les plants.
Assemblage de galets|Industrie|Changer de gabarit pour la commande urgente, isoler le rebut puis reprendre la première série.
Puzzle vertical|Manipulation|Assembler neuf pièces colorées pour reconstituer un carré stable de 36 cases."""


def missions(clips: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for (n, task), line in zip(sorted(CATALOG.items()), INTRO.splitlines(), strict=True):
        title, category, goal = line.split("|")
        keys = [
            f"ref43-{n}",
            "visitor" if n == 24 else "",
            f"refv41-42-{n}",
            f"refv4-{n}",
            f"ref32-{n}",
        ]
        rows.append(
            dict(
                n=n,
                title=title,
                category=category,
                goal=goal,
                prompt=task.prompt,
                actions=task.max_actions,
                seconds=task.max_seconds,
                refs=[k for k in keys if k in clips],
            )
        )
    if "ref5-30" in clips:
        from robobench.v5 import WEEDING

        rows.append(
            dict(
                n=30,
                title="Désherbage sélectif",
                category="Agriculture",
                goal="Désherber deux rangs de laitues. Extraire les racines et collecter les plantes dans le panier embarqué sans abîmer la culture ni quitter l’allée.",
                prompt=WEEDING.prompt,
                actions=WEEDING.max_actions,
                seconds=WEEDING.max_seconds,
                refs=["ref5-30"],
                pilot=True,
            )
        )
    if any(f"ref5-{n}" in clips for n in range(31, 35)):
        from robobench.flexsort import MISSION
        from robobench.softcourse import MISSIONS

        if any(f"ref5-{n}" not in clips for n in range(30, 35)):
            raise ValueError("Série pilote incomplète")
        for n, title, category, goal in (
            (
                31,
                "Transférer un bloc fragile",
                "Manipulation",
                "Franchir la traverse sans lâcher le bloc ni le comprimer de plus de 15 %. Le serrage doit rester suffisant pendant toute la levée.",
            ),
            (
                32,
                "Classer par souplesse",
                "Manipulation",
                "Trois blocs ont le même aspect. Les palper une fois chacun à effort égal, comparer l’ouverture de la pince puis les ranger du plus souple au plus ferme.",
            ),
            (
                33,
                "Déballer deux modules électroniques",
                "Industrie",
                "Retirer les deux mousses de calage sans déplacer les modules. Saisir ensuite les boîtiers par les flancs sans toucher les puces ni les connecteurs.",
            ),
            (
                34,
                "Trier les emballages sur convoyeur",
                "Industrie",
                "Régler le tapis, dégager les emballages superposés ou en biais et adapter le serrage aux mousses. Répartir les matières dans quatre bacs et laisser les refus aller au contrôle.",
            ),
        ):
            task = MISSION if n == 34 else MISSIONS[n]
            rows.append(
                dict(
                    n=n,
                    title=title,
                    category=category,
                    goal=goal,
                    prompt=task.prompt,
                    actions=task.max_actions,
                    seconds=task.max_seconds,
                    refs=[f"ref5-{n}"],
                    pilot=True,
                )
            )
    return rows
