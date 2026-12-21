"""Lauf der 42 Aufrufe nach LAUF.md. Kennt weder Referenz noch Auswertung.

`python lauf.py stand`
`python lauf.py bereit`                                    prueft alles vor dem Start und sendet nichts
`python lauf.py echt --freigegeben [--hoechstens N]`       kostet Guthaben, nur nach ausdruecklicher Freigabe
`python lauf.py simulation --url http://127.0.0.1:PORT --ziel ORDNER [--zeit SEKUNDEN]`
`python lauf.py prompts`                                   schreibt die Pruefsummen der Anfragen
"""
import argparse
import asyncio
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ANALYSE = HIER.parent
sys.path.insert(0, str(HIER.parents[1]))
import aiohttp

from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v2 import lader

ARME = ("v2", "neutral")
MODELL, TEMPERATUR, MAX_TOKENS, ZEIT = "gwdg/qwen3.5-397b-a17b", 0.0, 8192, 900
VERSUCHE, WARTEN_429, STOERUNG = 2, 5, 3
NEUTRAL = ANALYSE / "validierung_blutdruck_20261220" / "anweisung_neutral.md"


class Halt(Exception):
    """Der Lauf haelt an und kann spaeter fortgesetzt werden."""


# --- Waechter: dieser Prozess darf die Referenz nicht oeffnen ---

ERLAUBT, _waechter = [], {"an": False}


def _norm(p) -> str:
    return os.path.normcase(os.path.abspath(os.fsdecode(p)))


def gesperrt(pfad) -> bool:
    if isinstance(pfad, int):
        return False
    p = _norm(pfad)
    if any(p == e or p.startswith(e + os.sep) for e in ERLAUBT):
        return False
    if p.startswith(_norm(ANALYSE) + os.sep):
        return not (re.search(r"[\\/]volltexte[\\/]PMC\d+\.xml$", p, re.I) or p == _norm(__file__))
    return p.endswith((".csv", ".tsv", ".xlsx", ".xls"))


def _haken(ereignis, args):
    if _waechter["an"] and ereignis == "open" and gesperrt(args[0]):
        raise PermissionError(f"Waechter: {Path(os.fsdecode(args[0])).name} ist fuer den Lauf gesperrt")


def waechter_an(ziel: Path):
    ERLAUBT[:] = [_norm(p) for p in (HIER / "fragen.csv", HIER / "prompts.json", NEUTRAL, ziel / "antworten", ziel / "lauf")]
    if not _waechter["an"]:
        sys.addaudithook(_haken)
        _waechter["an"] = True


# --- Anfragen ---

def anfrage(xml: str, a: str, b: str, arm: str) -> dict:
    """Genau das, was gesendet wird. `aktiv=True` gilt nur fuer diesen Aufbau; im Programm bleibt Version 2 aus."""
    system, frage = lader.nachrichten([], dokument.lade(xml), a, b, einstellung=lader.Einstellung(aktiv=True))
    if arm == "neutral":
        system = {"role": "system", "content": NEUTRAL.read_text(encoding="utf-8").strip()}
    return {"model": MODELL, "messages": [system, frage], "temperature": TEMPERATUR, "max_tokens": MAX_TOKENS, "stream": False, "reasoning_effort": "none",
            "response_format": {"type": "json_object"}}


