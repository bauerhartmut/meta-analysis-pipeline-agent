"""Auftragsstatus: Zustandsmaschine, Fehlerklassifikation, Aufrufprotokoll.

Anlass: der 190er-Lauf (Schritt 41) hat 20 von 190 Auftraegen endgueltig
verloren, und der Prozess endete trotzdem mit Exit 0. Zwei Ursachen:

1. Ein Fehlschlag wurde als Antwortzeile mit leerem `content` geschrieben und
   galt beim naechsten Start als erledigt — der Auftrag kam nie wieder dran.
2. Wiederholt wurde vier Mal identisch, ohne Fehlerklasse, ohne Jitter und
   ohne Drosselung; ein HTTP 200 mit leerem Inhalt wurde genauso behandelt wie
   ein Timeout.

Dieses Modul trennt die Entscheidungen vom Netzzugriff:

- `klassifiziere` ordnet jedem Versuch eine Klasse zu (ok, voruebergehend,
  dauerhaft, leer). `leer` ist der Fall, in dem eine identische Wiederholung
  nichts bringt: HTTP 200 ohne Inhalt. Der Replay des 190er-Laufs zeigt, dass
  diese Antworten nach 0,11-0,16 s kamen — das Modell hat nicht gerechnet, also
  ist weder ein erschoepftes Tokenlimit noch ein Reasoning-Budget die Ursache.
  `leer` heisst hier: dieselbe Anfrage noch einmal zu senden ist sinnlos.
- `pruefe_inhalt` trennt "Inhalt da" von "Inhalt lesbar". Eine Antwort mit
  Inhalt, die der Parser nicht liest, wird `inhalt_unlesbar` — nicht `ok`, sonst
  gilt sie als erledigt und dasselbe Problem klebt eine Ebene hoeher.
- `wartezeit` rechnet den Backoff mit Full Jitter und laesst ein laengeres
  `Retry-After` gewinnen.
- `Drossel` senkt die Parallelitaet bei 429/503 und erholt sie langsam.
- `verarbeite` faehrt die Auftraege ab, bis jeder endgueltig ist, und liefert
  einen Exit-Code ungleich 0, solange ein Auftrag aufgegeben wurde.
- `lade_zustand` baut den Startzustand aus Journal und Antwortdatei; ein
  frueherer Fehlschlag wird dabei **wieder geoeffnet**, nicht vererbt.

Keine Netzaufrufe, keine Modellabhaengigkeit.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import random
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Klasse(str, Enum):
    OK = "ok"
    VORUEBERGEHEND = "voruebergehend"
    DAUERHAFT = "dauerhaft"
    LEER = "leer"


class Zustand(str, Enum):
    OFFEN = "offen"
    OK = "ok"
    INHALT_UNLESBAR = "inhalt_unlesbar"
    VORUEBERGEHEND_FEHLGESCHLAGEN = "voruebergehend_fehlgeschlagen"
    ENDGUELTIG_FEHLGESCHLAGEN = "endgueltig_fehlgeschlagen"


ENDGUELTIG = (Zustand.OK, Zustand.INHALT_UNLESBAR, Zustand.ENDGUELTIG_FEHLGESCHLAGEN)

# 408 Anfrage-Timeout, 425 Too Early, 429 Rate Limit; 5xx sind Serverfehler.
VORUEBERGEHEND_HTTP = frozenset({408, 425, 429, 500, 501, 502, 503, 504, 507, 509})
# 400/401/403/404 sind Konfigurations- oder Anfragefehler: Wiederholung hilft nicht.
DAUERHAFT_HTTP = frozenset({400, 401, 403, 404, 405, 406, 409, 413, 415, 422, 451})

TIMEOUT_MUSTER = ("timeout", "timed out", "connection", "read operation", "reset", "eof", "ssl", "gateway")


def klassifiziere(ergebnis: dict) -> tuple[Klasse, str]:
    """Klasse eines einzelnen Versuchs und ein kurzer Grund.

    `ergebnis` ist das, was der Aufruf liefert: `http_status`, `content`,
    `error`, `finish_reason`, `retry_after`.
    """
    try:
        status = int(ergebnis.get("http_status") or 0)
    except (TypeError, ValueError):
        status = 0
    inhalt = str(ergebnis.get("content") or "")
    fehler = str(ergebnis.get("error") or "")
    finish = str(ergebnis.get("finish_reason") or "")

    if status == 200 and inhalt.strip():
        return Klasse.OK, ""
    if status == 200:
        if finish == "length":
            return Klasse.LEER, "HTTP 200 ohne Inhalt, finish_reason=length (Tokenlimit, ggf. Reasoning)"
        return Klasse.LEER, "HTTP 200 ohne Inhalt"
    if status in VORUEBERGEHEND_HTTP or 500 <= status < 600:
        return Klasse.VORUEBERGEHEND, f"HTTP {status}"
    if status in DAUERHAFT_HTTP:
        return Klasse.DAUERHAFT, f"HTTP {status}"
    if status == 0:
        klein = fehler.lower()
        grund = "keine Antwort"
        for m in TIMEOUT_MUSTER:
            if m in klein:
                grund = f"keine Antwort: {m}"
                break
        return Klasse.VORUEBERGEHEND, grund
    if 400 <= status < 500:
        return Klasse.DAUERHAFT, f"HTTP {status}"
    return Klasse.VORUEBERGEHEND, f"HTTP {status}"


@dataclass(frozen=True)
class Politik:
    max_versuche: int = 6
    leer_max_versuche: int = 2
    basis_s: float = 5.0
    cap_s: float = 180.0
    max_parallel: int = 4
    start_parallel: int = 2

    def grenze(self, klasse: Klasse) -> int:
        return self.leer_max_versuche if klasse is Klasse.LEER else self.max_versuche


def wartezeit(versuch: int, retry_after=None, politik: Politik = Politik(),
              rnd: random.Random | None = None) -> float:
    """Full Jitter: `uniform(0, min(cap, basis * 2**(versuch-1)))`.

    Ein laengeres `Retry-After` des Servers gewinnt; ein kuerzeres nicht, damit
    die Streuung erhalten bleibt.
    """
    rnd = rnd or random
    obergrenze = min(politik.cap_s, politik.basis_s * (2 ** max(0, versuch - 1)))
    warte = rnd.uniform(0.0, obergrenze) if obergrenze > 0 else 0.0
    if retry_after is not None:
        try:
            server = float(retry_after)
        except (TypeError, ValueError):
            server = 0.0
        warte = max(warte, server)
    return round(warte, 3)


class Drossel:
    """Adaptive Parallelitaet: 429/503 halbiert, Erfolgsserie erholt langsam."""

    def __init__(self, politik: Politik = Politik(), erholung_nach: int = 5):
        self.politik = politik
        self.max_parallel = max(1, politik.max_parallel)
        self.ziel = min(max(1, politik.start_parallel), self.max_parallel)
        self.aktiv = 0
        self.erholung_nach = erholung_nach
        self._erfolge = 0
        self._lock = threading.Lock()

    def warte_auf_platz(self, schlafe=time.sleep, schritt_s: float = 0.05) -> None:
        while True:
            with self._lock:
                if self.aktiv < self.ziel:
                    return
            schlafe(schritt_s)

    def betreten(self) -> None:
        with self._lock:
            self.aktiv += 1

    def verlassen(self) -> None:
        with self._lock:
            self.aktiv = max(0, self.aktiv - 1)

    def melde(self, klasse: Klasse, http_status=None) -> None:
        with self._lock:
            if http_status in (429, 503):
                self.ziel = max(1, self.ziel // 2)
                self._erfolge = 0
            elif klasse is Klasse.OK:
                self._erfolge += 1
                if self._erfolge >= self.erholung_nach and self.ziel < self.max_parallel:
                    self.ziel += 1
                    self._erfolge = 0


@dataclass
class Auftrag:
    kennung: str
    record_id: str
    arm: str
    zustand: Zustand = Zustand.OFFEN
    versuche: int = 0
    letzte_klasse: str = ""
    grund: str = ""

    @property
    def ist_endgueltig(self) -> bool:
        return self.zustand in ENDGUELTIG


@dataclass
class Bericht:
    auftraege: list[Auftrag] = field(default_factory=list)
    versuche: int = 0
    dauer_s: float = 0.0
    parallelitaet_min: int = 0
    parallelitaet_max: int = 0

    @property
    def zaehler(self) -> Counter:
        return Counter(a.zustand.value for a in self.auftraege)

    @property
    def exit_code(self) -> int:
        """0 nur, wenn jeder Auftrag mit lesbarem Inhalt beantwortet wurde.

        6 = ein Auftrag ist nicht terminal (regulaer nicht erreichbar),
        5 = ein Auftrag wurde aufgegeben,
        7 = Inhalt vorhanden, aber nicht lesbar (eigener Zustand, kein `ok`).
        """
        if any(not a.ist_endgueltig for a in self.auftraege):
            return 6
        if any(a.zustand is Zustand.ENDGUELTIG_FEHLGESCHLAGEN for a in self.auftraege):
            return 5
        if any(a.zustand is Zustand.INHALT_UNLESBAR for a in self.auftraege):
            return 7
        return 0

    def als_dict(self) -> dict:
        return {
            "auftraege": len(self.auftraege),
            "zaehler": dict(self.zaehler),
            "versuche": self.versuche,
            "dauer_s": round(self.dauer_s, 3),
            "parallelitaet_min": self.parallelitaet_min,
            "parallelitaet_max": self.parallelitaet_max,
            "exit_code": self.exit_code,
            "fehlgeschlagen": [
                {"kennung": a.kennung, "versuche": a.versuche, "klasse": a.letzte_klasse, "grund": a.grund}
                for a in self.auftraege
                if a.zustand is Zustand.ENDGUELTIG_FEHLGESCHLAGEN
            ],
            "unlesbar": [
                {"kennung": a.kennung, "versuche": a.versuche, "grund": a.grund}
                for a in self.auftraege
                if a.zustand is Zustand.INHALT_UNLESBAR
            ],
        }


class Protokoll:
    """Schreibt je Aufruf eine Zeile; enthaelt keine Schluessel und keinen Prompt."""

    def __init__(self, pfad: Path | str | None = None):
        self.pfad = Path(pfad) if pfad else None
        self._lock = threading.Lock()
        if self.pfad:
            self.pfad.parent.mkdir(parents=True, exist_ok=True)

    def schreibe(self, auftrag: Auftrag, ergebnis: dict, klasse: Klasse, grund: str,
                 naechster_versuch_in_s: float | None = None, parallelitaet: int | None = None,
                 dauer_s: float | None = None) -> None:
        if not self.pfad:
            return
        zeile = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "kennung": auftrag.kennung,
            "record_id": auftrag.record_id,
            "arm": auftrag.arm,
            "versuch": auftrag.versuche,
            "klasse": klasse.value,
            "zustand": auftrag.zustand.value,
            "grund": grund,
            "http_status": ergebnis.get("http_status"),
            "finish_reason": ergebnis.get("finish_reason"),
            "completion_tokens": ergebnis.get("completion_tokens"),
            "reasoning_tokens": ergebnis.get("reasoning_tokens"),
            "reasoning_effort": ergebnis.get("reasoning_effort"),
            "content_zeichen": len(str(ergebnis.get("content") or "")),
            "elapsed_s": ergebnis.get("elapsed_s") if dauer_s is None else round(dauer_s, 2),
            "retry_after": ergebnis.get("retry_after"),
            "naechster_versuch_in_s": naechster_versuch_in_s,
            "parallelitaet": parallelitaet,
        }
        with self._lock:
            with self.pfad.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
                fh.flush()


def bearbeite(auftrag: Auftrag, ruf, politik: Politik, drossel: Drossel,
              protokoll: Protokoll | None = None, bei_erfolg=None,
              rnd: random.Random | None = None, schlafe=time.sleep,
              pruefe_inhalt=None) -> None:
    """Ein Auftrag bis zum endgueltigen Zustand; wiederholt nach Klasse.

    `pruefe_inhalt` bekommt das Ergebnis eines HTTP-200-Aufrufs und sagt, ob der
    Inhalt lesbar ist. Sagt es nein, endet der Auftrag als `inhalt_unlesbar`:
    die Antwort ist da, aber unbrauchbar — weder Erfolg noch Netzfehler, und
    eine identische Wiederholung aendert daran nichts.
    """
    rnd = rnd or random
    while True:
        auftrag.versuche += 1
        drossel.warte_auf_platz(schlafe)
        drossel.betreten()
        start = time.monotonic()
        try:
            ergebnis = ruf(auftrag) or {}
        except Exception as exc:  # Netzfehler jeder Art wird zur Klasse, nicht zum Absturz
            ergebnis = {"http_status": 0, "error": f"{type(exc).__name__}: {exc}", "content": ""}
        finally:
            dauer = time.monotonic() - start
            drossel.verlassen()

        klasse, grund = klassifiziere(ergebnis)
        drossel.melde(klasse, ergebnis.get("http_status"))
        auftrag.letzte_klasse = klasse.value
        auftrag.grund = grund

        if klasse is Klasse.OK and pruefe_inhalt is not None and not pruefe_inhalt(ergebnis):
            auftrag.zustand = Zustand.INHALT_UNLESBAR
            auftrag.grund = "Inhalt vorhanden, aber nicht lesbar"
            if protokoll:
                protokoll.schreibe(auftrag, ergebnis, klasse, auftrag.grund,
                                   dauer_s=dauer, parallelitaet=drossel.ziel)
            return

        if klasse is Klasse.OK:
            auftrag.zustand = Zustand.OK
            if protokoll:
                protokoll.schreibe(auftrag, ergebnis, klasse, grund, dauer_s=dauer, parallelitaet=drossel.ziel)
            if bei_erfolg:
                bei_erfolg(auftrag, ergebnis)
            return

        grenze = politik.grenze(klasse)
        if klasse is Klasse.DAUERHAFT:
            auftrag.zustand = Zustand.ENDGUELTIG_FEHLGESCHLAGEN
            if protokoll:
                protokoll.schreibe(auftrag, ergebnis, klasse, grund, dauer_s=dauer, parallelitaet=drossel.ziel)
            return
        if auftrag.versuche >= grenze:
            auftrag.zustand = Zustand.ENDGUELTIG_FEHLGESCHLAGEN
            auftrag.grund = f"{grund}; aufgegeben nach {auftrag.versuche} Versuchen"
            if protokoll:
                protokoll.schreibe(auftrag, ergebnis, klasse, auftrag.grund, dauer_s=dauer, parallelitaet=drossel.ziel)
            return

        warte = wartezeit(auftrag.versuche, ergebnis.get("retry_after"), politik, rnd)
        auftrag.zustand = Zustand.VORUEBERGEHEND_FEHLGESCHLAGEN
        if protokoll:
            protokoll.schreibe(auftrag, ergebnis, klasse, grund, naechster_versuch_in_s=warte,
                               parallelitaet=drossel.ziel, dauer_s=dauer)
        if warte > 0:
            schlafe(warte)


def verarbeite(auftraege: list[Auftrag], ruf, politik: Politik | None = None,
               protokoll: Protokoll | None = None, bei_erfolg=None,
               rnd: random.Random | None = None, schlafe=time.sleep,
               drossel: Drossel | None = None, parallel: int | None = None,
               pruefe_inhalt=None) -> Bericht:
    """Faehrt alle Auftraege ab, bis jeder endgueltig ist.

    Die Anzahl der Threads ist `parallel` (Standard `politik.max_parallel`);
    die tatsaechlich gleichzeitigen Anfragen begrenzt die `Drossel`.
    """
    politik = politik or Politik()
    drossel = drossel or Drossel(politik)
    parallel = max(1, parallel or politik.max_parallel)
    bericht = Bericht(auftraege=list(auftraege))
    rnd = rnd or random.Random(20261206)
    start = time.monotonic()
    offen = [a for a in auftraege if not a.ist_endgueltig]
    if not offen:
        return bericht

    with cf.ThreadPoolExecutor(max_workers=parallel) as pool:
        futures = {
            pool.submit(bearbeite, a, ruf, politik, drossel, protokoll, bei_erfolg, rnd,
                        schlafe, pruefe_inhalt): a
            for a in offen
        }
        for fut in cf.as_completed(futures):
            fut.result()
    bericht.dauer_s = time.monotonic() - start
    bericht.versuche = sum(a.versuche for a in offen)
    bericht.parallelitaet_min = drossel.ziel
    bericht.parallelitaet_max = drossel.max_parallel
    return bericht


def _letzte_je_kennung(pfad: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not pfad.exists():
        return out
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        kennung = d.get("kennung") or f"{d.get('record_id')}|{d.get('arm')}"
        out[kennung] = d
    return out


def lade_zustand(kennungen: list[str], journal: Path | None = None,
                 antworten: Path | None = None, pruefe_inhalt=None) -> dict[str, dict]:
    """Startzustand je Auftrag aus Antwortdatei und Journal.

    Regeln:
    - Antwort mit **lesbarem** Inhalt -> `ok` (erledigt, wird nicht wiederholt).
    - Antwort mit unlesbarem Inhalt -> `inhalt_unlesbar` (terminal, aber nicht
      `ok`; `pruefe_inhalt` entscheidet, was lesbar heisst).
    - Antwort ohne Inhalt -> `offen`. Ein frueherer Fehlschlag wird also
      **wieder geoeffnet**; genau das verhinderte der alte Runner, weil er
      jede geschriebene Zeile als erledigt ansah.
    - Journal: nur zur Diagnose. Die Zahl der frueheren Versuche wird
      mitgegeben, aber nicht als verbrauchtes Budget vererbt — sonst waere ein
      Auftrag nach einer Stoerungsphase dauerhaft gesperrt.
    """
    zustand = {k: {"zustand": Zustand.OFFEN, "versuche_frueher": 0, "grund_frueher": ""} for k in kennungen}
    if antworten and antworten.exists():
        for zeile in antworten.read_text(encoding="utf-8").splitlines():
            if not zeile.strip():
                continue
            d = json.loads(zeile)
            kennung = f"{d.get('record_id')}|{d.get('arm')}"
            if kennung not in zustand:
                continue
            if not str(d.get("content") or "").strip():
                continue
            lesbar = pruefe_inhalt is None or pruefe_inhalt(d)
            zustand[kennung]["zustand"] = Zustand.OK if lesbar else Zustand.INHALT_UNLESBAR
    if journal:
        for kennung, d in _letzte_je_kennung(journal).items():
            if kennung in zustand:
                zustand[kennung]["versuche_frueher"] += int(d.get("versuch") or 0)
                zustand[kennung]["grund_frueher"] = d.get("grund") or d.get("error") or ""
    return zustand


def klassifiziere_journal(pfad: Path) -> dict:
    """Replay eines vorhandenen Journals ohne Netz: was war wiederholbar?"""
    letzte = _letzte_je_kennung(pfad)
    zeilen, zaehler = [], Counter()
    for kennung, d in sorted(letzte.items()):
        ergebnis = {
            "http_status": d.get("http_status"),
            "content": "x" if d.get("ok") or d.get("content_zeichen") else "",
            "error": d.get("error") or "",
            "finish_reason": d.get("finish_reason"),
        }
        if d.get("ok"):
            klasse, grund = Klasse.OK, ""
        else:
            klasse, grund = klassifiziere(ergebnis)
        zaehler[klasse.value] += 1
        zeilen.append({"kennung": kennung, "versuche": d.get("versuch"),
                       "http_status": d.get("http_status"), "klasse": klasse.value, "grund": grund})
    return {"journal": str(pfad), "auftraege": len(letzte), "zaehler": dict(zaehler), "zeilen": zeilen}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", help="Journal eines Laufs neu klassifizieren (ohne Netz)")
    parser.add_argument("--json", action="store_true", help="Ergebnis als JSON")
    args = parser.parse_args()
    if not args.journal:
        parser.print_help()
        return 2
    befund = klassifiziere_journal(Path(args.journal))
    if args.json:
        print(json.dumps(befund, ensure_ascii=False, indent=2))
        return 0
    print(f"{befund['auftraege']} Auftraege im Journal {befund['journal']}")
    print("Klassen:", befund["zaehler"])
    for z in befund["zeilen"]:
        print(f"  {z['kennung']:<40} v{z['versuche']} HTTP {z['http_status']:<4} {z['klasse']:<14} {z['grund']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
