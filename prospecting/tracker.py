"""Suivi du pipeline de prospection dans un fichier JSON.

Responsable de la persistance et de l'anti-doublons. Aucune logique
Telegram ni Anthropic ici : uniquement lire/écrire le pipeline.

Format du fichier :
{
  "prospects": [
    {
      "marque": "Nom de marque",
      "cle": "nom de marque",          # clé normalisée pour l'anti-doublons
      "langue": "fr",
      "priorite": 4,
      "statut": "draft",
      "date_ajout": "2026-06-13",
      "date_maj": "2026-06-13",
      "notes": ""
    }
  ]
}
"""

import json
import os
import datetime
import tempfile

from . import config


def _normaliser(marque: str) -> str:
    """Clé de comparaison pour l'anti-doublons : insensible casse/espaces."""
    return " ".join(marque.strip().lower().split())


def _aujourdhui() -> str:
    return datetime.date.today().isoformat()


def charger() -> dict:
    """Charge le pipeline. Repli sur structure vide si fichier absent/corrompu."""
    try:
        with open(config.PIPELINE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "prospects" not in data:
            return {"prospects": []}
        return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {"prospects": []}


def sauvegarder(data: dict) -> None:
    """Écriture atomique pour ne pas corrompre le fichier en cas d'arrêt."""
    os.makedirs(os.path.dirname(config.PIPELINE_FILE), exist_ok=True)
    dossier = os.path.dirname(config.PIPELINE_FILE)
    fd, tmp = tempfile.mkstemp(dir=dossier, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, config.PIPELINE_FILE)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def trouver(data: dict, marque: str):
    """Retourne l'entrée existante pour cette marque, ou None."""
    cle = _normaliser(marque)
    for p in data["prospects"]:
        if p.get("cle") == cle:
            return p
    return None


def ajouter_ou_recuperer(marque: str, langue: str = "fr",
                         priorite: int = 0, statut: str = "draft"):
    """Ajoute une marque si absente (anti-doublons), sinon renvoie l'existante.

    Retourne (entree, cree) où cree=True si une nouvelle entrée a été créée.
    """
    data = charger()
    existante = trouver(data, marque)
    if existante is not None:
        return existante, False

    entree = {
        "marque": marque.strip(),
        "cle": _normaliser(marque),
        "langue": langue,
        "priorite": priorite,
        "statut": statut,
        "date_ajout": _aujourdhui(),
        "date_maj": _aujourdhui(),
        "notes": "",
    }
    data["prospects"].append(entree)
    sauvegarder(data)
    return entree, True


def maj_statut(marque: str, statut: str):
    """Met à jour le statut d'une marque existante. Retourne l'entrée ou None."""
    if statut not in config.STATUTS:
        raise ValueError(f"Statut inconnu : {statut}")
    data = charger()
    entree = trouver(data, marque)
    if entree is None:
        return None
    entree["statut"] = statut
    entree["date_maj"] = _aujourdhui()
    sauvegarder(data)
    return entree


def pipeline_trie() -> list:
    """Liste des prospects triée par statut (progression) puis priorité."""
    data = charger()
    ordre = {s: i for i, s in enumerate(config.STATUTS)}
    return sorted(
        data["prospects"],
        key=lambda p: (ordre.get(p.get("statut"), 99), -p.get("priorite", 0)),
    )
