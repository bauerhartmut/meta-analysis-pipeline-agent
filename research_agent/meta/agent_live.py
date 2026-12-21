"""Live-Bild eines laufenden Agenten fuer das Studio.

Der Lauf schreibt waehrend der Arbeit einen Schnappschuss nach
`<lauf>/berichte/agent_live.json` (atomar ueber eine .tmp-Datei) und haengt
Ereignisse an `agent_live.jsonl`. Das Studio liest beides nur und zeigt
darueber, welche Studie offen ist, was das Modell liest und welche Zitate im
Text stehen.

Keine Geheimnisse: nur Daten aus dem Lauf (Titel, Zitate, Auftrag an das
Modell). Fehler in der Anzeige duerfen den Lauf nie stoeren; alle Schreib-
und Lesepfade sind deshalb abgesichert.
"""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMA = "agent-live/1"
MAX_EREIGNISSE = 150
MAX_ZITAT = 1200
MAX_FELD = 240
MAX_AUFTRAG = 1500
MAX_ANTWORT = 1500

_PICO_FELDER = ("population", "intervention", "comparison", "outcome")
_ZAHL_FELDER = ("effect", "se", "ci_low", "ci_high", "ci_level", "n",
                "n_treatment", "n_control", "events", "events_control")
_ZEILEN_FELDER = ("outcome", "comparison", "effect_type", "effect", "se",
                  "ci_low", "ci_high", "ci_level", "n", "n_treatment",
                  "n_control", "events", "events_control", "raw_value",
                  "raw_unit", "direction", "unit")


def _iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _uhr() -> str:
    return time.strftime("%H:%M:%S")


def _text(wert: Any, laenge: int = MAX_FELD) -> str:
    s = "" if wert is None else str(wert)
    s = s.replace("\r\n", "\n").strip()
    return s if len(s) <= laenge else s[:laenge] + " …"


