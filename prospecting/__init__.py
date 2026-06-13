"""Module de prospection autonome pour le bot Telegram.

Trois commandes : /prospect, /relance, /statut.
Conçu pour se greffer sur un bot existant sans le casser.

Point d'accroche universel (n'importe quel framework) :

    from prospecting import dispatch
    messages = dispatch("prospect", "Marque1, Marque2")
    for m in messages:
        bot.send(m)   # à toi d'envoyer via ta couche Telegram

Point d'accroche python-telegram-bot :

    from prospecting import register
    register(application)   # enregistre /prospect, /relance, /statut
"""

from .commands import dispatch  # noqa: F401

__all__ = ["dispatch", "register"]


def register(application):
    """Enregistre les handlers sur une Application python-telegram-bot.

    Import paresseux pour ne pas imposer la dépendance si tu utilises
    seulement dispatch().
    """
    from .ptb_adapter import register as _register
    return _register(application)
