"""Configuration du module de prospection.

Toutes les valeurs sont surchargeables par variables d'environnement pour
rester cohérent avec le reste du bot. Aucune dépendance sur le framework
Telegram ici : ce fichier ne fait que centraliser les réglages.
"""

import os

# Modèle Anthropic. Reste sur claude-haiku-4-5 par défaut, changeable via env.
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5")

# Clé API. Si absente, le générateur bascule sur un repli local (template)
# au lieu de planter : on ne casse jamais le bot.
API_KEY = os.environ.get("ANTHROPIC_API_KEY")

# Fichier JSON de suivi du pipeline. Surchargeable pour les tests.
DATA_DIR = os.environ.get(
    "PROSPECT_DATA_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"),
)
PIPELINE_FILE = os.environ.get(
    "PROSPECT_PIPELINE_FILE",
    os.path.join(DATA_DIR, "pipeline.json"),
)

# Plafonds / limites métier.
LINKEDIN_NOTE_MAX = 250  # caractères pour la note de connexion LinkedIn
TELEGRAM_MSG_MAX = 4096  # limite Telegram, on tronque proprement au besoin

# Statuts autorisés dans le pipeline (ordre = progression logique).
STATUTS = ["draft", "connecté", "conversation", "value drop", "client"]
