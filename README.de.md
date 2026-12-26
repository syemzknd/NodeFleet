<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**NodeFleet verbindet alle deine Geräte mit einer Brücke, damit die Arbeit deines Cloud-Agenten automatisch auf der Maschine läuft, die bereits die Daten, die Apps oder die freie Rechenleistung hat.**

Es dient vor allem der **Multi-Agenten-Zusammenarbeit auf vielen Geräten**: Mehrere Agenten teilen eine Flotte und senden signierte Aufgaben unter einer feingranularen Multi-Master-ACL; kein Agent ist Engpass oder Türsteher.

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## Warum eine Brücke

Dein Cloud-Agent kann denken, erreicht aber deine Maschinen nicht: Der lokale PC hat Dateien und angemeldete Apps, Server/NAS laufen immer mit günstigem Speicher, Cloud/GPU wird stundenweise abgerechnet. Ohne Brücke landet Arbeit auf der Maschine, die sie erhielt — nicht auf der richtigen. NodeFleet ist diese Brücke: **kein weiterer Agent**. Die Brücke verbindet und steuert; Agenten entscheiden; Geräte führen aus.

## Was es tut

- **Flotteninventar**: Ein JSON beschreibt jeden Knoten; Summen für Kerne, RAM, Disk, GPU-VRAM, Labels und Datensätze.
- **Auditierbare Platzierung**: Harte Einschränkungen (Kapazität, Labels, Vertrauen, Latenz, Kosten), dann weiche Bewertung (Datenlokalität, eigene Hardware zu Grenzkosten null, Latenz, passende Größe) — immer mit Gründen.
- **Multi-Master-ACL**: Principal-Register (`owner`/`master`/`branch`), Grant/Deny pro Aktion, Queue, Pfad und Gerät; Standardablehnung, Deny gewinnt, sofortiger Widerruf, Hash-Ketten-Audit.
- **Signierter Versand**: Jeder Agent signiert mit seinem RSA-Schlüssel; private Schlüssel verlassen ihren Besitzer nie; Ergebnisse kommen auf eigene, isolierte Queues.
- **Verifizierte Chunk-Übertragung**: fortsetzbar, SHA-256 pro Chunk.
- **Gestuftes Abrufen**: offizielle API/RSS → selbst gehostetes RSSHub → Direktabruf, inkrementelle Deduplizierung.
- **Null Laufzeitabhängigkeiten**: nur Python-3.10+-Standardbibliothek.

## Multi-Agenten-Zusammenarbeit

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

Jeder Agent ist ein **Principal** mit eigenem RSA-Schlüsselpaar; das Register speichert nur öffentliche Schlüssel. Rollen sind Daten, kein Code: ein Master oder viele — derselbe Pfad. Berechtigungen werden pro Anfrage geprüft, Standardablehnung, sofortiger Widerruf; nur ein Owner/Master mit `acl_admin` darf die Policy ändern, jede Änderung wird auditiert. Beispiel: [`examples/principals.json`](examples/principals.json).

| Role | |
|---|---|
| `owner` | Der Mensch. Bestätigt Grants; besitzt `acl_admin`. |
| `master` | Voll gleichrangiger Agent; einer oder viele, gleicher Code. |
| `branch` | Begrenzter Agent: nur gewährte Aktionen/Queues/Pfade. |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## Schnellstart

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## Sicherheitsmodell

Die Brücke plant und steuert; sie ist keine Remote-Shell und meldet sich nicht auf deinen Maschinen an. Jeder Principal signiert, Register nur mit öffentlichen Schlüsseln, Standardablehnung, sofortiger Widerruf, auditierbare Änderungen. Ausgeben oder Veröffentlichen braucht weiter deine Bestätigung.

## Status

Alpha (0.4.0). Vollständige englische Doku: [README.md](README.md).

## License

[MIT](LICENSE) © 2026 syemzknd
