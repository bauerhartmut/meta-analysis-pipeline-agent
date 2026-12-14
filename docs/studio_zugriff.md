# Zugriff auf das Meta-Analysis Studio

Das Studio laeuft auf diesem PC und ist von aussen nur ueber Tailscale
erreichbar. Kein Port am Router wird geoeffnet, nichts steht im Internet.

## Fester Port und URLs

| UI | Port | Lokal | Von aussen |
|---|---|---|---|
| Meta-Analysis Studio | 8765 | http://127.0.0.1:8765/ | https://desktop-kajfm1n.tail74c3b0.ts.net/ |
| Review-Seite (Hybrid-Lauf) | je Lauf neu, z. B. 53224 | http://127.0.0.1:<port>/ | nicht ueber Serve; Port steht im Studio-Status |

Das Studio bindet nur an `127.0.0.1`. Das ist im Code festgelegt
(`research_agent/meta/studio_ui.py`, `starte()`) und bleibt so.

## Start

```
python -m research_agent.meta studio --port 8765 --basis data/IQundSchule
```

Die Startausgabe nennt die lokale URL und die Adresse im Tailnet.

## Serve einschalten

```
tailscale serve --bg 8765
tailscale serve status
```

Ergebnis: `https://desktop-kajfm1n.tail74c3b0.ts.net/` zeigt auf
`http://127.0.0.1:8765`. Nur Geraete im eigenen Tailnet kommen durch.

Pruefung:

```
tailscale serve status
curl -I https://desktop-kajfm1n.tail74c3b0.ts.net/
```

`501 Not Implemented` auf `-I` ist richtig: das Studio beantwortet kein
HEAD. Ein `GET` liefert `200` und die Seite.

## Wenn der Name nicht aufloest

Laeuft die TUDa-HRZ-VPN (Cisco AnyConnect) parallel, uebernimmt Cisco die
Namensaufloesung. Dann die Tailscale-IP des PCs nutzen (`tailscale ip -4`):
`http://<tailscale-ip>:8765`. Dafuer muss der Server an diese IP binden, nicht
an 127.0.0.1 - das ist die Ausnahme, nicht die Regel.

## Verboten

- `tailscale funnel` (macht die UI oeffentlich)
- Tunnel-Dienste ohne Anmeldung (der alte GPU-Server-Weg)
- Portfreigabe am Router, UPnP, Firewall-Regeln fuer die UI
