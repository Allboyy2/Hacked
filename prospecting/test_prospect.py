"""Test de validation manuel du module de prospection.

Lance une démo sur une marque fictive et affiche les drafts générés,
exactement comme ils partiraient sur Telegram. N'envoie rien nulle part.

Usage :
    python -m prospecting.test_prospect
    PROSPECT_PIPELINE_FILE=/tmp/demo.json python -m prospecting.test_prospect
"""

from . import commands, tracker


def _afficher(titre, messages):
    print("\n" + "=" * 70)
    print(titre)
    print("=" * 70)
    for i, m in enumerate(messages, 1):
        print(f"\n--- message Telegram {i}/{len(messages)} ---\n{m}")


def main():
    marque_fictive = "Aurélienne Studio"  # marque inventée pour la démo

    _afficher("/prospect " + marque_fictive, commands.cmd_prospect(marque_fictive))
    _afficher("/relance " + marque_fictive, commands.cmd_relance(marque_fictive))
    _afficher("/statut", commands.cmd_statut())

    print("\n" + "=" * 70)
    print("Contenu du pipeline JSON après la démo :")
    print("=" * 70)
    import json
    print(json.dumps(tracker.charger(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
