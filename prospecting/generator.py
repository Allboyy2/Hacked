"""Génération des contenus de prospection via Anthropic.

Découplé de Telegram : ces fonctions renvoient des structures Python.
Si la clé API est absente ou si l'appel échoue, on bascule sur un repli
local (template) pour ne jamais casser le bot et toujours répondre.

Règles de style appliquées (encodées dans le prompt système) :
- Ton humain, cool, zéro forcing commercial.
- Note de connexion = compliment sincère et spécifique, jamais de pitch
  ni de mention de services, max 250 caractères.
- Message d'ouverture conversationnel.
- Jamais de tiret cadratin (—).
- Emails clôturés uniquement par "Cordialement" ou "Bien cordialement".
- Pas de formulations IA génériques.
- Français par défaut, anglais/allemand selon la marque.
"""

import json
import re

from . import config

# Caractères de tiret cadratin / demi-cadratin à bannir des sorties.
_TIRETS = ["—", "–"]


def _nettoyer(texte: str) -> str:
    """Supprime les tirets cadratins et normalise les espaces superflus."""
    if not texte:
        return ""
    for t in _TIRETS:
        texte = texte.replace(t, ",")
    # évite les doublons de ponctuation créés par le remplacement
    texte = re.sub(r"\s*,\s*,\s*", ", ", texte)
    return texte.strip()


def _tronquer_note(note: str) -> str:
    """Garantit la limite LinkedIn sans couper un mot brutalement."""
    note = _nettoyer(note)
    if len(note) <= config.LINKEDIN_NOTE_MAX:
        return note
    coupe = note[: config.LINKEDIN_NOTE_MAX]
    if " " in coupe:
        coupe = coupe[: coupe.rfind(" ")]
    return coupe.rstrip(" ,.;:")


_SYSTEM_PROSPECT = """Tu es l'assistant de prospection d'un freelance (rendus 3D / visuels produit).
Tu rédiges des messages d'approche pour des marques, destinés à être envoyés MANUELLEMENT.

Règles de style impératives :
- Ton humain, cool, naturel, zéro forcing commercial. On engage une vraie conversation.
- La note de connexion LinkedIn est un compliment sincère et SPÉCIFIQUE à la marque.
  Jamais de pitch, jamais de mention de services, jamais de proposition. Max 250 caractères.
- Le message d'ouverture est conversationnel, curieux, léger. Pas de discours de vente.
- Interdit absolu : le tiret cadratin (—) et le tiret demi-cadratin (–).
- Pas de formulations IA génériques ("J'espère que ce message vous trouve bien", etc.).
- Langue : français par défaut, anglais ou allemand si la marque l'exige (selon son marché).

Tu réponds UNIQUEMENT avec un objet JSON valide, sans texte autour, de la forme :
{
  "langue": "fr|en|de",
  "positionnement": "analyse courte du positionnement de la marque",
  "priorite": 1-5 (5 = cible idéale pour des rendus produit premium),
  "detail": "un détail concret et spécifique à la marque qui justifie l'approche",
  "note_linkedin": "compliment sincère, <=250 caractères, sans pitch",
  "message_ouverture": "message conversationnel d'ouverture"
}"""


_SYSTEM_RELANCE = """Tu es l'assistant de prospection d'un freelance (rendus 3D / visuels produit).
Tu rédiges un message de relance "value drop" pour une marque, à envoyer MANUELLEMENT.

Le principe du value drop : offrir de la valeur en proposant un rendu 3D personnalisé
de LEUR produit, sans rien demander en retour. Ton humain, généreux, sans forcing.

Règles de style impératives :
- Ton chaleureux et concret, zéro argumentaire de vente agressif.
- Interdit absolu : le tiret cadratin (—) et le tiret demi-cadratin (–).
- Pas de formulations IA génériques.
- Si le message ressemble à un email et comporte une formule de clôture, elle doit être
  UNIQUEMENT "Cordialement" ou "Bien cordialement", et rien après.
- Langue : français par défaut, anglais ou allemand selon la marque.

Tu réponds UNIQUEMENT avec un objet JSON valide, sans texte autour, de la forme :
{
  "langue": "fr|en|de",
  "message": "le message de value drop complet"
}"""


