"""Werkzeuge des Agenten: ausfuehren, was der Mensch ausdruecklich verlangt.

Ein schreibender Aufruf wird nur dann sofort ausgefuehrt, wenn sein `auftrag`
woertlich in der getippten Nachricht steht. Sonst wird er zur Karte (oder, bei
Freigeben und Neu-Pooling, abgelehnt). Die Belegpflicht fuer r und n bleibt.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Optional

from .. import review
from . import aktionen as A
from . import kontext
from . import werkzeuge as W
from .audit import AuditLog


def ist_auftrag(auftrag: str, nachricht: str) -> bool:
    """Steht der Auftrag als ganze Worte in der Nachricht?"""
    a, n = (" ".join(str(t or "").split()).casefold() for t in (auftrag, nachricht))
    return len(a) >= 2 and bool(re.search(r"(?<!\w)%s(?!\w)" % re.escape(a), n))


def variablen_warnung(verzeichnis, pico: dict, zeile: dict) -> str:
    """Warnung, wenn weder Zitat noch Messnotiz das Outcome der Frage nennen."""
    try:
        b = json.loads((Path(verzeichnis) / "berichte" / "begriffe.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        b = {}
    woerter = [str(w).casefold() for w in b.get("outcome_phrasen") or [pico.get("outcome")] if w]
    y = (zeile.get("messung_notiz") or {}).get("y") or ""
    text = ("%s %s" % (zeile.get("quote") or "", y)).casefold()
    if not woerter or any(re.search(r"(?<!\w)%s(?!\w)" % re.escape(w), text) for w in woerter):
        return ""
    return ("Warnung: %s nennt in Zitat und Variable (%s) das Outcome der Forschungsfrage (%s) nicht"
            % (zeile.get("pmcid"), y or "keine", pico.get("outcome") or woerter[0]))


class Agent:
    def __init__(self, *, verzeichnis, db_pfad: str, speicher: A.AktionsSpeicher,
                 nachricht: str, studie_text: Callable[[str], str],
                 poolen: Optional[Callable[[], tuple]] = None,
                 db_protokoll: Optional[Callable] = None):
        self.verzeichnis, self.db_pfad, self.speicher = verzeichnis, db_pfad, speicher
        self.nachricht, self.studie_text = nachricht, studie_text
        self.poolen, self.db_protokoll = poolen, db_protokoll

    def _zeile(self, row_id: str) -> dict:
        return next((z for z in review.lade_review(self.verzeichnis).get("zeilen") or []
                     if str(z.get("row_id")) == row_id), {})

    def _warnung(self, row_id: str) -> str:
        zustand = review.lade_review(self.verzeichnis)
        return variablen_warnung(self.verzeichnis, zustand.get("pico") or {}, self._zeile(row_id))

    def tue(self, name, args) -> dict:
        """{"art": gelesen|ausgefuehrt|karte|frage|vorschlag|abgelehnt, "text", ...}"""
        sauber, grund = W.pruefe_aufruf(name, args)
        if grund:
            return self._nein(name, grund, args)
        zustand = review.lade_review(self.verzeichnis)
        if name == W.VORSCHLAG:
            return {"art": "vorschlag", "daten": sauber, "text": ""}
        if name == W.FRAGE:
            return {"art": "frage", "daten": sauber, "text": sauber["frage"]}
        if name == W.LISTE:
            zeilen = ["%s: %s, r=%s, n=%s, Zeilen=%d, Gleichstand=%d | %s" % (
                s["pmcid"], s["entscheidung"], s["effect"], s["n"], s["zeilen"],
                s["gleichstand"], s["titel"][:90])
                for s in kontext.liste(zustand, self.db_pfad, self.verzeichnis)]
            return {"art": "gelesen", "kurz": "Studienliste gelesen", "text": "\n".join(zeilen)}
        if name == W.OEFFNEN:
            return {"art": "gelesen", "kurz": "%s gelesen" % sauber["pmcid"],
                    "text": self.studie_text(sauber["pmcid"])}
        befohlen = ist_auftrag(sauber.get("auftrag", ""), self.nachricht)
        auftrag = self.nachricht if befohlen else ""
        if name in (W.FREIGEBEN, W.POOLEN) and not befohlen:
            return self._nein(name, "dafuer fehlt ein woertlicher Auftrag: frage mit frage_nutzer", args)
        if (name == W.FREIGEBEN and sauber.get("trotz_befund")
                and not re.search(r"trotz|befund", self.nachricht, re.IGNORECASE)):
            return self._nein(name, "trotz_befund verlangt der Mensch ausdruecklich: nenne den Befund "
                              "und frage mit frage_nutzer", args, befohlen)
        if name == W.POOLEN:
            if self.poolen is None:
                return self._nein(name, "hier nicht verfuegbar", args)
            antwort = self.poolen()[0]
            if not antwort.get("ok"):
                return self._nein(name, antwort.get("fehler") or "nicht gestartet", args, befohlen)
            return {"art": "ausgefuehrt", "text": "Neu-Pooling gestartet (laeuft im Hintergrund)"}
        if name == W.FREIGEBEN:
            zeilen = [z for z in zustand.get("zeilen") or [] if str(z.get("pmcid")) == sauber["pmcid"]
                      and sauber.get("row_id") in (None, str(z.get("row_id")))]
            if len(zeilen) != 1:
                return self._nein(name, "%d passende Zeilen: row_id angeben" % len(zeilen), args, befohlen)
            z = zeilen[0]
            erg = A.freigeben(self.verzeichnis, str(z.get("row_id")),
                              {"effect": z.get("effect"), "n": z.get("n")},
                              AuditLog(self.verzeichnis), db_pfad=self.db_pfad,
                              notiz=sauber.get("notiz", ""),
                              trotz_befund=sauber.get("trotz_befund", False),
                              db_protokoll=self.db_protokoll, auftrag=auftrag)
            if not erg.get("ok"):
                return self._nein(name, erg.get("fehler") or json.dumps(
                    erg, ensure_ascii=False, default=str)[:600], args, befohlen)
            return {"art": "ausgefuehrt", "warnung": self._warnung(str(z.get("row_id"))),
                    "text": "%s freigegeben (r=%s, n=%s)" % (sauber["pmcid"], z.get("effect"), z.get("n"))}
        erg = A.bereite_vor(zustand, name, sauber, db_pfad=self.db_pfad)
        if not erg["ok"]:
            return self._nein(name, erg["fehler"], args, befohlen)
        karte = erg["aktion"]
        karte["quelle"] = "modell"
        self.speicher.lege_ab(karte)
        if not befohlen:
            return {"art": "karte", "karte": karte, "text": ""}
        ok = A.uebernehmen(self.verzeichnis, karte, AuditLog(self.verzeichnis), db_pfad=self.db_pfad,
                           db_protokoll=self.db_protokoll, auftrag=auftrag)
        if not ok.get("ok"):
            return self._nein(name, ok.get("fehler") or "nicht geschrieben", args, befohlen)
        aenderung = "; ".join("%s %s -> %s" % (d["feld"], d["alt"], d["neu"])
                              for d in karte["diff"] if d["feld"] in ("effect", "n", "entscheidung"))
        return {"art": "ausgefuehrt", "karte_id": karte["id"],
                "warnung": self._warnung(karte["row_ids"][0]) if name == W.UPDATE else "",
                "text": "%s geschrieben (%s): %s" % (karte["pmcid"], name, aenderung or "Zitat geaendert")}

    def _nein(self, name, grund: str, args, befohlen: bool = False) -> dict:
        return {"art": "abgelehnt", "tool": str(name), "grund": grund, "befohlen": befohlen,
                "text": "%s abgelehnt: %s" % (name, grund)}
