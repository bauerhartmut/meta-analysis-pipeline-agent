"""Unveraenderliches Audit-Protokoll des Copilots (Hash-Kette, JSON-Zeilen).

Jeder Eintrag traegt den Hash des vorigen. Die Datei wird nur angehaengt, nie
umgeschrieben. `pruefe` findet jede nachtraegliche Aenderung, jede entfernte
Zeile in der Mitte und jede vertauschte Reihenfolge. Das Abschneiden am Ende
findet die Kette allein nicht; dafuer gibt `pruefe` die Zahl der Eintraege
und den letzten Hash zurueck, die der Aufrufer sichern kann.

Der Eintrag wird geschrieben, **bevor** die Review sich aendert. Gelingt das
Schreiben nicht, aendert sich nichts.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ...models import now_iso

AUDIT_DATEI = "copilot_audit_log.jsonl"
NULL_HASH = "0" * 64
ERLAUBT_VON = ("human_click", "human_instruction")
PFLICHT = ("origin", "action", "pmcid", "before", "after", "reason", "approved_by")


class AuditFehler(RuntimeError):
    """Der Eintrag ist ungueltig oder liess sich nicht sicher schreiben."""


def _hash(eintrag: dict) -> str:
    ohne = {k: v for k, v in eintrag.items() if k != "hash"}
    roh = json.dumps(ohne, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


class AuditLog:
    def __init__(self, verzeichnis):
        self.pfad = Path(verzeichnis) / "berichte" / AUDIT_DATEI
        self._sperre = threading.Lock()

    # ------------------------------------------------------------- Lesen
    def _zeilen(self) -> List[str]:
        if not self.pfad.exists():
            return []
        with self.pfad.open("r", encoding="utf-8") as f:
            return [z for z in f.read().split("\n") if z.strip()]

    def eintraege(self) -> List[dict]:
        aus = []
        for zeile in self._zeilen():
            try:
                aus.append(json.loads(zeile))
            except ValueError:
                raise AuditFehler("Audit-Datei nicht lesbar (Zeile %d)" % (len(aus) + 1))
        return aus

    def pruefe(self) -> Tuple[bool, str, int, str]:
        """(ok, Grund, Anzahl, letzter Hash). Grund ist bei ok leer."""
        vorher, n = NULL_HASH, 0
        try:
            eintraege = self.eintraege()
        except AuditFehler as exc:
            return False, str(exc), 0, ""
        for i, e in enumerate(eintraege, 1):
            if e.get("seq") != i:
                return False, "Reihenfolge gebrochen bei Eintrag %d" % i, n, vorher
            if e.get("prev_hash") != vorher:
                return False, "Kette gebrochen bei Eintrag %d" % i, n, vorher
            if e.get("hash") != _hash(e):
                return False, "Eintrag %d wurde veraendert" % i, n, vorher
            vorher, n = e["hash"], i
        return True, "", n, vorher

    # ----------------------------------------------------------- Schreiben
    def anhaengen(self, eintrag: Dict) -> dict:
        """Haengt einen Eintrag an und gibt ihn mit seq, Zeit und Hash zurueck.

        Prueft vorher die ganze Kette: auf einer beschaedigten Datei wird
        nichts angehaengt.
        """
        fehlend = [k for k in PFLICHT if k not in eintrag]
        if fehlend:
            raise AuditFehler("Pflichtfelder fehlen: " + ", ".join(fehlend))
        if eintrag["origin"] != "copilot":
            raise AuditFehler("origin muss 'copilot' sein")
        if eintrag["approved_by"] not in ERLAUBT_VON:
            raise AuditFehler("approved_by muss human_click oder human_instruction sein")
        if eintrag["approved_by"] == "human_instruction" and not str(eintrag.get("auftrag") or "").strip():
            raise AuditFehler("human_instruction braucht die Worte des Auftrags")
        if not str(eintrag.get("reason") or "").strip():
            raise AuditFehler("reason darf nicht leer sein")
        if eintrag["action"] == "update_study_row" \
                and not str(eintrag.get("source_quote") or "").strip():
            raise AuditFehler("source_quote darf bei einer Aenderung nicht leer sein")
        with self._sperre:
            ok, grund, anzahl, letzter = self.pruefe()
            if not ok:
                raise AuditFehler("Kette beschaedigt, nichts angehaengt: " + grund)
            voll = dict(eintrag)
            voll.update({"seq": anzahl + 1, "zeit": now_iso(),
                         "prev_hash": letzter})
            voll["hash"] = _hash(voll)
            try:
                self.pfad.parent.mkdir(parents=True, exist_ok=True)
                with self.pfad.open("a", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps(voll, ensure_ascii=False, sort_keys=True) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
            except OSError as exc:
                raise AuditFehler("Audit nicht geschrieben: %r" % (exc,))
            return voll


__all__ = ["AuditLog", "AuditFehler", "AUDIT_DATEI", "NULL_HASH", "PFLICHT"]
