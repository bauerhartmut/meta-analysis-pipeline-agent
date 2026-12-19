"""Waechter des Studios: misst laufende Laeufe und meldet sich von selbst.

Bewusst ohne Modell: der Chat teilt sich das Kontingent mit dem Lauf, und eine
Meldung soll nur enthalten, was gemessen wurde. Der Waechter greift nie ein; er
startet, aendert und beendet nichts.

Fortschritt ist eine Aenderung, die der Waechter selbst sieht (neue Logzeile,
neuer Volltext, neue Phase). Dateizeiten taugen nicht: uebernommene Volltexte
behalten beim Kopieren ihre alte Zeit.
"""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .. import literature, projects

TAKT = 20.0                        # Sekunden zwischen zwei Pruefungen
FENSTER = 600.0                    # Tempo der Volltexte: letzte 10 Minuten
ERNEUT = 1800.0                    # dieselbe Meldung fruehestens nach 30 Minuten
REST_LANG = 2700.0                 # ab 45 Minuten Restzeit gilt das Laden als langsam
ANTEIL_FEHLEND = 0.2
PROTOKOLL = "waechter.jsonl"
OK, LANGSAM, STEHT = "ok", "langsam", "steht"

# Phase -> (Text, ab hier langsam, ab hier Stillstand), Sekunden ohne Fortschritt.
# Gesetzte Grenzen, angelehnt an fruehere Laeufe (Dezember 2026): Suche 3 bis
# 102 s; Extraktion je Studie Median 10 s, 95 % unter 93 s, laengste 249 s
# (n = 86). Ein Volltextabruf darf mit allen Versuchen rund 6 Minuten dauern,
# im Nachlauf rund 11.
PHASEN = {
    "vorbereitung": ("Vorbereitung", 180, 600),
    "suche": ("Suche in Europe PMC", 180, 900),
    "volltexte": ("Volltexte laden", 420, 900),
    "lesen": ("Zahlen aus den Studien lesen", 300, 900),
    "auswerten": ("Auswertung", 600, 1800),
    "dateien": ("Eigene Dateien auswerten", 300, 900),
    "pruefung": ("wartet auf deine Pr\u00fcfung", None, None),
}
ENDE = ("fertig", "fehler", "abgebrochen", "unterbrochen")


def dauer(sekunden: float) -> str:
    s = max(0, int(sekunden))
    if s < 90:
        return "%d Sekunden" % s
    if s < 5400:
        return "%d Minuten" % round(s / 60)
    return ("%.1f Stunden" % (s / 3600)).replace(".", ",")


def _epoche(iso: str) -> Optional[float]:
    try:
        return datetime.fromisoformat(iso).timestamp()
    except (TypeError, ValueError):
        return None


def _phase(status: dict) -> str:
    """Aus vorhandenen Berichten: `schritt` bleibt von der Suche bis zur Pruefung gleich."""
    if status.get("zustand") == "wartet":
        return "pruefung"
    if not (status.get("schritte") or {}).get("autonome_suche", True):
        return "dateien"
    berichte = Path(status.get("lauf_verzeichnis") or ".") / "berichte"
    for datei, phase in (("04_extraktion.md", "auswerten"), ("02_volltexte.md", "lesen"),
                         ("01_suche.md", "volltexte"), ("begriffe.json", "suche")):
        if (berichte / datei).exists():
            return phase
    return "vorbereitung"


def netz_text(jetzt: Optional[float] = None) -> str:
    """Was Europe PMC in den letzten 5 Minuten geliefert hat; leer ohne Abruf."""
    n = literature.netz_lage(300.0, jetzt)
    if not n["abrufe"]:
        return ""
    tempo = " bei %s KB/s je Abruf" % (("%.0f" if n["kb_s"] >= 10 else "%.1f") % n["kb_s"]).replace(".", ",")
    return "Europe PMC: in den letzten 5 Minuten %d Abrufe, davon %d gescheitert,%s" % (
        n["abrufe"], n["fehler"], tempo)


