"""Adaptateur python-telegram-bot (>= v20, async).

Optionnel : à utiliser si ton bot OpenClaw repose sur python-telegram-bot.
Sinon, ignore ce fichier et appelle directement prospecting.dispatch().

Chaque handler récupère l'argument de la commande, délègue à la logique
métier (commands.dispatch) et envoie un message Telegram par élément.
"""

from . import commands


async def _repondre(update, messages):
    for msg in messages:
        # Markdown léger ; si ton bot impose un parse_mode différent, adapte ici.
        await update.message.reply_text(msg, parse_mode="Markdown")


async def prospect_handler(update, context):
    arg = " ".join(context.args) if getattr(context, "args", None) else ""
    await _repondre(update, commands.cmd_prospect(arg))


async def relance_handler(update, context):
    arg = " ".join(context.args) if getattr(context, "args", None) else ""
    await _repondre(update, commands.cmd_relance(arg))


async def statut_handler(update, context):
    await _repondre(update, commands.cmd_statut())


def register(application):
    """Ajoute les 3 commandes sur l'Application existante sans toucher au reste."""
    from telegram.ext import CommandHandler

    application.add_handler(CommandHandler("prospect", prospect_handler))
    application.add_handler(CommandHandler("relance", relance_handler))
    application.add_handler(CommandHandler("statut", statut_handler))
    return application
