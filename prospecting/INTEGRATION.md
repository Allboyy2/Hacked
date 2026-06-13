# Module de prospection — intégration

Module **autonome** ajoutant 3 commandes Telegram à ton bot OpenClaw existant,
**sans rien reconstruire** ni modifier tes commandes actuelles.

> ⚠️ Construit en aveugle (je n'ai pas accès au code de ton bot sur le serveur
> Hetzner). Le cœur est découplé du framework : tu n'as qu'à brancher 3 lignes.
> Adapte le nom des fonctions d'envoi à tes conventions réelles.

## Les 3 commandes

| Commande | Effet |
|----------|-------|
| `/prospect Marque1, Marque2, ...` | Pour chaque marque : positionnement, score 1-5, détail spécifique, + 2 drafts (note de connexion LinkedIn ≤250 car. sans pitch, message d'ouverture). Un message Telegram par marque, classé par priorité. |
| `/relance Marque` | Message « value drop » proposant un rendu personnalisé de leur produit. |
| `/statut` | Affiche le pipeline depuis le JSON de suivi. |

## Branchement

### Option A — point d'accroche universel (n'importe quel framework)

Le cœur renvoie une **liste de chaînes** ; à toi de les envoyer via ta couche Telegram.

```python
from prospecting import dispatch

# dans ton routeur de commandes existant :
if texte.startswith("/prospect"):
    for msg in dispatch("prospect", texte[len("/prospect"):].strip()):
        envoyer_a_telegram(msg)          # <- ta fonction d'envoi actuelle
elif texte.startswith("/relance"):
    for msg in dispatch("relance", texte[len("/relance"):].strip()):
        envoyer_a_telegram(msg)
elif texte.startswith("/statut"):
    for msg in dispatch("statut"):
        envoyer_a_telegram(msg)
```

### Option B — python-telegram-bot (v20+)

```python
from prospecting import register
register(application)   # ajoute /prospect, /relance, /statut sans toucher au reste
```

## Configuration (variables d'environnement)

| Variable | Défaut | Rôle |
|----------|--------|------|
| `ANTHROPIC_MODEL` | `claude-haiku-4-5` | Modèle, changeable sans toucher au code. |
| `ANTHROPIC_API_KEY` | — | Ta clé. Si absente, repli local automatique (le bot ne plante pas). |
| `PROSPECT_PIPELINE_FILE` | `prospecting/data/pipeline.json` | Fichier JSON de suivi. |

## Fichier de suivi

`data/pipeline.json` (anti-doublons sur le nom normalisé). Statuts :
`draft → connecté → conversation → value drop → client`.
Le fichier de prod est **gitignoré** (tes prospects ne partent pas sur GitHub).

## Garde-fous

- **Aucun envoi automatique** vers LinkedIn / Instagram / email. Sortie uniquement
  sur Telegram, vers toi. Tu valides et tu envoies à la main.
- Style imposé : ton humain, zéro forcing, jamais de tiret cadratin, emails clôturés
  uniquement par « Cordialement » / « Bien cordialement ».
- Toute erreur (API down, JSON cassé) est capturée : le bot répond en repli, ne crash pas.

## Test

```bash
python -m prospecting.test_prospect
```

## Redémarrage du service (sur ton serveur Hetzner)

```bash
# place le dossier prospecting/ à la racine de ton bot, puis :
sudo systemctl restart <nom-du-service-de-ton-bot>
sudo systemctl status  <nom-du-service-de-ton-bot>
# vérifie que /start et tes anciennes commandes répondent toujours
```