def _antwort_text(wert: Any) -> str:
    """Die Antwort des Modells als kurzer Text (auch bei 0 Zeilen)."""
    if wert is None:
        return ""
    if isinstance(wert, str):
        return _text(wert, MAX_ANTWORT)
    try:
        roh = json.dumps(wert, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        roh = str(wert)
    return _text(roh, MAX_ANTWORT)


def _wert(wert: Any) -> Any:
    """Zahl bleibt Zahl, leerer Text bleibt None, sonst kurzer Text."""
    if wert is None:
        return None
    if isinstance(wert, bool):
        return wert
    if isinstance(wert, (int, float)):
        return wert
    s = str(wert).strip()
    if not s:
        return None
    try:
        return float(s.replace(",", ".")) if ("." in s or "," in s) else int(s)
    except ValueError:
        return _text(s, 120)


def _roh_zeile(item: dict, pass_nr: int) -> dict:
    """Eine Zeile aus der Modellantwort, wie sie zurueckkam (ungeprueft)."""
    zeile: Dict[str, Any] = {"pass": int(pass_nr), "status": "roh",
                             "quote_start": -1, "quote_end": -1}
    for feld in _ZEILEN_FELDER:
        zeile[feld] = (_wert(item.get(feld)) if feld in _ZAHL_FELDER
                       else _text(item.get(feld), 160))
    zeile["quote"] = _text(item.get("quote"), MAX_ZITAT)
    return zeile


def gespeicherte_zeile(row: dict) -> dict:
    """Eine gespeicherte Zeile mit Zitatpruefung fuer die Anzeige."""
    quote = _text(row.get("quote"), MAX_ZITAT)
    start, ende = int(row.get("quote_start") or -1), int(row.get("quote_end") or -1)
    abgelehnt = str(row.get("rejection_reason") or "").strip()
    if abgelehnt:
        status = "abgelehnt"
    elif start >= 0 and ende > start:
        status = "belegt"
    else:
        status = "zitat_fehlt"
    aus: Dict[str, Any] = {
        "pass": int(row.get("extraction_pass") or 0), "status": status,
        "quote": quote, "quote_start": start, "quote_end": ende,
        "disputed": int(row.get("disputed") or 0),
        "rejection_reason": _text(abgelehnt, 200),
    }
    for feld in _ZEILEN_FELDER:
        aus[feld] = (_wert(row.get(feld)) if feld in _ZAHL_FELDER
                     else _text(row.get(feld), 160))
    return aus


def auftrag_aus_messages(messages: Any) -> dict:
    """System- und Nutzerauftrag eines Modellaufrufs, gekuerzt."""
    system, frage = "", ""
    for m in messages or []:
        if not isinstance(m, dict):
            continue
        if m.get("role") == "system" and not system:
            system = str(m.get("content") or "")
        elif m.get("role") == "user" and not frage:
            frage = str(m.get("content") or "")
    return {"system": _text(system, MAX_AUFTRAG),
            "user": _text(frage, MAX_AUFTRAG),
            "system_zeichen": len(system), "user_zeichen": len(frage)}


def pass_nummer(messages: Any) -> int:
    """Welche Lesung ist das? Der Extractor schreibt es in den Systemprompt."""
    for m in messages or []:
        if isinstance(m, dict) and m.get("role") == "system":
            roh = str(m.get("content") or "")
            if "INDEPENDENT THIRD READER" in roh:
                return 3
            if "INDEPENDENT SECOND READER" in roh:
                return 2
            return 1
    return 1


class AgentLive:
    """Schnappschuss und Ereignisse eines Laufs (threadsicher, fehlertolerant)."""

    def __init__(self, lauf_dir, *, lauf_id: str = "", thema: str = "",
                 pico: Optional[dict] = None, modell: str = "", modus: str = ""):
        self.ordner = Path(lauf_dir) / "berichte"
        self._sperre = threading.RLock()
        self._datei = self.ordner / "agent_live.json"
        self._jsonl = self.ordner / "agent_live.jsonl"
        self._tmp = self.ordner / (".agent_live-%s.tmp" % uuid.uuid4().hex[:8])
        self.daten: Dict[str, Any] = {
            "schema": SCHEMA, "lauf_id": str(lauf_id or ""),
            "thema": str(thema or ""),
            "pico": {k: str((pico or {}).get(k) or "") for k in _PICO_FELDER},
            "modell": str(modell or ""), "modus": str(modus or ""),
            "gestartet": _iso(), "aktualisiert": _iso(),
            "zustand": "laeuft", "phase": "Vorbereitung",
            "schritt": "Lauf startet", "studien": [], "aktuell": {},
            "ereignisse": [], "zaehler": {"aufrufe": 0, "gelesen": 0, "zeilen": 0},
        }
        self._speichere()

    # ------------------------------------------------------------ Schreiben
    def _speichere(self) -> None:
        try:
            self.ordner.mkdir(parents=True, exist_ok=True)
            roh = json.dumps(self.daten, ensure_ascii=False, default=str)
            self._tmp.write_text(roh, encoding="utf-8")
            os.replace(str(self._tmp), str(self._datei))
        except OSError:
            pass

    def _notiere(self, text: str, art: str = "info", pmcid: str = "") -> None:
        eintrag = {"zeit": _uhr(), "art": art, "text": _text(text, 400),
                   "pmcid": pmcid}
        self.daten["ereignisse"].append(eintrag)
        if len(self.daten["ereignisse"]) > MAX_EREIGNISSE:
            del self.daten["ereignisse"][:len(self.daten["ereignisse"])
                                         - MAX_EREIGNISSE]
        try:
            self.ordner.mkdir(parents=True, exist_ok=True)
            with self._jsonl.open("a", encoding="utf-8") as f:
                f.write(json.dumps(dict(eintrag, iso=_iso()),
                                   ensure_ascii=False, default=str) + "\n")
        except OSError:
            pass

    def _stempel(self) -> None:
        self.daten["aktualisiert"] = _iso()

    def _studie(self, pmcid: str) -> Optional[dict]:
        for s in self.daten.get("studien") or []:
            if s.get("pmcid") == pmcid:
                return s
        return None

    # -------------------------------------------------------------- Auftrag
    def setze_auftrag(self, *, thema=None, pico=None, modell=None) -> None:
        with self._sperre:
            try:
                if thema is not None:
                    self.daten["thema"] = str(thema)
                if pico is not None:
                    self.daten["pico"] = {k: str(pico.get(k) or "")
                                          for k in _PICO_FELDER}
                if modell is not None:
                    self.daten["modell"] = str(modell)
                self._speichere()
            except Exception:
                pass

    def phase(self, phase: str, schritt: Optional[str] = None) -> None:
        with self._sperre:
            try:
                self.daten["phase"] = str(phase)
                if schritt is not None:
                    self.daten["schritt"] = _text(schritt, 300)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def zustand(self, zustand: str, schritt: Optional[str] = None) -> None:
        with self._sperre:
            try:
                self.daten["zustand"] = str(zustand)
                if schritt is not None:
                    self.daten["schritt"] = _text(schritt, 300)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def notiz(self, text: str, art: str = "info", pmcid: str = "") -> None:
        with self._sperre:
            try:
                self._notiere(text, art, pmcid)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    # ---------------------------------------------------------- Volltexte
    def starte_holen(self, eintraege: List[dict]) -> None:
        with self._sperre:
            try:
                self.daten["phase"] = "Volltexte lesen"
                self.daten["studien"] = [
                    {"pmcid": str(e.get("pmcid") or ""),
                     "titel": _text(e.get("titel"), 220),
                     "jahr": e.get("jahr"), "status": "zu_laden",
                     "grund": "", "text_id": "", "zeichen": 0,
                     "lesezeichen": 0, "leseherkunft": "",
                     "lese_start": -1, "lese_ende": -1,
                     "aufrufe": [], "gespeichert": []}
                    for e in eintraege or [] if e.get("pmcid")]
                self.daten["aktuell"] = {}
                n = len(self.daten["studien"])
                self.daten["schritt"] = "Volltexte werden geladen (0 von %d)" % n
                self._notiere("Volltexte: %d Studien werden geladen" % n)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def volltext_geholt(self, pmcid: str, ok: bool, grund: str = "",
                        aus_cache: bool = False) -> None:
        with self._sperre:
            try:
                treffer = self._studie(pmcid)
                if treffer is None:
                    return
                treffer["status"] = "geladen" if ok else "fehler"
                treffer["grund"] = "" if ok else _text(grund, 200)
                fertig = sum(1 for s in self.daten["studien"]
                             if s.get("status") in ("geladen", "fehler"))
                self.daten["schritt"] = ("Volltexte werden geladen (%d von %d)"
                                         % (fertig, len(self.daten["studien"])))
                self._notiere("Volltext %s: %s" % (
                    pmcid, "geladen" if ok else "Fehler: " + _text(grund, 160)),
                    "gut" if ok else "warn", pmcid)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    # ------------------------------------------------------------ Lesung
    def starte_lesen(self, eintraege: List[dict]) -> None:
        with self._sperre:
            try:
                self.daten["phase"] = "Zahlen auslesen"
                self.daten["studien"] = [
                    {"pmcid": str(e.get("pmcid") or ""),
                     "titel": _text(e.get("titel"), 220),
                     "jahr": e.get("jahr"), "status": "wartet",
                     "grund": "", "text_id": "", "zeichen": 0,
                     "lesezeichen": 0, "leseherkunft": "",
                     "lese_start": -1, "lese_ende": -1,
                     "aufrufe": [], "gespeichert": []}
                    for e in eintraege or [] if e.get("pmcid")]
                self.daten["aktuell"] = {}
                n = len(self.daten["studien"])
                self.daten["schritt"] = "Doppellektuere: %d Studien zu lesen" % n
                self._notiere("Doppellektuere: %d Studien zu lesen" % n)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def oeffne_studie(self, pmcid: str, text_id: str = "", *, titel: str = "",
                      jahr=None, zeichen: int = 0, lesezeichen: int = 0,
                      leseherkunft: str = "", lese_start: int = -1,
                      lese_ende: int = -1) -> None:
        with self._sperre:
            try:
                treffer = self._studie(pmcid)
                if treffer is None:
                    treffer = {"pmcid": pmcid, "titel": _text(titel, 220),
                               "jahr": jahr, "status": "wartet", "grund": "",
                               "text_id": "", "zeichen": 0, "lesezeichen": 0,
                               "leseherkunft": "", "lese_start": -1,
                               "lese_ende": -1, "aufrufe": [],
                               "gespeichert": []}
                    self.daten["studien"].append(treffer)
                try:
                    ls, le = int(lese_start), int(lese_ende)
                except (TypeError, ValueError):
                    ls, le = -1, -1
                if not (0 <= ls < le):
                    ls, le = -1, -1
                treffer.update({
                    "status": "offen", "text_id": str(text_id or ""),
                    "zeichen": int(zeichen or 0),
                    "lesezeichen": int(lesezeichen or 0),
                    "leseherkunft": _text(leseherkunft, 160),
                    "lese_start": ls, "lese_ende": le, "grund": "",
                    "begonnen": _uhr()})
                if titel:
                    treffer["titel"] = _text(titel, 220)
                if jahr is not None:
                    treffer["jahr"] = jahr
                kennungen = [s.get("pmcid") for s in self.daten["studien"]]
                nr = (kennungen.index(pmcid) + 1) if pmcid in kennungen else 0
                self.daten["aktuell"] = {
                    "pmcid": pmcid, "titel": treffer.get("titel") or "",
                    "pass": 0, "status": "vorbereitet", "begonnen": _uhr(),
                    "call": None}
                self.daten["schritt"] = ("Studie %d von %d geöffnet: %s"
                                         % (nr, len(kennungen), pmcid))
                self._notiere("Studie geöffnet: %s (%d Zeichen, Lesefenster %d "
                              "Zeichen, %s)" % (pmcid, int(zeichen or 0),
                                                int(lesezeichen or 0),
                                                _text(leseherkunft, 80)),
                              "info", pmcid)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def aufruf_start(self, pass_nr: int, auftrag: dict) -> int:
        with self._sperre:
            nr = 0
            try:
                nr = int(self.daten["zaehler"].get("aufrufe") or 0) + 1
                self.daten["zaehler"]["aufrufe"] = nr
                call = {"nr": nr, "pass": int(pass_nr), "begonnen": _uhr(),
                        "dauer_ms": None, "status": "laeuft",
                        "auftrag": auftrag, "zeilen": [], "antwort": "",
                        "fehler": ""}
                aktuell = dict(self.daten.get("aktuell") or {})
                pmcid = str(aktuell.get("pmcid") or "")
                treffer = self._studie(pmcid)
                if treffer is not None:
                    treffer["aufrufe"].append(call)
                aktuell.update({"pass": int(pass_nr),
                                "status": "wartet_auf_modell", "call": call})
                self.daten["aktuell"] = aktuell
                self.daten["schritt"] = ("%s: Modell liest (Pass %d)"
                                         % (pmcid, int(pass_nr)))
                self._notiere("Pass %d: Modell liest %s"
                              % (int(pass_nr), pmcid), "info", pmcid)
                self._stempel()
                self._speichere()
            except Exception:
                pass
            return nr

    def aufruf_ende(self, nr: int, ergebnis=None, fehler: str = "",
                    dauer_ms: Optional[int] = None, antwort=None) -> None:
        with self._sperre:
            try:
                aktuell = dict(self.daten.get("aktuell") or {})
                pmcid = str(aktuell.get("pmcid") or "")
                call = aktuell.get("call")
                if call is not None and int(call.get("nr") or 0) != int(nr or 0):
                    call = None
                if call is None:
                    treffer = self._studie(pmcid)
                    for c in (treffer or {}).get("aufrufe") or []:
                        if int(c.get("nr") or 0) == int(nr or 0):
                            call = c
                            break
                if call is None:
                    return
                call["dauer_ms"] = dauer_ms
                call["antwort"] = _antwort_text(
                    ergebnis if antwort is None else antwort)
                pass_nr = int(call.get("pass") or 1)
                zeilen: List[dict] = []
                if ergebnis is not None:
                    try:
                        from ..llm.engine import unwrap_json_list
                        rohe = unwrap_json_list(ergebnis)
                    except Exception:
                        rohe = []
                    for item in rohe or []:
                        if isinstance(item, dict):
                            zeilen.append(_roh_zeile(item, pass_nr))
                if fehler or ergebnis is None:
                    call["status"] = "fehler"
                    call["fehler"] = _text(
                        fehler or "Keine gueltige JSON-Antwort", 240)
                    call["zeilen"] = zeilen
                    aktuell["status"] = "fehler" if fehler else "antwort_fehlt"
                    self.daten["schritt"] = ("%s: Antwort fehlgeschlagen (Pass %d)"
                                             % (pmcid, pass_nr))
                    self._notiere("Pass %d für %s: %s" % (
                        pass_nr, pmcid, call["fehler"]), "warn", pmcid)
                else:
                    call["status"] = "fertig"
                    call["zeilen"] = zeilen
                    aktuell["status"] = "antwort_da"
                    self.daten["schritt"] = ("%s: Modell liefert %d Zeile(n) "
                                             "(Pass %d)" % (pmcid, len(zeilen),
                                                            pass_nr))
                    self._notiere("Pass %d für %s: %d Zeile(n) in der Antwort"
                                  % (pass_nr, pmcid, len(zeilen)), "gut", pmcid)
                self.daten["aktuell"] = aktuell
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def schliesse_studie(self, pmcid: str, zeilen: Optional[List[dict]] = None,
                         *, aufrufe: int = 0, fehler: str = "") -> None:
        with self._sperre:
            try:
                treffer = self._studie(pmcid)
                gespeichert = [gespeicherte_zeile(z) for z in (zeilen or [])
                               if isinstance(z, dict)]
                if treffer is not None:
                    treffer["aufrufe_gesamt"] = int(aufrufe or 0)
                    treffer["gespeichert"] = gespeichert
                    treffer["beendet"] = _uhr()
                    if fehler:
                        treffer["status"] = "fehler"
                        treffer["grund"] = _text(fehler, 240)
                    elif gespeichert:
                        treffer["status"] = "gelesen"
                    else:
                        treffer["status"] = "leer"
                z = self.daten["zaehler"]
                z["gelesen"] = int(z.get("gelesen") or 0) + 1
                z["zeilen"] = int(z.get("zeilen") or 0) + len(gespeichert)
                aktuell = dict(self.daten.get("aktuell") or {})
                if str(aktuell.get("pmcid") or "") == pmcid:
                    aktuell["status"] = "fehler" if fehler else "gespeichert"
                    self.daten["aktuell"] = aktuell
                belegt = sum(1 for x in gespeichert if x.get("status") == "belegt")
                self.daten["schritt"] = (
                    "%s: %d Zeilen gespeichert (%d Aufrufe)%s"
                    % (pmcid, len(gespeichert), int(aufrufe or 0),
                       (", " + _text(fehler, 120)) if fehler else ""))
                self._notiere(
                    "%s: %d Zeilen gespeichert, davon %d mit belegtem Zitat"
                    % (pmcid, len(gespeichert), belegt),
                    "gut" if not fehler else "warn", pmcid)
                self._stempel()
                self._speichere()
            except Exception:
                pass

    def beende(self, zustand: str = "fertig", text: str = "") -> None:
        with self._sperre:
            try:
                self.daten["zustand"] = str(zustand or "fertig")
                if text:
                    self.daten["schritt"] = _text(text, 300)
                if zustand in ("fertig", "abgebrochen"):
                    self.daten["phase"] = "abgeschlossen"
                self._notiere(text or ("Lauf beendet: %s" % zustand),
                              "gut" if zustand == "fertig" else "warn")
                self._stempel()
                self._speichere()
            except Exception:
                pass


class LiveLLM:
    """Huelle um das Modell: jeder Aufruf steht danach im Live-Bild."""

    def __init__(self, llm, live: AgentLive):
        self._llm = llm
        self._live = live

    def __getattr__(self, name):
        return getattr(self._llm, name)

    async def chat_json(self, messages, **kwargs):
        auftrag = auftrag_aus_messages(messages)
        pass_nr = pass_nummer(messages)
        try:
            nr = self._live.aufruf_start(pass_nr, auftrag)
        except Exception:
            nr = 0
        anfang = time.time()
        try:
            ergebnis = await self._llm.chat_json(messages, **kwargs)
        except Exception as exc:
            try:
                self._live.aufruf_ende(
                    nr, ergebnis=None, fehler=repr(exc),
                    dauer_ms=int((time.time() - anfang) * 1000))
            except Exception:
                pass
            raise
        try:
            self._live.aufruf_ende(
                nr, ergebnis=ergebnis, antwort=ergebnis,
                dauer_ms=int((time.time() - anfang) * 1000))
        except Exception:
            pass
        return ergebnis


__all__ = ["AgentLive", "LiveLLM", "SCHEMA", "auftrag_aus_messages",
           "gespeicherte_zeile", "pass_nummer"]
