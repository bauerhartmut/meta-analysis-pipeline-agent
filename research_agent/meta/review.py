"""Review-Zustand eines hybriden Laufs: Status, Entscheidungen, Kontext.

Ein autonomer Lauf braucht keinen Menschen. Ein forschungsnaher Lauf schon:
nach Extraktion, Vergleichs-Gate und Span-Pruefung soll ein Mensch die
Zeilen sehen, bevor gepoolt wird. Dieses Modul haelt diesen Zwischenstand -
in der Lauf-Datenbank (Status, Entscheidungen) und als `berichte/review.json`
(die Zeilen mit Kontext, die die Oberflaeche anzeigt).

Zwei Regeln:

1. **Der Status ist eine Kette, keine Momentaufnahme.** Jeder Wechsel wird als
   eigene Zeile geschrieben; `status_verlauf` liest die Reihenfolge.
2. **Eine menschliche Entscheidung ist eine Zeile, kein Flag.** Sie traegt
   Zeitpunkt und Notiz; die letzte Entscheidung je Zeile gilt.

Die Oberflaeche (`review_ui.py`) liest und schreibt nur ueber diese Funktionen.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from ..models import gen_id, now_iso

# Statuswerte. `running` ist der laufende Schritt, `awaiting_human_review`
# die Pause, `released` die Freigabe, `complete` der Abschluss.
STATUS_LAEUFT = "running"
STATUS_WARTET = "awaiting_human_review"
STATUS_FREIGEGEBEN = "released"
STATUS_FERTIG = "complete"
STATUS_ABGEBROCHEN = "aborted"

STATUSWERTE = (STATUS_LAEUFT, STATUS_WARTET, STATUS_FREIGEGEBEN,
               STATUS_FERTIG, STATUS_ABGEBROCHEN)

# Entscheidungen je Zeile. `human_edited` heisst: der Mensch hat Zahlen oder
# Zitat geaendert und die Zeile danach freigegeben. Sie zaehlt wie eine
# Freigabe, traegt aber die Korrektur sichtbar mit.
OFFEN = "offen"
FREIGEGEBEN = "human_approved"
ABGELEHNT = "human_rejected"
BEARBEITET = "human_edited"

ENTSCHEIDUNGEN = (FREIGEGEBEN, BEARBEITET, ABGELEHNT)
# Protokollierbar ist zusaetzlich die Ruecknahme auf "offen" (Copilot-Update);
# die Oberflaeche nimmt weiterhin nur ENTSCHEIDUNGEN entgegen.
PROTOKOLLIERBAR = ENTSCHEIDUNGEN + (OFFEN,)
FREIGABEN = (FREIGEGEBEN, BEARBEITET)

REVIEW_DATEI = "review.json"


def init(db) -> None:
    """Legt die zwei Tabellen an (idempotent, keine Migration noetig)."""
    with db._conn() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS lauf_status ("
            "id TEXT PRIMARY KEY, lauf TEXT NOT NULL, status TEXT NOT NULL, "
            "detail TEXT, geaendert TEXT)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS review_entscheidungen ("
            "id TEXT PRIMARY KEY, lauf TEXT NOT NULL, row_id TEXT NOT NULL, "
            "entscheidung TEXT NOT NULL, notiz TEXT, geaendert TEXT)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_lauf_status_lauf "
                     "ON lauf_status (lauf)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_review_lauf "
                     "ON review_entscheidungen (lauf, row_id)")


def setze_status(db, lauf: str, status: str, detail: str = "") -> dict:
    """Schreibt einen Statuswechsel und gibt ihn zurueck.

    Ein unbekannter Status ist ein Programmierfehler, kein Datenzustand:
    darum wird er abgelehnt, nicht gespeichert.
    """
    if status not in STATUSWERTE:
        raise ValueError("unbekannter Status '%s'" % status)
    init(db)
    zeile = {"id": gen_id(), "lauf": lauf or "", "status": status,
             "detail": (detail or "")[:500], "geaendert": now_iso()}
    with db._conn() as conn:
        conn.execute(
            "INSERT INTO lauf_status (id, lauf, status, detail, geaendert) "
            "VALUES (?, ?, ?, ?, ?)",
            (zeile["id"], zeile["lauf"], zeile["status"], zeile["detail"],
             zeile["geaendert"]))
    return zeile


def status_verlauf(db, lauf: str) -> List[dict]:
    """Alle Statuswechsel eines Laufs, aeltester zuerst."""
    init(db)
    with db._conn() as conn:
        rows = conn.execute(
            "SELECT id, lauf, status, detail, geaendert FROM lauf_status "
            "WHERE lauf = ? ORDER BY geaendert, rowid", (lauf or "",)).fetchall()
    return [dict(r) for r in rows]


def aktueller_status(db, lauf: str) -> str:
    """Der letzte Status, oder '' wenn der Lauf keinen hat."""
    verlauf = status_verlauf(db, lauf)
    return str(verlauf[-1]["status"]) if verlauf else ""


def speichere_entscheidung(db, lauf: str, row_id: str, entscheidung: str,
                           notiz: str = "") -> dict:
    """Eine menschliche Entscheidung zu einer Zeile (append-only)."""
    if entscheidung not in PROTOKOLLIERBAR:
        raise ValueError("unbekannte Entscheidung '%s'" % entscheidung)
    init(db)
    zeile = {"id": gen_id(), "lauf": lauf or "", "row_id": row_id or "",
             "entscheidung": entscheidung, "notiz": (notiz or "")[:500],
             "geaendert": now_iso()}
    with db._conn() as conn:
        conn.execute(
            "INSERT INTO review_entscheidungen "
            "(id, lauf, row_id, entscheidung, notiz, geaendert) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (zeile["id"], zeile["lauf"], zeile["row_id"],
             zeile["entscheidung"], zeile["notiz"], zeile["geaendert"]))
    return zeile


def lade_entscheidungen(db, lauf: str) -> Dict[str, dict]:
    """Die letzte Entscheidung je Zeile (leer = offen)."""
    init(db)
    with db._conn() as conn:
        rows = conn.execute(
            "SELECT id, lauf, row_id, entscheidung, notiz, geaendert "
            "FROM review_entscheidungen WHERE lauf = ? "
            "ORDER BY geaendert, rowid", (lauf or "",)).fetchall()
    letzte: Dict[str, dict] = {}
    for row in rows:
        letzte[str(row["row_id"])] = dict(row)
    return letzte


def kontext_ausschnitt(text: str, start: int, ende: int,
                       rand: int = 150) -> dict:
    """Der Beleg im Kontext: `fulltext[start-rand:end+rand]`.

    Ohne gueltigen Span gibt es keinen Ausschnitt - dann bleibt
    `ausschnitt` leer und `hinweis` nennt den Grund. Nie ein Ausschnitt aus
    einer geratenen Stelle.
    """
    body = text or ""
    aus = {"ausschnitt": "", "ausschnitt_start": -1, "ausschnitt_ende": -1,
           "hinweis": ""}
    try:
        start, ende = int(start), int(ende)
    except (TypeError, ValueError):
        aus["hinweis"] = "Span ist keine Zahl"
        return aus
    if start < 0 or ende <= start or ende > len(body):
        aus["hinweis"] = "kein gueltiger Span (start=%s, ende=%s)" % (start,
                                                                     ende)
        return aus
    von = max(0, start - max(0, int(rand)))
    bis = min(len(body), ende + max(0, int(rand)))
    aus.update({"ausschnitt": body[von:bis], "ausschnitt_start": von,
                "ausschnitt_ende": bis})
    return aus


def schreibe_review(verzeichnis, zustand: dict) -> Path:
    """Schreibt `berichte/review.json` (UTF-8, ohne Sortierung der Listen)."""
    pfad = Path(verzeichnis) / "berichte" / REVIEW_DATEI
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(zustand or {}, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return pfad


def lade_review(verzeichnis) -> dict:
    """Liest `berichte/review.json`; fehlt sie, ist das ein leerer Zustand."""
    pfad = Path(verzeichnis) / "berichte" / REVIEW_DATEI
    try:
        if not pfad.exists():
            return {}
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError):
        return {}


def setze_zeilen_entscheidung(verzeichnis, row_id: str, entscheidung: str,
                              notiz: str = "") -> dict:
    """Aendert die Entscheidung einer Zeile in `review.json` (ohne DB).

    Die Oberflaeche schreibt den Zwischenstand; die Datenbank haelt die
    Entscheidung als eigene Zeile (`speichere_entscheidung`).
    """
    zustand = lade_review(verzeichnis)
    for zeile in zustand.get("zeilen") or []:
        if str(zeile.get("row_id")) == str(row_id):
            zeile["entscheidung"] = entscheidung
            zeile["notiz"] = notiz or ""
            zeile["entschieden_am"] = now_iso()
            schreibe_review(verzeichnis, zustand)
            return zeile
    return {}


__all__ = [
    "STATUS_LAEUFT", "STATUS_WARTET", "STATUS_FREIGEGEBEN", "STATUS_FERTIG",
    "STATUS_ABGEBROCHEN", "STATUSWERTE", "OFFEN", "FREIGEGEBEN", "ABGELEHNT",
    "BEARBEITET", "ENTSCHEIDUNGEN", "FREIGABEN", "REVIEW_DATEI", "init",
    "setze_status", "status_verlauf",
    "aktueller_status", "speichere_entscheidung", "lade_entscheidungen",
    "kontext_ausschnitt", "schreibe_review", "lade_review",
    "setze_zeilen_entscheidung",
]