def summe(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def auftraege() -> dict:
    """{pmcid_arm: Anfrage} in Laufreihenfolge."""
    aus = {}
    with open(HIER / "fragen.csv", encoding="utf-8", newline="") as f:
        for i, z in enumerate(csv.DictReader(f, delimiter=";")):
            xml = (ANALYSE / z["ordner"] / "volltexte" / f"{z['pmcid']}.xml").read_text(encoding="utf-8")
            for arm in ARME if i % 2 == 0 else ARME[::-1]:
                aus[f"{z['pmcid']}_{arm}"] = anfrage(xml, z["variable_a"], z["variable_b"], arm)
    return aus


# --- Platte ---

def sicher(ziel: Path, inhalt: bytes, zwischen: Path):
    """Ganz oder gar nicht: erst daneben schreiben und auf die Platte zwingen, dann umbenennen."""
    with open(zwischen, "wb") as f:
        f.write(inhalt)
        f.flush()
        os.fsync(f.fileno())
    os.replace(zwischen, ziel)


class Ablage:
    def __init__(self, ziel: Path):
        self.antworten, self.lauf = ziel / "antworten", ziel / "lauf"
        self.journal, self.roh = self.lauf / "journal.jsonl", self.lauf / "roh"
        self.antworten.mkdir(parents=True, exist_ok=True)
        self.roh.mkdir(parents=True, exist_ok=True)

    def sperren(self):
        """Gibt das Betriebssystem auch nach einem Absturz frei."""
        self._sperre = open(self.lauf / "sperre", "a+b")
        try:
            if os.name == "nt":
                import msvcrt
                self._sperre.seek(0)
                msvcrt.locking(self._sperre.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._sperre.close()
            raise Halt("es läuft schon ein anderer Lauf in diesem Ordner") from None

    def freigeben(self):
        self._sperre.close()

    def notiere(self, **x):
        kaputt = self.journal.exists() and (alt := self.journal.read_bytes()) and not alt.endswith(b"\n")
        with open(self.journal, "ab") as f:
            f.write((b"\n" if kaputt else b"") + json.dumps({"zeit": time.strftime("%Y-%m-%dT%H:%M:%S"), **x}, ensure_ascii=False).encode("utf-8") + b"\n")
            f.flush()
            os.fsync(f.fileno())

    def eintraege(self) -> list:
        aus = []
        for z in self.journal.read_bytes().split(b"\n") if self.journal.exists() else []:
            try:
                aus.append(json.loads(z))
            except ValueError:                       # nach einem Absturz halb geschriebene Zeile
                continue
        return aus

    def versuche(self, k: str) -> int:
        """Gesendete Anfragen ohne die, die der Anbieter nachweislich nicht angenommen hat."""
        n = Counter(e["was"] for e in self.eintraege() if e.get("auftrag") == k)
        return n["gesendet"] - n["nicht angenommen"]

    def fertig(self, k: str) -> bool:
        return (self.antworten / f"{k}.txt").exists()

    def schreibe(self, k: str, text: str):
        sicher(self.antworten / f"{k}.txt", text.encode("utf-8"), self.lauf / "zwischen.tmp")

    def gesichert(self, k: str) -> str:
        """Text aus einer schon gesicherten Antwort des Anbieters, sonst leer."""
        for p in sorted(self.roh.glob(f"{k}_*.json")):
            if text := inhalt(p.read_bytes())[0]:
                return text
        return ""


def inhalt(roh: bytes) -> tuple:
    """(Text, Angaben) aus der Antwort des Anbieters."""
    try:
        x = json.loads(roh)
        w = x["choices"][0]
        text = w["message"].get("content")
        nutzung = x.get("usage") or {}
        return text if isinstance(text, str) and text.strip() else "", {"ende": w.get("finish_reason"), "modell": x.get("model"), "eingabe": nutzung.get("prompt_tokens"), "ausgabe": nutzung.get("completion_tokens")}
    except (ValueError, LookupError, TypeError, AttributeError):
        return "", {"ende": "unlesbar"}


# --- Ein Aufruf ---

async def sende(url: str, schluessel: str, payload: dict, zeit: float) -> tuple:
    """(Art, Status, Koerper, Wartezeit). Art: antwort, warten, halt oder gescheitert. Sendet genau einmal."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=zeit, connect=30)) as s:
            async with s.post(f"{url}/chat/completions", json=payload, headers={"Authorization": f"Bearer {schluessel}"}, allow_redirects=False) as r:
                koerper = await r.read()
                art = "antwort" if r.status == 200 else "warten" if r.status == 429 else "gescheitert" if r.status >= 500 else "halt"
                return art, r.status, koerper, r.headers.get("Retry-After")
    except aiohttp.ClientConnectorError:
        return "halt", "nicht erreichbar", b"", None
    except (asyncio.TimeoutError, aiohttp.ClientError, OSError) as f:
        return "gescheitert", type(f).__name__, b"", None


def pause(retry_after, nr: int) -> float:
    try:
        return min(max(float(retry_after), 0), 600)
    except (TypeError, ValueError):
        return min(10 * 2 ** nr, 300)


async def laufe(ab: Ablage, auf: dict, sende_, hoechstens=None, schlafe=asyncio.sleep, melde=print) -> dict:
    """Runde 1 und 2 ueber alle offenen Auftraege. `sende_(payload)` liefert dasselbe wie `sende`."""
    gesendet = stoerungen = 0
    for runde in range(1, VERSUCHE + 1):
        for k, payload in auf.items():
            if ab.fertig(k):
                continue
            if text := ab.gesichert(k):
                ab.schreibe(k, text)
                ab.notiere(was="aus gesicherter Antwort wiederhergestellt", auftrag=k)
                continue
            if (n := ab.versuche(k)) >= VERSUCHE:
                ab.schreibe(k, "")
                ab.notiere(was="technisch gescheitert", auftrag=k)
                melde(f"{k}: nach {n} Versuchen ohne Antwort, leere Datei")
                continue
            if n >= runde:                             # der zweite Versuch kommt erst, wenn alle anderen dran waren
                continue
            for nr in range(WARTEN_429 + 1):
                if hoechstens is not None and gesendet >= hoechstens:
                    return stand(ab, auf)
                ab.notiere(was="gesendet", auftrag=k, versuch=n + 1, anfrage=summe(payload))
                gesendet += 1
                start = time.monotonic()
                art, status, koerper, wartezeit = await sende_(payload)
                if art != "warten":
                    break
                ab.notiere(was="nicht angenommen", auftrag=k, status=status)
                if nr == WARTEN_429:
                    raise Halt("der Anbieter lehnt weiter wegen zu vieler Anfragen ab; später fortsetzen")
                melde(f"{k}: zu viele Anfragen, warte {pause(wartezeit, nr):.0f} s")
                await schlafe(pause(wartezeit, nr))
            if art == "halt":
                ab.notiere(was="nicht angenommen", auftrag=k, status=status)
                raise Halt(f"Anbieter: {status}. Nichts verbraucht, nach Behebung fortsetzen")
            text, angaben = "", {}
            if art == "antwort":
                sicher(ab.roh / f"{k}_{n + 1}.json", koerper, ab.lauf / "zwischen.tmp")
                text, angaben = inhalt(koerper)
            if text:
                ab.schreibe(k, text)
                ab.notiere(was="beantwortet", auftrag=k, sekunden=round(time.monotonic() - start, 1), zeichen=len(text), **angaben)
                melde(f"{k}: {len(text)} Zeichen" + (", ABGESCHNITTEN" if angaben["ende"] == "length" else ""))
                stoerungen = 0
                continue
            ab.notiere(was="gescheitert", auftrag=k, status=status if art != "antwort" else "leere Antwort")
            melde(f"{k}: gescheitert ({status if art != 'antwort' else 'leere Antwort'}), Versuch {n + 1}")
            stoerungen += 1
            if stoerungen >= STOERUNG:
                raise Halt(f"{STOERUNG} gescheiterte Versuche hintereinander; Störung beim Anbieter prüfen, dann fortsetzen")
    for k in auf:                                      # zweiter Versuch gescheitert: Datei fuer die Auswertung
        if not ab.fertig(k) and ab.versuche(k) >= VERSUCHE:
            ab.schreibe(k, "")
            ab.notiere(was="technisch gescheitert", auftrag=k)
    return stand(ab, auf)


def stand(ab: Ablage, auf) -> dict:
    e = ab.eintraege()
    b = [x for x in e if x["was"] == "beantwortet"]
    return {"erledigt": sum(ab.fertig(k) for k in auf), "von": len(auf), "beantwortet": sum(ab.fertig(k) and (ab.antworten / f"{k}.txt").stat().st_size > 0 for k in auf),
            "gesendet": sum(x["was"] == "gesendet" for x in e), "nicht angenommen": sum(x["was"] == "nicht angenommen" for x in e), "gescheitert": sum(x["was"] == "gescheitert" for x in e),
            "abgeschnitten": sum(x.get("ende") == "length" for x in b), "modelle": sorted({str(x.get("modell")) for x in b}),
            "token": {f: sum(x.get(f) or 0 for x in b) for f in ("eingabe", "ausgabe")}}


def main():
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument("was", choices=("stand", "bereit", "echt", "simulation", "prompts"))
    p.add_argument("--freigegeben", action="store_true")
    p.add_argument("--hoechstens", type=int)
    p.add_argument("--url", default="")
    p.add_argument("--ziel", type=Path, default=HIER)
    p.add_argument("--zeit", type=float, default=ZEIT)
    a = p.parse_args()
    if a.was == "echt" and (not a.freigegeben or a.url or a.ziel != HIER or a.zeit != ZEIT):
        sys.exit("Der echte Lauf braucht die ausdrückliche Freigabe des Nutzers und --freigegeben, ohne andere Schalter als --hoechstens")
    if a.was == "simulation" and (not re.fullmatch(r"http://127\.0\.0\.1:\d+", a.url) or a.ziel.resolve() == HIER):
        sys.exit("Die Simulation braucht --url http://127.0.0.1:PORT und einen eigenen Ordner --ziel")
    if a.was in ("bereit", "echt", "simulation") and subprocess.run([sys.executable, str(HIER / "einfrieren_offen.py")]).returncode:
        sys.exit("Seit dem Einfrieren wurde etwas verändert; nichts gesendet")
    ziel = a.ziel.resolve()
    if a.was != "prompts":
        waechter_an(ziel)
    auf = auftraege()
    summen = {k: summe(x) for k, x in auf.items()}
    if a.was == "prompts":
        (HIER / "prompts.json").write_text(json.dumps(summen, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(len(auf), "Anfragen;", sum(len(m["content"]) for x in auf.values() for m in x["messages"]), "Zeichen insgesamt")
        return
    if json.loads((HIER / "prompts.json").read_text(encoding="utf-8")) != summen:
        sys.exit("Eine Anfrage weicht von prompts.json ab; nichts gesendet")
    if a.was == "simulation":
        url, schluessel = a.url, "simulation"
    elif a.was != "stand":
        os.chdir(HIER.parents[1])                      # die Konfiguration des Programms wird relativ zum Startordner gelesen
        from research_agent.meta import projects
        anbieter = projects.aktiver_provider()
        url, schluessel = anbieter["base_url"], anbieter["api_key"]
        if not url.startswith("https://") or not schluessel:
            sys.exit("Kein Anbieter mit Schlüssel eingerichtet; nichts gesendet")
        if a.was == "bereit":
            print(f"bereit: {len(auf)} Anfragen unverändert, Anbieter und Schlüssel vorhanden. Nichts gesendet")
            return
    ab = Ablage(ziel)
    if a.was == "stand":
        print(json.dumps(stand(ab, auf), ensure_ascii=False))
        return
    try:
        ab.sperren()
        try:
            e = asyncio.run(laufe(ab, auf, lambda x: sende(url, schluessel, x, a.zeit), a.hoechstens, melde=lambda t: print(t, flush=True)))
        finally:
            ab.freigeben()
    except Halt as h:
        print(json.dumps(stand(ab, auf), ensure_ascii=False))
        sys.exit(f"ANGEHALTEN: {h}")
    print(json.dumps(e, ensure_ascii=False))


if __name__ == "__main__":
    main()