class Waechter:
    """Beobachtet alle Laeufe dieses Prozesses. `melde` bekommt fertige Meldungen."""

    def __init__(self, basis=None, melde: Optional[Callable[[dict], None]] = None, uhr=time.time):
        self.basis, self.melde, self.uhr = basis, melde, uhr
        self.geprueft: Optional[float] = None
        self._gesehen: Dict[str, dict] = {}
        self._sperre = threading.RLock()
        self._halt = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ---------------------------------------------------------------- Messung
    def _miss(self, lauf: dict) -> dict:
        s, jetzt = lauf["status"], self.uhr()
        g = self._gesehen.get(s["lauf_id"])
        phase = _phase(s)
        texte = len(list((Path(s["lauf_verzeichnis"]) / "fulltext").glob("*.txt")))
        start = _epoche(s.get("gestartet") or "") or jetzt
        bewegt = s.get("bewegt") or start
        if g is None:
            g = {"phase": phase, "texte": texte, "bewegt": bewegt, "tempo": [(jetzt, texte)],
                 "gemeldet": {}, "problem": "", "ende": False}
            self._gesehen[s["lauf_id"]] = g
            # Startmarke fuer `suche_unterbrochene`; hier, weil auch die Seite (`lage`) zuerst messen kann.
            self._notiere(Path(s["lauf_verzeichnis"]), {"art": "start", "zeit": s.get("gestartet")})
        if phase != g["phase"]:
            g.update(phase=phase, bewegt=jetzt, tempo=[(jetzt, texte)])
        if texte != g["texte"]:
            g.update(texte=texte, bewegt=jetzt)
        g["bewegt"] = max(g["bewegt"], bewegt)
        g["tempo"] = [x for x in g["tempo"] if jetzt - x[0] <= FENSTER] + [(jetzt, texte)]
        f = s.get("fortschritt") or {}
        b = {"name": lauf["name"], "pfad": lauf["pfad"], "lauf_id": s["lauf_id"], "phase": phase,
             "phase_text": PHASEN[phase][0], "laufzeit_s": jetzt - start, "still_s": jetzt - g["bewegt"],
             "ampel": OK, "gruende": [], "stand": "", "fehlend": 0,
             "zu_laden": f.get("zu_laden", 0)}
        if phase == "volltexte":
            b["stand"] = "%d%s Volltexte geladen" % (texte, " von %d" % f["zu_laden"] if f.get("zu_laden") else "")
        elif f.get("zu_lesen"):
            b["stand"] = "%d von %d Studien gelesen" % (f.get("gelesen", 0), f["zu_lesen"])
        if f.get("ohne_volltext") and f.get("zu_laden"):
            b["fehlend"] = f["ohne_volltext"]
            b["stand"] += "%s%d von %d Volltexten fehlen" % (
                ", " if b["stand"] else "", f["ohne_volltext"], f["zu_laden"])
        self._bewerte(b, g, f, texte, jetzt)
        return b

    @staticmethod
    def _bewerte(b: dict, g: dict, f: dict, texte: int, jetzt: float) -> None:
        _, langsam, steht = PHASEN[b["phase"]]
        if langsam is None:
            return
        if b["still_s"] >= langsam:
            b["ampel"] = STEHT if b["still_s"] >= steht else LANGSAM
            b["gruende"].append("seit %s kein Fortschritt" % dauer(b["still_s"]))
        if b["phase"] == "volltexte" and f.get("zu_laden"):
            (t0, n0), (t1, n1) = g["tempo"][0], g["tempo"][-1]
            rest = f["zu_laden"] - texte
            if t1 - t0 >= 300 and n1 > n0 and rest > 10:
                b["rest_s"] = rest * (t1 - t0) / (n1 - n0)
                if b["rest_s"] > REST_LANG:
                    b["ampel"] = b["ampel"] if b["ampel"] == STEHT else LANGSAM
                    b["gruende"].append("bei diesem Tempo laden die Volltexte noch etwa %s (gesch\u00e4tzt)"
                                        % dauer(b["rest_s"]))
        netz = literature.netz_lage(300.0, jetzt)
        if b["phase"] in ("suche", "volltexte") and netz["abrufe"] >= 4 and netz["fehler"] >= 0.75 * netz["abrufe"]:
            b["ampel"] = b["ampel"] if b["ampel"] == STEHT else LANGSAM
            b["gruende"].append("fast alle Abrufe bei Europe PMC scheitern")
        fehler, gelesen = f.get("lesefehler", 0), f.get("gelesen", 0)
        if b["phase"] == "lesen" and fehler >= 3 and fehler >= 0.3 * gelesen:
            b["ampel"] = b["ampel"] if b["ampel"] == STEHT else LANGSAM
            b["gruende"].append("bei %d von %d gelesenen Studien ist das Modell gescheitert" % (fehler, gelesen))

    def lage(self) -> List[dict]:
        """Messwerte aller aktiven Laeufe, frisch erhoben."""
        with self._sperre:
            return [self._miss(x) for x in projects.laeufe_im_prozess(self.basis) if x["laeuft"]]

    # --------------------------------------------------------------- Meldungen
    def _sende(self, b: dict, art: str, schwere: str, text: str) -> None:
        eintrag = {"zeit": datetime.now(timezone.utc).isoformat(timespec="seconds"), "art": art, "text": text}
        self._notiere(Path(b["verzeichnis"]), eintrag)
        if self.melde:
            self.melde({"art": art, "schwere": schwere, "inhalt": text, "lauf_id": b["lauf_id"],
                        "ansicht": {"ansicht": "projekt", "pfad": b["pfad"], "titel": b["name"]}})

    @staticmethod
    def _notiere(lauf_dir: Path, eintrag: dict) -> None:
        try:
            with (lauf_dir / "berichte" / PROTOKOLL).open("a", encoding="utf-8") as f:
                f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def pruefe(self) -> None:
        """Ein Herzschlag: alle Laeufe messen und Aenderungen melden."""
        with self._sperre:
            for lauf in projects.laeufe_im_prozess(self.basis):
                s = lauf["status"]
                if not lauf["laeuft"] and s["lauf_id"] not in self._gesehen:
                    continue                           # war schon vor dem Waechter zu Ende
                b = dict(self._miss(lauf), verzeichnis=s["lauf_verzeichnis"])
                g = self._gesehen[s["lauf_id"]]
                if not lauf["laeuft"]:
                    if not g["ende"]:
                        g["ende"] = True
                        self._ende(b, s)
                    continue
                self._problem(b, g)
            self.geprueft = self.uhr()

    def _problem(self, b: dict, g: dict) -> None:
        jetzt, name = self.uhr(), "**%s**" % b["name"]

        def faellig(art: str) -> bool:
            if jetzt - g["gemeldet"].get(art, -ERNEUT) < ERNEUT:
                return False
            g["gemeldet"][art] = jetzt
            return True
        if b["phase"] == "pruefung":
            if "wartet" not in g["gemeldet"]:
                g["gemeldet"]["wartet"] = jetzt
                self._sende(b, "wartet", "gut", "%s ist bereit: Der Lauf wartet auf deine Pr\u00fcfung%s. Gerechnet wird "
                            "erst nach deiner Freigabe." % (name, " (%s)" % b["stand"] if b["stand"] else ""))
            g["problem"] = ""
            return
        if b["fehlend"] and "fehlend" not in g["gemeldet"]:
            if b["fehlend"] >= ANTEIL_FEHLEND * b["zu_laden"]:
                g["gemeldet"]["fehlend"] = jetzt
                self._sende(b, "fehlend", "problem", "Bei %s fehlen %d von %d Volltexten. Der Lauf rechnet ohne sie "
                            "weiter, das Ergebnis w\u00e4re also l\u00fcckenhaft." % (name, b["fehlend"], b["zu_laden"]))
        if b["ampel"] == OK:
            if g["problem"]:
                self._sende(b, "erholt", "gut", "%s kommt wieder voran. Phase: %s%s." % (
                    name, b["phase_text"], ", " + b["stand"] if b["stand"] else ""))
                g["problem"] = ""
            return
        schluessel = "%s:%s" % (b["phase"], b["ampel"])
        schlimmer = b["ampel"] == STEHT or g["problem"] != STEHT
        if schlimmer and faellig(schluessel):
            kopf = ("%s steht vermutlich still" if b["ampel"] == STEHT else "%s kommt nur langsam voran") % name
            zeilen = ["%s. Phase: %s%s." % (kopf, b["phase_text"], ", " + b["stand"] if b["stand"] else ""), ""]
            zeilen += ["- " + x[0].upper() + x[1:] for x in b["gruende"]]
            if b["phase"] in ("suche", "volltexte") and netz_text(jetzt):
                zeilen.append("- " + netz_text(jetzt))
            zeilen += ["", "Ich beobachte weiter und melde mich, wenn sich etwas \u00e4ndert."]
            g["problem"] = b["ampel"]
            self._sende(b, b["ampel"], "problem", "\n".join(zeilen))

    def _ende(self, b: dict, s: dict) -> None:
        name, zustand = "**%s**" % b["name"], s.get("zustand")
        if zustand == "fertig":
            k = (s.get("ergebnis") or {}).get("gepoolt")
            text = "%s ist fertig nach %s." % (name, dauer(b["laufzeit_s"]))
            if k is not None:
                text += (" Zusammengerechnet wurden %s Studien." % k if k else
                         " Es konnte keine Studie zusammengerechnet werden.")
            self._sende(b, "fertig", "gut" if k or k is None else "problem", text)
        elif zustand == "abgebrochen":
            self._sende(b, "abgebrochen", "problem", "%s wurde ohne Freigabe beendet, es gibt kein Ergebnis." % name)
        elif zustand == "fehler":
            self._sende(b, "fehler", "problem", "%s ist mit einem Fehler abgebrochen (Phase: %s):\n\n`%s`" % (
                name, b["phase_text"], str(s.get("fehler") or "unbekannt").replace("`", "'")[:300]))
        else:
            self._sende(b, "unterbrochen", "problem", "%s ist mitten in der Arbeit stehen geblieben (Phase: %s)." % (
                name, b["phase_text"]))

    def suche_unterbrochene(self) -> None:
        """Nach einem Neustart: Laeufe melden, die mit dem alten Prozess geendet haben."""
        aktiv = {x["status"]["lauf_id"] for x in projects.laeufe_im_prozess(self.basis)}
        for p in projects.liste_projekte(self.basis):
            ordner = sorted((Path(p["pfad"]) / "laeufe").glob("*/berichte/" + PROTOKOLL), reverse=True)
            if not ordner or ordner[0].parent.parent.name in aktiv:
                continue
            lauf_dir = ordner[0].parent.parent
            try:
                arten = [json.loads(z).get("art") for z in ordner[0].read_text(encoding="utf-8").splitlines() if z]
            except (OSError, ValueError):
                continue
            if any(a in ENDE for a in arten) or (lauf_dir / "berichte" / "studio_status.json").exists():
                continue
            self._sende({"verzeichnis": str(lauf_dir), "lauf_id": lauf_dir.name, "pfad": p["pfad"], "name": p["name"]},
                        "unterbrochen", "problem", "Der Lauf %s von **%s** wurde unterbrochen, weil das Studio beendet "
                        "wurde. Er l\u00e4uft nicht weiter und muss neu gestartet werden." % (lauf_dir.name, p["name"]))

    # ---------------------------------------------------------------- Betrieb
    def starte(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._schleife, name="studio-waechter", daemon=True)
            self._thread.start()

    def stoppe(self) -> None:
        self._halt.set()

    def _schleife(self) -> None:
        try:
            self.suche_unterbrochene()
        except Exception as exc:                       # noqa: BLE001 - der Waechter darf nie sterben
            print("Waechter: %r" % (exc,))
        while not self._halt.is_set():
            try:
                self.pruefe()
            except Exception as exc:                   # noqa: BLE001 - `geprueft` bleibt stehen, die Seite zeigt es
                print("Waechter: %r" % (exc,))
            self._halt.wait(TAKT)


def zeile(b: dict) -> str:
    """Messwerte eines Laufs als eine Zeile fuer das Modell."""
    urteil = {OK: "KEIN PROBLEM GEMESSEN", LANGSAM: "LANGSAM", STEHT: "STEHT VERMUTLICH STILL"}[b["ampel"]]
    teile = ["Lauf %s laeuft seit %s" % (b["lauf_id"], dauer(b["laufzeit_s"])), "Phase: " + b["phase_text"]]
    if b["stand"]:
        teile.append(b["stand"])
    teile += ["letzter Fortschritt vor %s" % dauer(b["still_s"]),
              "URTEIL DES WAECHTERS: " + urteil + (" (%s)" % "; ".join(b["gruende"]) if b["gruende"] else "")]
    if b["phase"] in ("suche", "volltexte") and netz_text():
        teile.append(netz_text())
    return ", ".join(teile)


__all__ = ["Waechter", "dauer", "netz_text", "zeile", "OK", "LANGSAM", "STEHT"]
