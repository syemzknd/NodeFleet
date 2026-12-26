<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**NodeFleet relie tous vos appareils par un pont, afin que le travail de votre agent cloud s'exécute automatiquement sur la machine qui possède déjà les données, les applications ou la puissance libre.**

Il sert d'abord à la **collaboration multi-agents sur de nombreux appareils** : plusieurs agents partagent une flotte et envoient des tâches signées sous une ACL multi-maître fine ; aucun agent n'est le goulot ni le gardien.

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## Pourquoi un pont

Votre agent cloud peut réfléchir, mais il n'atteint pas vos machines : le PC local a les fichiers et les applications connectées, le serveur/NAS est toujours allumé avec un stockage bon marché, le cloud/GPU se facture à l'heure. Sans pont, le travail tombe sur la machine qui l'a reçu, pas la bonne. NodeFleet est ce pont : **ce n'est pas un agent de plus**. Le pont connecte et gouverne ; les agents décident ; les appareils exécutent.

## Ce qu'il fait

- **Inventaire de flotte** : un JSON décrit chaque nœud ; totaux cœurs, RAM, disque, VRAM, étiquettes et jeux de données.
- **Placement auditable** : contraintes dures (capacité, étiquettes, confiance, latence, coût) puis score doux (localité des données, matériel propre à coût marginal nul, latence, juste taille), toujours avec motifs.
- **ACL multi-maître** : registre de principaux (`owner`/`master`/`branch`), grant/deny par action, file, chemin et appareil ; refus par défaut, deny prioritaire, révocation immédiate, audit chaîné par hachage.
- **Envoi signé** : chaque agent signe avec sa clé RSA ; les clés privées ne quittent jamais leur propriétaire ; résultats sur des files propres isolées.
- **Transfert par morceaux vérifiés** : reprenable, SHA-256 par morceau.
- **Collecte par niveaux** : API/RSS officiel → RSSHub auto-hébergé → collecte directe, déduplication incrémentale.
- **Zéro dépendance** : bibliothèque standard Python 3.10+ uniquement.

## Collaboration multi-agents

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

Chaque agent est un **principal** avec sa paire de clés RSA ; le registre ne garde que les clés publiques. Les rôles sont des données, pas du code : un maître ou plusieurs, même chemin. Les permissions sont évaluées par requête, refus par défaut, révocation immédiate ; seul un owner/master avec `acl_admin` peut changer la politique, chaque changement est audité. Exemple : [`examples/principals.json`](examples/principals.json).

| Role | |
|---|---|
| `owner` | La personne. Confirme les octrois ; détient `acl_admin`. |
| `master` | Agent pleinement pair ; un ou plusieurs, même code. |
| `branch` | Agent borné : seules actions/files/chemins octroyés. |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## Démarrage rapide

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## Modèle de sécurité

Le pont planifie et gouverne ; ce n'est pas un shell distant et il ne se connecte pas à vos machines. Chaque principal signe, registre en clés publiques, refus par défaut, révocation immédiate, changements auditables. Dépenser ou publier exige toujours votre confirmation.

## Status

Alpha (0.4.0). Documentation complète en anglais : [README.md](README.md).

## License

[MIT](LICENSE) © 2026 syemzknd
