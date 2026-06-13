"""Logique des 3 commandes de prospection, indépendante du framework Telegram.

Chaque fonction renvoie une LISTE de chaînes : un élément = un message Telegram.
L'adaptateur (ptb_adapter.py ou le dispatcher générique) se charge ensuite
d'envoyer chaque chaîne. Cela garde la logique testable et réutilisable.
"""

from . import generator, tracker, config


def _separer_marques(arg: str) -> list:
    """Découpe la liste de marques : virgules, points-virgules ou retours ligne."""
    if not arg:
        return []
    brut = arg.replace(";", ",").replace("\n", ",")
    return [m.strip() for m in brut.split(",") if m.strip()]


def _badge_priorite(p: int) -> str:
    return "⭐" * max(0, min(5, p)) if p else "·"


def cmd_prospect(arg: str) -> list:
    """/prospect [liste de marques] -> un message par marque, classé par priorité."""
    marques = _separer_marques(arg)
    if not marques:
        return [
            "Usage : /prospect Marque1, Marque2, Marque3\n"
            "J'analyse chaque marque et je te prépare les 2 drafts (note LinkedIn + message d'ouverture)."
        ]

    resultats = []
    for marque in marques:
        data = generator.generer_prospect(marque)
        # Anti-doublons : on enregistre la marque si absente du pipeline.
        entree, cree = tracker.ajouter_ou_recuperer(
            marque,
            langue=data.get("langue", "fr"),
            priorite=data.get("priorite", 0),
            statut="draft",
        )
        resultats.append((marque, data, cree, entree))

    # Tri par priorité décroissante (5 d'abord).
    resultats.sort(key=lambda r: -r[1].get("priorite", 0))

    messages = []
    for marque, data, cree, entree in resultats:
        note = data.get("note_linkedin", "")
        lignes = [
            f"🎯 *{marque}*  {_badge_priorite(data.get('priorite', 0))}  "
            f"(priorité {data.get('priorite', 0)}/5 · {data.get('langue', 'fr')})",
            "",
            f"📊 Positionnement : {data.get('positionnement', '')}",
            f"🔍 Détail : {data.get('detail', '')}",
            "",
            f"🔗 Note de connexion LinkedIn ({len(note)}/{config.LINKEDIN_NOTE_MAX}) :",
            note,
            "",
            "💬 Message d'ouverture :",
            data.get("message_ouverture", ""),
        ]
        if not cree:
            lignes.append("")
            lignes.append(f"ℹ️ Déjà dans le pipeline (statut : {entree.get('statut')}).")
        if data.get("_repli"):
            lignes.append("")
            lignes.append("⚠️ Généré en repli local (API indisponible).")
        messages.append(_borne("\n".join(lignes)))
    return messages


def cmd_relance(arg: str) -> list:
    """/relance [marque] -> message value drop."""
    marque = arg.strip()
    if not marque:
        return ["Usage : /relance Marque\nJe te prépare un message value drop personnalisé."]

    data = generator.generer_relance(marque)
    # On reflète l'avancement dans le pipeline si la marque y est déjà.
    if tracker.trouver(tracker.charger(), marque) is None:
        tracker.ajouter_ou_recuperer(marque, langue=data.get("langue", "fr"),
                                     statut="value drop")
    else:
        tracker.maj_statut(marque, "value drop")

    lignes = [
        f"💎 *Value drop · {marque}* ({data.get('langue', 'fr')})",
        "",
        data.get("message", ""),
    ]
    if data.get("_repli"):
        lignes.append("")
        lignes.append("⚠️ Généré en repli local (API indisponible).")
    return [_borne("\n".join(lignes))]


def cmd_statut(arg: str = "") -> list:
    """/statut -> affiche le pipeline depuis le JSON de suivi."""
    prospects = tracker.pipeline_trie()
    if not prospects:
        return ["📋 Pipeline vide pour l'instant. Lance /prospect pour démarrer."]

    # Compteur par statut.
    compteurs = {}
    for p in prospects:
        compteurs[p.get("statut", "?")] = compteurs.get(p.get("statut", "?"), 0) + 1
    entete = " · ".join(f"{s}: {compteurs[s]}" for s in config.STATUTS if s in compteurs)

    lignes = [f"📋 *Pipeline de prospection* ({len(prospects)})", entete, ""]
    for p in prospects:
        lignes.append(
            f"• *{p.get('marque')}* , {p.get('statut')} "
            f"{_badge_priorite(p.get('priorite', 0))} "
            f"(maj {p.get('date_maj', '?')})"
        )
    return [_borne("\n".join(lignes))]


def _borne(texte: str) -> str:
    """Respecte la limite Telegram en tronquant proprement si nécessaire."""
    if len(texte) <= config.TELEGRAM_MSG_MAX:
        return texte
    return texte[: config.TELEGRAM_MSG_MAX - 20].rstrip() + "\n[...tronqué]"


# Dispatcher générique : point d'accroche universel pour n'importe quel
# framework. Donne le nom de commande + l'argument, récupère les messages.
_COMMANDES = {
    "prospect": cmd_prospect,
    "relance": cmd_relance,
    "statut": cmd_statut,
}


def dispatch(commande: str, arg: str = "") -> list:
    """Route une commande ('prospect'/'relance'/'statut') vers sa logique."""
    commande = commande.lstrip("/").strip().lower()
    handler = _COMMANDES.get(commande)
    if handler is None:
        return [f"Commande de prospection inconnue : {commande}"]
    try:
        return handler(arg)
    except Exception as e:  # garde-fou : jamais d'exception remontée au bot
        return [f"⚠️ Erreur pendant /{commande} : {e}"]