def _appel_anthropic(system: str, user: str) -> dict:
    """Appelle l'API et parse le JSON renvoyé. Lève en cas de problème."""
    import anthropic  # import local : pas de coût si on utilise le repli

    client = anthropic.Anthropic(api_key=config.API_KEY)
    reponse = client.messages.create(
        model=config.MODEL,
        max_tokens=1024,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    texte = "".join(
        bloc.text for bloc in reponse.content if getattr(bloc, "type", "") == "text"
    ).strip()
    # Le modèle peut entourer le JSON de balises ; on extrait le 1er objet.
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut == -1 or fin == -1:
        raise ValueError("Réponse sans JSON exploitable")
    return json.loads(texte[debut : fin + 1])


# --------------------------------------------------------------------------- #
# Repli local (utilisé si pas de clé API ou si l'appel échoue).
# Permet de tester et de ne jamais laisser le bot muet.
# --------------------------------------------------------------------------- #

def _repli_prospect(marque: str) -> dict:
    return {
        "langue": "fr",
        "positionnement": f"Positionnement à affiner pour {marque} (repli local, API indisponible).",
        "priorite": 3,
        "detail": f"Détail spécifique à compléter pour {marque}.",
        "note_linkedin": _tronquer_note(
            f"Bonjour, je suis depuis un moment le travail de {marque} et "
            f"l'attention portée aux détails de vos produits m'impressionne vraiment."
        ),
        "message_ouverture": (
            f"Bonjour, je tombe régulièrement sur {marque} et j'aime beaucoup "
            f"la direction que vous prenez. Curieux : qu'est-ce qui vous occupe le plus "
            f"en ce moment côté visuels produit ?"
        ),
        "_repli": True,
    }


def _repli_relance(marque: str) -> dict:
    return {
        "langue": "fr",
        "message": (
            f"Bonjour,\n\nJ'ai pris quelques heures pour réaliser un rendu 3D d'un de vos "
            f"produits {marque}, juste pour le plaisir et pour vous montrer une autre façon "
            f"de le mettre en valeur. Je vous le partage sans aucune contrepartie, gardez-le "
            f"même si nos routes ne se croisent pas davantage.\n\nDites-moi ce que vous en "
            f"pensez.\n\nCordialement"
        ),
        "_repli": True,
    }


# --------------------------------------------------------------------------- #
# API publique du générateur.
# --------------------------------------------------------------------------- #

def generer_prospect(marque: str) -> dict:
    """Analyse une marque et produit les 2 drafts. Ne lève jamais."""
    if config.API_KEY:
        try:
            data = _appel_anthropic(
                _SYSTEM_PROSPECT,
                f"Marque à analyser et approcher : {marque}",
            )
            data["positionnement"] = _nettoyer(data.get("positionnement", ""))
            data["detail"] = _nettoyer(data.get("detail", ""))
            data["note_linkedin"] = _tronquer_note(data.get("note_linkedin", ""))
            data["message_ouverture"] = _nettoyer(data.get("message_ouverture", ""))
            try:
                data["priorite"] = max(1, min(5, int(data.get("priorite", 3))))
            except (ValueError, TypeError):
                data["priorite"] = 3
            data["langue"] = data.get("langue", "fr")
            data["_repli"] = False
            return data
        except Exception as e:  # repli si l'API échoue, on ne casse rien
            repli = _repli_prospect(marque)
            repli["_erreur"] = str(e)
            return repli
    return _repli_prospect(marque)


def generer_relance(marque: str) -> dict:
    """Produit un message value drop. Ne lève jamais."""
    if config.API_KEY:
        try:
            data = _appel_anthropic(
                _SYSTEM_RELANCE,
                f"Marque à relancer en value drop : {marque}",
            )
            data["message"] = _nettoyer(data.get("message", ""))
            data["langue"] = data.get("langue", "fr")
            data["_repli"] = False
            return data
        except Exception as e:
            repli = _repli_relance(marque)
            repli["_erreur"] = str(e)
            return repli
    return _repli_relance(marque)
