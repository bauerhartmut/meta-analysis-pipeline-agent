"""Projektverwaltung und Hintergrund-Laeufe des Meta-Analysis Studio.

Ein Projekt ist ein Ordner, kein Datensatz in einer globalen Datenbank:
`data/projekte/<slug>/` traegt `projekt.json` (These, PICO, Modus, Schritte),
`uploads/` (eigene Studien), `volltexte/` (daraus gelesene Texte),
`berichte/` (abgelegte Laufergebnisse) und `laeufe/` (je Lauf ein eigener
Ordner mit `lauf.db`, `berichte/`, `fulltext/`). Zwei Projekte koennen so
dieselbe Frage, aber verschiedene Laeufe tragen, ohne sich zu ueberschreiben.

Drei Aufgaben, alle ohne Netz im Normalbetrieb:

* **Projektverwaltung** - anlegen, oeffnen, speichern, Lauf-Ordner erkennen
  (`entdeckte_laeufe` liest `data/meta_nachbau/`).
* **Zugangsdaten** - ausschliesslich lokal in `data/.studio_secrets.json`
  (gitignored). `oeffentliche_einstellungen` gibt nur maskierte Schluessel
  heraus; `projekt.json` sieht nie einen Schluessel. Ein Verbindungstest
  (`teste_verbindung`) belegt Provider, Modellname und Latenz.
* **Laeufe** - ein Hintergrund-Thread je Projekt. Die Oberflaeche pollt
  `lauf_status` und zeigt Logs, gelesene Studien und bei
  `awaiting_human_review` die bestehende Review-Workbench (`review_ui`).

Zwei Laufwege, beide ueber den Core:

1. `autonome_suche` an: die vollstaendige Pipeline
   (`orchestrator.run_autonomous_meta_analysis`), hybrid pausiert sie und
   oeffnet die Workbench selbst.
2. `autonome_suche` aus: nur eigene Uploads. Die Lesung ist deterministisch
   (gedruckte 2x2-Zeile), optional zusaetzlich die Doppellektuere mit Modell;
   gepoolt wird mit denselben Core-Funktionen (`pruefe_zeilen`,
   `finalisiere`), die auch der Suchlauf nutzt.

Kein Schluessel, kein erfundener Wert: fehlt eine Angabe, steht der Grund im
Lauf-Protokoll, und die Zeile bleibt draussen.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]
PROJEKTE_DIR = ROOT / "data" / "projekte"
NACHBAU_DIR = ROOT / "data" / "meta_nachbau"
SECRETS_DATEI = ROOT / "data" / ".studio_secrets.json"

PROJEKT_DATEI = "projekt.json"
UNTERORDNER = ("uploads", "volltexte", "berichte", "laeufe")

# Schritte, die das Studio je Projekt schalten kann. Der Schluessel ist der
# Name in `projekt.json`, der Wert ist (Titel, Kurzhilfe).
SCHRITTE: Dict[str, Tuple[str, str]] = {
    "autonome_suche": (
        "Autonome Suche (Europe PMC)",
        "Primaer- und Synonymsuche. Aus = es werden nur eigene Uploads "
        "ausgewertet."),
    "titel_abstract_screening": (
        "Titel-/Abstract-Screening",
        "Prueft vor der Volltextlesung, ob Intervention, Outcome und "
        "Kontrollbedingung genannt sind. Im Suchlauf fest im Kern."),
    "doppellektuere_extraktion": (
        "Doppellektuere Extraktion",
        "Das Modell liest jede Studie zweimal; nur ein passendes Paar wird "
        "poolbar. Aus = nur gedruckte 2x2-Zahlen."),
    "komparator_gate": (
        "Komparator-Gate (PICO)",
        "Ein Modellaufruf prueft je Zeile, ob der gedruckte Vergleich die "
        "Intervention gegen die Vergleichsbedingung stellt."),
    "r_metafor_abgleich": (
        "R-metafor-Gegenrechnung",
        "Rechnet den Pool mit R `metafor` nach und meldet die groesste "
        "Abweichung. Aus = keine Gegenrechnung."),
}
SCHRITT_KEYS = tuple(SCHRITTE)
SCHRITT_STANDARD = {key: True for key in SCHRITT_KEYS}

MODI = ("autonom", "hybrid", "review")
MODUS_TEXTE = {
    "autonom": "Laeuft bis zum Manuskript durch, ohne Pause.",
    "hybrid": "Pausiert nach Extraktion und Gate; Pooling erst nach "
              "menschlicher Freigabe.",
    "review": "Wie hybrid, aber als reine Pruefung gedacht (gleicher "
              "Core-Modus, Pause vor dem Pool).",
}

HRZ_BASE = "https://tudagpt2.hrz.tu-darmstadt.de/api"
HRZ_MODELLE = [
    "gwdg/qwen3.5-397b-a17b",
    "gwdg/meta-llama-3.1-8b-instruct",
    "gwdg/qwen3-235b-a22b",
]

MAX_UPLOAD_BYTES = 40 * 1024 * 1024
MAX_LOG_ZEILEN = 300


# ------------------------------------------------------------------ Hilfsmittel
def _jetzt() -> str:
    from ..models import now_iso

    return now_iso()


def slug(text: str, max_len: int = 48) -> str:
    """Dateisystemtauglicher, stabiler Projektname (Umlaute ausgeschrieben)."""
    folded = (text or "").strip().lower()
    for alt, neu in (("\u00e4", "ae"), ("\u00f6", "oe"), ("\u00fc", "ue"),
                     ("\u00df", "ss")):
        folded = folded.replace(alt, neu)
    name = "".join(c if (c.isalnum() and c.isascii()) else "-" for c in folded)
    while "--" in name:
        name = name.replace("--", "-")
    return name.strip("-")[:max_len].strip("-") or "projekt"


def _sicherer_dateiname(name: str) -> str:
    sauber = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or "studie").strip())
    return sauber[:80] or "studie"


def _ordner(basis: Optional[Path]) -> Path:
    return Path(basis) if basis else PROJEKTE_DIR


def projekt_pfad(slug_oder_pfad, basis=None) -> Path:
    """Projektordner zu Slug, Pfad oder Projekt-Dict (ohne Existenzpruefung)."""
    if isinstance(slug_oder_pfad, dict):
        return Path(str(slug_oder_pfad.get("pfad") or ""))
    roh = str(slug_oder_pfad or "").strip()
    kandidat = Path(roh)
    if kandidat.is_dir() and (kandidat / PROJEKT_DATEI).is_file():
        return kandidat
    return _ordner(basis) / kandidat.name


def _standard_projekt(name: str, beschreibung: str = "",
                      pfad: Optional[Path] = None) -> dict:
    jetzt = _jetzt()
    return {
        "schema": 1,
        "slug": pfad.name if pfad else slug(name),
        "name": name or "Projekt",
        "beschreibung": beschreibung or "",
        "angelegt": jetzt,
        "geaendert": jetzt,
        "pfad": str(pfad).replace("\\", "/") if pfad else "",
        "these": "",
        "pico": {"population": "", "intervention": "", "comparison": "",
                 "outcome": ""},
        "max_studien": 8,
        "modus": "hybrid",
        "schritte": dict(SCHRITT_STANDARD),
        "laeufe": [],
    }


def _normalisiere_projekt(daten: dict) -> dict:
    """Fehlende Felder ergaenzen, ohne vorhandene Werte zu ueberschreiben."""
    aus = _standard_projekt(daten.get("name") or "Projekt",
                            daten.get("beschreibung") or "")
    aus.update({k: v for k, v in (daten or {}).items() if v is not None})
    pico = dict(aus.get("pico") or {})
    for feld in ("population", "intervention", "comparison", "outcome"):
        pico.setdefault(feld, "")
    aus["pico"] = pico
    schritte = dict(SCHRITT_STANDARD)
    schritte.update({k: bool(v) for k, v in (aus.get("schritte") or {}).items()
                     if k in SCHRITT_KEYS})
    aus["schritte"] = schritte
    if aus.get("modus") not in MODI:
        aus["modus"] = "hybrid"
    try:
        aus["max_studien"] = max(1, min(50, int(aus.get("max_studien") or 8)))
    except (TypeError, ValueError):
        aus["max_studien"] = 8
    return aus


def speichere_projekt(projekt: dict) -> dict:
    """Schreibt `projekt.json` atomar (tmp + replace)."""
    ordner = Path(projekt.get("pfad") or "")
    if not str(ordner):
        raise ValueError("Projekt ohne Pfad")
    ordner.mkdir(parents=True, exist_ok=True)
    daten = _normalisiere_projekt(projekt)
    daten["pfad"] = str(ordner).replace("\\", "/")
    daten["geaendert"] = _jetzt()
    ziel = ordner / PROJEKT_DATEI
    tmp = ziel.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    os.replace(tmp, ziel)
    return daten


# ------------------------------------------------------------------ Projekte
def neues_projekt(name: str, beschreibung: str = "", basis=None,
                  these: str = "") -> dict:
    """Legt einen Projektordner mit den vier Unterordnern an."""
    if not str(name or "").strip():
        raise ValueError("Projektname fehlt")
    basis_ordner = _ordner(basis)
    basis_ordner.mkdir(parents=True, exist_ok=True)
    grund = slug(name)
    kennung, nummer = grund, 1
    while (basis_ordner / kennung).exists():
        nummer += 1
        kennung = "%s-%d" % (grund, nummer)
    ordner = basis_ordner / kennung
    for unter in UNTERORDNER:
        (ordner / unter).mkdir(parents=True, exist_ok=True)
    projekt = _standard_projekt(name.strip(), beschreibung.strip(), ordner)
    projekt["these"] = these or ""
    projekt["pfad"] = str(ordner).replace("\\", "/")
    return speichere_projekt(projekt)


def lade_projekt(slug_oder_pfad, basis=None) -> dict:
    """Laedt ein Projekt; ein unbekannter Slug ist ein Fehler, kein Leerwert."""
    if isinstance(slug_oder_pfad, dict):
        slug_oder_pfad = (slug_oder_pfad.get("pfad")
                          or slug_oder_pfad.get("slug") or "")
    ordner = projekt_pfad(slug_oder_pfad, basis)
    datei = ordner / PROJEKT_DATEI
    if not datei.is_file():
        raise FileNotFoundError("Kein Projekt in %s" % ordner)
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("projekt.json nicht lesbar: %r" % (exc,))
    if not isinstance(daten, dict):
        raise ValueError("projekt.json ist kein Objekt")
    daten.setdefault("pfad", str(ordner).replace("\\", "/"))
    aus = _normalisiere_projekt(daten)
    aus["pfad"] = str(ordner).replace("\\", "/")
    aus["slug"] = ordner.name
    return aus


def liste_projekte(basis=None) -> List[dict]:
    """Alle Projekte unter der Basis, zuletzt geaenderte zuerst."""
    aus: List[dict] = []
    basis_ordner = _ordner(basis)
    if not basis_ordner.is_dir():
        return aus
    for ordner in sorted(basis_ordner.iterdir()):
        if not (ordner / PROJEKT_DATEI).is_file():
            continue
        try:
            aus.append(lade_projekt(ordner, basis_ordner))
        except (FileNotFoundError, ValueError):
            continue
    return sorted(aus, key=lambda p: str(p.get("geaendert") or ""),
                  reverse=True)


def projekt_dateien(slug_oder_pfad, unterordner: str = "uploads",
                    basis=None) -> List[dict]:
    """Dateien eines Unterordners mit Groesse und Zeitpunkt."""
    ordner = Path(projekt_pfad(slug_oder_pfad, basis)) / unterordner
    if not ordner.is_dir():
        return []
    aus = []
    for datei in sorted(ordner.iterdir()):
        if not datei.is_file() or datei.name.startswith("."):
            continue
        try:
            stat = datei.stat()
        except OSError:
            continue
        aus.append({"name": datei.name, "bytes": stat.st_size,
                    "geaendert": time.strftime("%Y-%m-%dT%H:%M:%S",
                                               time.localtime(stat.st_mtime))})
    return aus


def _laeufe_info(pfad: Path, quelle: str) -> Optional[dict]:
    """Ein Lauf-Ordner als Info-Dict, oder None wenn es keiner ist."""
    pfad = Path(pfad)
    hat_db = (pfad / "lauf.db").is_file()
    hat_review = (pfad / "berichte" / "review.json").is_file()
    if not (hat_db or hat_review):
        return None
    status = ""
    zeilen = 0
    review_datei = pfad / "berichte" / "review.json"
    if review_datei.is_file():
        try:
            zustand = json.loads(review_datei.read_text(encoding="utf-8"))
            if isinstance(zustand, dict):
                status = str(zustand.get("status") or "")
                zeilen = len(zustand.get("zeilen") or [])
        except (OSError, ValueError):
            pass
    if not status and (pfad / "berichte" / "lauf_ergebnis.json").is_file():
        status = "complete"
    try:
        geaendert = time.strftime("%Y-%m-%dT%H:%M:%S",
                                  time.localtime((pfad / "lauf.db").stat().st_mtime))
    except OSError:
        geaendert = ""
    return {"name": pfad.name, "pfad": str(pfad).replace("\\", "/"),
            "quelle": quelle, "status": status or "unbekannt",
            "zeilen": zeilen, "geaendert": geaendert}


def entdeckte_laeufe(projekt=None, nachbau=None) -> List[dict]:
    """Vorhandene Lauf-Ordner: `data/meta_nachbau/` und die des Projekts."""
    aus: List[dict] = []
    basis = Path(nachbau) if nachbau else NACHBAU_DIR
    if basis.is_dir():
        for ordner in sorted(basis.iterdir()):
            if not ordner.is_dir():
                continue
            info = _laeufe_info(ordner, "meta_nachbau")
            if info:
                aus.append(info)
    if projekt:
        laeufe = Path(projekt.get("pfad") or "") / "laeufe"
        if laeufe.is_dir():
            for ordner in sorted(laeufe.iterdir(), reverse=True):
                info = _laeufe_info(ordner, "projekt")
                if info:
                    info["name"] = "%s/%s" % (projekt.get("slug"), ordner.name)
                    aus.append(info)
    return aus


def konfiguriere(slug_oder_pfad, *, these: Optional[str] = None,
                 pico: Optional[Dict[str, str]] = None,
                 max_studien: Optional[int] = None,
                 modus: Optional[str] = None,
                 schritte: Optional[Dict[str, bool]] = None,
                 basis=None) -> dict:
    """Speichert These, PICO, Modus und Schritt-Toggles."""
    projekt = lade_projekt(slug_oder_pfad, basis)
    if these is not None:
        projekt["these"] = str(these).strip()
    if pico is not None:
        neu = dict(projekt.get("pico") or {})
        for feld in ("population", "intervention", "comparison", "outcome"):
            if feld in pico:
                neu[feld] = str(pico.get(feld) or "").strip()
        projekt["pico"] = neu
    if max_studien is not None:
        try:
            projekt["max_studien"] = max(1, min(50, int(max_studien)))
        except (TypeError, ValueError):
            raise ValueError("max_studien ist keine Zahl")
    if modus is not None:
        if modus not in MODI:
            raise ValueError("unbekannter Betriebsmodus '%s'" % modus)
        projekt["modus"] = modus
    if schritte is not None:
        unbekannt = [k for k in schritte if k not in SCHRITT_KEYS]
        if unbekannt:
            raise ValueError("unbekannte Schritte: %s" % ", ".join(unbekannt))
        neu = dict(projekt.get("schritte") or SCHRITT_STANDARD)
        for schluessel, wert in schritte.items():
            neu[schluessel] = bool(wert)
        projekt["schritte"] = neu
    return speichere_projekt(projekt)


# ------------------------------------------------------------------- Uploads
def speichere_upload(slug_oder_pfad, dateiname: str, daten: bytes,
                     basis=None) -> dict:
    """Eine Studie in `uploads/` ablegen (Endung und Groesse geprueft)."""
    from .review_upload import ERLAUBTE_ENDUNGEN

    name = _sicherer_dateiname(dateiname)
    if not name.lower().endswith(ERLAUBTE_ENDUNGEN):
        raise ValueError("nicht unterstuetzt: %s (erlaubt: %s)"
                         % (dateiname, ", ".join(ERLAUBTE_ENDUNGEN)))
    if not daten:
        raise ValueError("Datei ist leer")
    if len(daten) > MAX_UPLOAD_BYTES:
        raise ValueError("Datei ist groesser als 40 MB")
    ordner = Path(projekt_pfad(slug_oder_pfad, basis)) / "uploads"
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / name
    nummer = 1
    while ziel.exists():
        nummer += 1
        ziel = ordner / ("%s-%d%s" % (Path(name).stem, nummer,
                                      Path(name).suffix))
    ziel.write_bytes(daten)
    return {"name": ziel.name, "bytes": len(daten),
            "pfad": str(ziel).replace("\\", "/")}


def importiere_uploads(slug_oder_pfad, basis=None) -> dict:
    """Uploads in den Volltext-Bestand (`volltexte/`) einspeisen.

    Jede Datei wird ueber `review_upload.text_aus_datei` gelesen (PDF, JATS-XML,
    Markdown, Text). Der Text landet als `<name>.txt`; ein Scan ohne Textlayer
    wird mit Grund abgelehnt, nie als leerer Volltext abgelegt.
    """
    from .review_upload import text_aus_datei

    projekt = lade_projekt(slug_oder_pfad, basis)
    ordner = Path(projekt["pfad"])
    uploads = ordner / "uploads"
    volltexte = ordner / "volltexte"
    volltexte.mkdir(parents=True, exist_ok=True)
    bericht: Dict[str, List[dict]] = {"uebernommen": [], "unveraendert": [],
                                      "fehler": []}
    if not uploads.is_dir():
        return bericht
    for datei in sorted(uploads.iterdir()):
        if not datei.is_file() or datei.name.startswith("."):
            continue
        ziel = volltexte / (datei.stem + ".txt")
        try:
            if ziel.is_file() and ziel.stat().st_mtime >= datei.stat().st_mtime:
                bericht["unveraendert"].append({"datei": datei.name,
                                                "text": ziel.name})
                continue
            text, art, fehler = text_aus_datei(datei.name, datei.read_bytes())
        except OSError as exc:
            bericht["fehler"].append({"datei": datei.name,
                                      "grund": "Datei nicht lesbar: %r" % (exc,)})
            continue
        if fehler:
            bericht["fehler"].append({"datei": datei.name, "grund": fehler})
            continue
        ziel.write_text(text, encoding="utf-8")
        bericht["uebernommen"].append({"datei": datei.name, "text": ziel.name,
                                       "art": art, "zeichen": len(text)})
    return bericht


# ------------------------------------------------------------ Zugangsdaten
def standard_einstellungen() -> dict:
    return {
        "aktiv": "hrz",
        "hrz": {"name": "HRZ / GWDG", "base_url": HRZ_BASE, "api_key": "",
                "modell": HRZ_MODELLE[0]},
        "eigene": {"name": "Eigene API", "base_url": "", "api_key": "",
                   "modell": "", "modell_extraktion": "",
                   "modell_komparator": ""},
    }


def maskiere(wert: str) -> str:
    """Ein Schluessel bleibt erkennbar, aber unbrauchbar: `sk-…a1b2`."""
    text = str(wert or "")
    if not text:
        return ""
    if len(text) <= 8:
        return "\u2022" * len(text)
    return "%s\u2026%s" % (text[:3], text[-4:])


def _lese_json(pfad: Path) -> dict:
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError):
        return {}


def lade_secrets(pfad=None) -> dict:
    """Lokale Zugangsdaten; fehlende Felder kommen aus den Standardwerten."""
    ziel = Path(pfad) if pfad else SECRETS_DATEI
    aus = standard_einstellungen()
    daten = _lese_json(ziel)
    if daten.get("aktiv") in ("hrz", "eigene"):
        aus["aktiv"] = daten["aktiv"]
    for schluessel in ("hrz", "eigene"):
        eintrag = daten.get(schluessel)
        if isinstance(eintrag, dict):
            for feld, wert in eintrag.items():
                if feld in aus[schluessel] and wert is not None:
                    aus[schluessel][feld] = str(wert)
    return aus


def speichere_secrets(daten: dict, pfad=None) -> dict:
    """Schreibt die Zugangsdaten lokal; ein maskierter Wert bleibt erhalten."""
    ziel = Path(pfad) if pfad else SECRETS_DATEI
    ziel.parent.mkdir(parents=True, exist_ok=True)
    alt = lade_secrets(ziel)
    neu = {**alt}
    if isinstance(daten, dict):
        if daten.get("aktiv") in ("hrz", "eigene"):
            neu["aktiv"] = daten["aktiv"]
        for schluessel in ("hrz", "eigene"):
            eintrag = daten.get(schluessel)
            if not isinstance(eintrag, dict):
                continue
            werte = dict(alt.get(schluessel) or {})
            for feld, wert in eintrag.items():
                if feld not in werte or wert is None:
                    continue
                text = str(wert)
                if feld == "api_key":
                    # Leer oder maskiert heisst: vorhandenen Schluessel behalten.
                    if not text.strip() or "\u2026" in text or "\u2022" in text:
                        continue
                    werte[feld] = text.strip()
                    continue
                werte[feld] = text.strip()
            neu[schluessel] = werte
    ziel.write_text(json.dumps(neu, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    try:
        os.chmod(ziel, 0o600)
    except OSError:
        pass                    # Windows kennt kein POSIX-Recht
    return neu


def _key_aus_env(provider: str) -> str:
    if provider == "hrz":
        return str(os.environ.get("TUDAGPT_API_KEY") or "")
    return ""


def aktiver_provider(pfad=None, schluessel: Optional[str] = None) -> dict:
    """Der gewaehlte Provider mit echtem Schluessel (nur fuer Aufrufe)."""
    daten = lade_secrets(pfad)
    name = schluessel or daten.get("aktiv") or "hrz"
    if name not in ("hrz", "eigene"):
        name = "hrz"
    eintrag = dict(daten.get(name) or {})
    api_key = str(eintrag.get("api_key") or "") or _key_aus_env(name)
    return {
        "schluessel": name,
        "name": eintrag.get("name") or ("HRZ / GWDG" if name == "hrz"
                                        else "Eigene API"),
        "base_url": str(eintrag.get("base_url") or "").rstrip("/"),
        "api_key": api_key,
        "modell": str(eintrag.get("modell") or ""),
        "modell_extraktion": str(eintrag.get("modell_extraktion") or ""),
        "modell_komparator": str(eintrag.get("modell_komparator") or ""),
    }


def oeffentliche_einstellungen(pfad=None) -> dict:
    """Einstellungen fuer die Oberflaeche - ohne echte Schluessel."""
    ziel = Path(pfad) if pfad else SECRETS_DATEI
    daten = lade_secrets(ziel)
    aus = {"aktiv": daten.get("aktiv") or "hrz",
           "secrets_datei": str(ziel), "modelle_fallback": list(HRZ_MODELLE),
           "env_key_hrz": bool(_key_aus_env("hrz"))}
    for schluessel in ("hrz", "eigene"):
        eintrag = dict(daten.get(schluessel) or {})
        echt = str(eintrag.get("api_key") or "")
        aus[schluessel] = {
            "name": eintrag.get("name") or "",
            "base_url": eintrag.get("base_url") or "",
            "api_key": maskiere(echt),
            "key_gesetzt": bool(echt or _key_aus_env(schluessel)),
            "modell": eintrag.get("modell") or "",
            "modell_extraktion": eintrag.get("modell_extraktion") or "",
            "modell_komparator": eintrag.get("modell_komparator") or "",
        }
    return aus


def setze_einstellungen(daten: dict, pfad=None) -> dict:
    """Speichert Einstellungen und gibt die maskierte Sicht zurueck."""
    speichere_secrets(daten or {}, pfad)
    return oeffentliche_einstellungen(pfad)


def modell_fuer(rolle: str = "extraktion", provider=None) -> str:
    """Modellname je Rolle; ohne eigene Angabe gilt das allgemeine Modell."""
    p = provider or aktiver_provider()
    if rolle in ("extraktion", "komparator"):
        eigen = str(p.get("modell_%s" % rolle) or "")
        if eigen:
            return eigen
        if p.get("schluessel") == "eigene":
            return str(p.get("modell") or "")
    return str(p.get("modell") or "")


def _http_json(url: str, key: str = "", payload: Optional[dict] = None,
               timeout: int = 30) -> Tuple[int, dict]:
    kopf = {"Content-Type": "application/json", "Accept": "application/json"}
    if key:
        kopf["Authorization"] = "Bearer %s" % key
    daten = json.dumps(payload).encode("utf-8") if payload is not None else None
    anfrage = urllib.request.Request(url, data=daten, headers=kopf,
                                     method="POST" if daten else "GET")
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            roh = antwort.read().decode("utf-8", "replace")
            try:
                return int(antwort.status), json.loads(roh or "{}")
            except ValueError:
                return int(antwort.status), {"roh": roh[:400]}
    except urllib.error.HTTPError as exc:
        roh = exc.read().decode("utf-8", "replace") if hasattr(exc, "read") else ""
        return int(exc.code), {"fehler": roh[:400]}
    except Exception as exc:            # Netzfehler: sichtbar, nie still
        return 0, {"fehler": repr(exc)}


def liste_modelle(provider=None, pfad=None, timeout: int = 20) -> dict:
    """Verfuegbare Modelle ueber `/models`; ohne Antwort die Fallback-Liste."""
    p = provider or aktiver_provider(pfad)
    base = str(p.get("base_url") or "").rstrip("/")
    if not base:
        return {"modelle": list(HRZ_MODELLE), "quelle": "fallback",
                "hinweis": "keine Base-URL gesetzt",
                "modelle_fallback": list(HRZ_MODELLE)}
    status, daten = _http_json(base + "/models", p.get("api_key") or "",
                               timeout=timeout)
    gefunden: List[str] = []
    for eintrag in (daten.get("data") or []) if isinstance(daten, dict) else []:
        if isinstance(eintrag, dict):
            kennung = eintrag.get("id") or eintrag.get("name")
            if kennung:
                gefunden.append(str(kennung))
    if status == 200 and gefunden:
        return {"modelle": sorted(set(gefunden)), "quelle": "api",
                "hinweis": "", "modelle_fallback": list(HRZ_MODELLE)}
    return {"modelle": list(HRZ_MODELLE), "quelle": "fallback",
            "hinweis": str((daten or {}).get("fehler")
                           or "HTTP %s" % status),
            "modelle_fallback": list(HRZ_MODELLE)}


def teste_verbindung(provider=None, pfad=None, timeout: int = 30) -> dict:
    """Minimaler Chat-Aufruf: belegt Provider, Modellname und Latenz."""
    p = provider or aktiver_provider(pfad)
    base = str(p.get("base_url") or "").rstrip("/")
    modell = str(p.get("modell") or "") or modell_fuer("extraktion", p)
    if not base:
        return {"ok": False, "fehler": "Keine Base-URL gesetzt.",
                "provider": p.get("name") or ""}
    if not p.get("api_key"):
        return {"ok": False, "fehler": "Kein API-Schluessel gesetzt.",
                "provider": p.get("name") or ""}
    if not modell:
        return {"ok": False, "fehler": "Kein Modellname gesetzt.",
                "provider": p.get("name") or ""}
    beginn = time.monotonic()
    status, daten = _http_json(
        base + "/chat/completions", p["api_key"],
        {"model": modell, "messages": [{"role": "user", "content": "ping"}],
         "max_tokens": 8, "temperature": 0}, timeout=timeout)
    latenz = int(round((time.monotonic() - beginn) * 1000))
    if status != 200:
        return {"ok": False, "provider": p.get("name") or "",
                "modell": modell, "latenz_ms": latenz,
                "fehler": str((daten or {}).get("fehler")
                              or "HTTP %s" % status)[:300]}
    antwort_modell = str((daten or {}).get("model") or modell)
    return {"ok": True, "provider": p.get("name") or "",
            "modell": antwort_modell, "angefragtes_modell": modell,
            "latenz_ms": latenz, "fehler": ""}


# -------------------------------------------------------------------- Modell
def wende_provider_an(provider=None, modell: Optional[str] = None,
                      pfad=None) -> dict:
    """Setzt den Config-Singleton des Kerns auf den gewaehlten Provider.

    Der Kern (`llm/engine.py`) liest Backend, Basis-URL, Schluessel und Modell
    aus `config.get_config()`. Es gibt keine zweite Konfigurationsquelle - der
    Studio-Lauf setzt die Werte hier, statt sie zu duplizieren. Der Schluessel
    wird nie zurueckgegeben.
    """
    from .. import config as config_mod

    p = provider or aktiver_provider(pfad)
    cfg = config_mod.get_config()
    if p.get("base_url"):
        cfg.llm_backend = "tudagpt"
        cfg.tudagpt_api_base = str(p["base_url"]).rstrip("/")
        cfg.tudagpt_api_key = str(p.get("api_key") or "")
        cfg.tudagpt_model = str(modell or p.get("modell") or "")
    return {"backend": getattr(cfg, "llm_backend", ""),
            "base_url": getattr(cfg, "tudagpt_api_base", ""),
            "modell": getattr(cfg, "tudagpt_model", "")}


def _llm_fuer(provider: dict, rolle: str = "extraktion"):
    """Ein LLMEngine mit Provider und Modell der Rolle (oder None)."""
    from ..llm.engine import LLMEngine

    modell = modell_fuer(rolle, provider)
    if not modell:
        raise RuntimeError("kein Modellname fuer %s gesetzt" % rolle)
    wende_provider_an(provider, modell=modell)
    return LLMEngine()


def freier_port(host: str = "127.0.0.1") -> int:
    """Ein freier lokaler Port fuer die Review-Workbench."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


# -------------------------------------------------------------------- Laeufe
_LAEUFE: Dict[str, dict] = {}
_LOCK = threading.RLock()


def _leerer_status(projekt: dict) -> dict:
    return {"slug": projekt.get("slug") or "", "lauf_id": "",
            "lauf_verzeichnis": "", "zustand": "leerlauf", "schritt": "",
            "studien": 0, "review_url": "", "gestartet": "", "beendet": "",
            "ergebnis": {}, "fehler": "", "logs": [], "modus": "",
            "konfiguration": {}, "uploads": [],
            "schritte": dict(projekt.get("schritte") or SCHRITT_STANDARD)}


def lauf_status(slug_oder_pfad, basis=None) -> dict:
    """Live-Status des Projekt-Laufs (auch ohne Thread: aus der Platte)."""
    projekt = lade_projekt(slug_oder_pfad, basis)
    kennung = str(projekt.get("slug") or "")
    with _LOCK:
        eintrag = _LAEUFE.get(kennung)
        if eintrag is not None:
            status = dict(eintrag["status"])
            status["logs"] = list(status.get("logs") or [])
            status["laeuft"] = bool(eintrag["thread"].is_alive())
            return status
    # Kein Thread in diesem Prozess: den letzten Lauf von der Platte lesen.
    status = _leerer_status(projekt)
    laeufe = Path(projekt.get("pfad") or "") / "laeufe"
    if laeufe.is_dir():
        ordner = sorted([p for p in laeufe.iterdir() if p.is_dir()],
                        reverse=True)
        if ordner:
            gesichert = _lese_json(ordner[0] / "berichte" / "studio_status.json")
            if gesichert:
                status.update({k: v for k, v in gesichert.items()
                               if k in status})
    status["laeuft"] = False
    return status


def _log(status: dict, text: str) -> None:
    zeile = "%s %s" % (time.strftime("%H:%M:%S"), str(text))
    with _LOCK:
        logs = status.setdefault("logs", [])
        logs.append(zeile)
        if len(logs) > MAX_LOG_ZEILEN:
            del logs[:len(logs) - MAX_LOG_ZEILEN]
    try:
        print(zeile)
    except Exception:
        pass


def _sichere_status(projekt: dict, lauf_dir: Path, status: dict) -> None:
    """Status als Datei ablegen und den Lauf im Projekt vermerken."""
    try:
        ziel = Path(lauf_dir) / "berichte"
        ziel.mkdir(parents=True, exist_ok=True)
        daten = {k: v for k, v in status.items() if k != "logs"}
        daten["logs"] = list(status.get("logs") or [])[-40:]
        (ziel / "studio_status.json").write_text(
            json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        return
    try:
        frisch = lade_projekt(projekt.get("pfad") or projekt.get("slug"))
        eintraege = [e for e in frisch.get("laeufe") or []
                     if str(e.get("lauf_id")) != str(status.get("lauf_id"))]
        eintraege.append({
            "lauf_id": status.get("lauf_id"),
            "verzeichnis": str(lauf_dir).replace("\\", "/"),
            "zustand": status.get("zustand"), "modus": status.get("modus"),
            "gestartet": status.get("gestartet"),
            "beendet": status.get("beendet"),
            "studien": status.get("studien"),
            "gepoolt": (status.get("ergebnis") or {}).get("gepoolt"),
        })
        frisch["laeufe"] = eintraege[-20:]
        speichere_projekt(frisch)
    except (OSError, ValueError, FileNotFoundError):
        return


def starte_lauf(slug_oder_pfad, basis=None) -> dict:
    """Startet einen Lauf im Hintergrund-Thread (ein Lauf je Projekt)."""
    projekt = lade_projekt(slug_oder_pfad, basis)
    kennung = str(projekt.get("slug") or "")
    with _LOCK:
        eintrag = _LAEUFE.get(kennung)
        if eintrag is not None and eintrag["thread"].is_alive():
            raise RuntimeError("Es laeuft bereits ein Lauf fuer '%s'" % kennung)
        lauf_id = time.strftime("%Y%m%d_%H%M%S")
        lauf_dir = Path(projekt["pfad"]) / "laeufe" / lauf_id
        (lauf_dir / "berichte").mkdir(parents=True, exist_ok=True)
        (lauf_dir / "fulltext").mkdir(parents=True, exist_ok=True)
        status = _leerer_status(projekt)
        status.update({
            "slug": kennung, "lauf_id": lauf_id,
            "lauf_verzeichnis": str(lauf_dir).replace("\\", "/"),
            "zustand": "laeuft", "schritt": "Vorbereitung",
            "gestartet": _jetzt(), "modus": projekt.get("modus"),
            "schritte": dict(projekt.get("schritte") or SCHRITT_STANDARD),
            "uploads": [d["name"] for d in projekt_dateien(projekt, "uploads")],
        })
        thread = threading.Thread(target=_lauf_thread,
                                  args=(projekt, lauf_dir, status),
                                  name="studio-%s" % kennung, daemon=True)
        _LAEUFE[kennung] = {"thread": thread, "status": status}
        thread.start()
    return dict(status)


def _lauf_thread(projekt: dict, lauf_dir: Path, status: dict) -> None:
    _log(status, "Lauf %s gestartet (Modus %s)"
         % (status.get("lauf_id"), projekt.get("modus")))
    try:
        importiere = importiere_uploads(projekt)
        for fehler in importiere.get("fehler") or []:
            _log(status, "Upload %s: %s" % (fehler.get("datei"),
                                            fehler.get("grund")))
        if projekt["schritte"].get("autonome_suche", True):
            ergebnis = _such_lauf(projekt, lauf_dir, status)
        else:
            ergebnis = _upload_lauf(projekt, lauf_dir, status)
        status["ergebnis"] = ergebnis or {}
        status["studien"] = int((ergebnis or {}).get("studien_gelesen")
                                or (ergebnis or {}).get("eingeschlossen") or 0)
        status["schritt"] = "abgeschlossen"
        status["zustand"] = ("abgebrochen"
                             if (ergebnis or {}).get("status") == "aborted"
                             else "fertig")
        _log(status, "Lauf beendet: %s" % status["zustand"])
    except Exception as exc:            # jeder Fehler steht im Protokoll
        status["fehler"] = repr(exc)
        status["zustand"] = "fehler"
        _log(status, "Fehler: %r" % (exc,))
    finally:
        status["beendet"] = _jetzt()
        _sichere_status(projekt, lauf_dir, status)


def _konfiguriere(projekt: dict, status: dict) -> dict:
    """Provider anwenden und im Status sichtbar machen (ohne Schluessel)."""
    provider = aktiver_provider()
    info = wende_provider_an(provider)
    status["konfiguration"] = {
        "provider": provider.get("schluessel"),
        "name": provider.get("name"),
        "backend": info.get("backend"),
        "base_url": info.get("base_url"),
        "modell": info.get("modell"),
    }
    _log(status, "Modell: %s (%s)" % (info.get("modell") or "-",
                                      info.get("backend") or "-"))
    return provider


def _such_lauf(projekt: dict, lauf_dir: Path, status: dict) -> dict:
    """Der volle Kern-Lauf mit Europe-PMC-Suche."""
    from .orchestrator import run_autonomous_meta_analysis

    schritte = projekt["schritte"]
    provider = _konfiguriere(projekt, status)
    mit_modell = bool(schritte.get("doppellektuere_extraktion")
                      or schritte.get("komparator_gate"))
    llm = _llm_fuer(provider, "extraktion") if mit_modell else None
    modus = "autonom" if projekt.get("modus") == "autonom" else "hybrid"
    port = freier_port()
    status["review_url"] = ""

    def log(text: str) -> None:
        _log(status, text)
        zeile = str(text)
        if "Pruefung unter" in zeile or "Prüfung unter" in zeile:
            status["zustand"] = "wartet"
            status["review_url"] = "http://127.0.0.1:%d/" % port
            status["schritt"] = "Review"
        elif "Hybrid: Zwischenstand" in zeile:
            status["schritt"] = "Review vorbereitet"

    status["schritt"] = "Suche und Screening"
    _log(status, "Suchlauf: Europe PMC, hoechstens %d Studien"
         % int(projekt.get("max_studien") or 8))
    ergebnis = asyncio.run(run_autonomous_meta_analysis(
        projekt.get("these") or "", dict(projekt.get("pico") or {}),
        lauf_dir, max_studien=int(projekt.get("max_studien") or 8),
        mit_modell=mit_modell,
        mit_r=bool(schritte.get("r_metafor_abgleich")), modus=modus,
        review_port=port, llm=llm, log=log))
    if modus == "hybrid":
        status["review_url"] = "http://127.0.0.1:%d/" % port
    return ergebnis


def _upload_lauf(projekt: dict, lauf_dir: Path, status: dict) -> dict:
    """Lauf ohne Netzsche: nur die Volltexte aus `uploads/`."""
    return asyncio.run(_upload_lauf_async(projekt, lauf_dir, status))


def _titel_aus_text(text: str, dateiname: str) -> str:
    for zeile in (text or "").split("\n")[:40]:
        roh = zeile.strip().lstrip("#").strip()
        if len(roh) >= 12 and not re.fullmatch(r"[\d\s.,;:|\-]+", roh):
            return roh[:180]
    return _sicherer_dateiname(dateiname)


def _deterministische_zeile(text: str, begriffe: dict, pico: dict):
    """Genau eine gedruckte 2x2-Zeile fuer das Outcome, oder (None, Grund)."""
    from . import reviewer
    from .review_upload import _stunden_from_pico

    kandidaten = reviewer._kandidaten_2x2(text, begriffe) if text else []
    if not kandidaten:
        return None, "keine Tabellenzeile mit zwei Ereigniszellen und "\
                     "aufloesbaren Armnamen"
    ziel = _stunden_from_pico(str((pico or {}).get("outcome") or ""))
    if ziel is not None:
        passend = [k for k in kandidaten if k.get("fenster") == ziel]
        if not passend:
            passend = [k for k in kandidaten if k.get("fenster") is None]
    else:
        passend = [k for k in kandidaten if k.get("fenster") is None]
    if len(passend) != 1:
        return None, ("%d Tabellenzeilen fuer das Outcome - Zuordnung nicht "
                      "eindeutig" % len(passend))
    return passend[0], ""


async def _lese_uploads_zu_db(projekt: dict, lauf_dir: Path, db, topic: str,
                              pico: dict, begriffe: dict, schritte: dict,
                              llm, status: dict) -> Tuple[dict, List[dict]]:
    """Uploads als Studien, Volltexte und Zielzeilen in die Lauf-DB.

    Erst deterministisch (gedruckte 2x2-Zeile), dann - wenn eingeschaltet -
    die Doppellektuere mit Modell. Ohne eindeutige Zeile bleibt die Studie
    draussen und der Grund steht im Protokoll.
    """
    from ..models import StudyEffect, now_iso
    from . import review_upload
    from .orchestrator import _KONTROLLE, LESE_BUDGET
    from .reading import ergebnisfenster, outcome_muster
    from .studies import (link_publication_to_study, register_publication,
                          register_study)

    quellen: Dict[str, str] = {}
    uebersprungen: List[dict] = []
    upload_ordner = Path(projekt["pfad"]) / "uploads"
    dateien = sorted(p for p in upload_ordner.glob("*")
                     if p.is_file() and not p.name.startswith(".")) \
        if upload_ordner.is_dir() else []
    if not dateien:
        _log(status, "Keine Uploads: der Lauf hat keine Studien.")
        return quellen, uebersprungen
    _log(status, "Volltexte aus Uploads: %d Datei(en)" % len(dateien))
    outcome_muster_ = outcome_muster(begriffe.get("outcome") or [])
    interventions_muster = outcome_muster(begriffe.get("intervention") or [])
    for datei in dateien:
        try:
            text, art, fehler = review_upload.text_aus_datei(
                datei.name, datei.read_bytes())
        except OSError as exc:
            uebersprungen.append({"datei": datei.name,
                                  "grund": "Datei nicht lesbar: %r" % (exc,)})
            continue
        if fehler:
            uebersprungen.append({"datei": datei.name, "grund": fehler})
            _log(status, "%s: %s" % (datei.name, fehler))
            continue
        if schritte.get("titel_abstract_screening"):
            prueftext = text[:20000]
            grund = ""
            if outcome_muster_ is not None and not outcome_muster_.search(prueftext):
                grund = "Outcome im Text nicht genannt"
            elif (interventions_muster is not None
                  and not interventions_muster.search(prueftext)):
                grund = "Intervention im Text nicht genannt"
            elif not _KONTROLLE.search(prueftext):
                grund = "keine Kontrollbedingung im Text genannt"
            if grund:
                uebersprungen.append({"datei": datei.name,
                                      "grund": "Screening: " + grund})
                _log(status, "%s: %s" % (datei.name, grund))
                continue
        quelle_id = "upload:%s" % datei.name
        gespeichert = db.save_source_text(quelle_id, text, kind=art or "text",
                                          origin_url="", sections=[]) or {}
        text_id = str(gespeichert.get("id") or "")
        titel = _titel_aus_text(text, datei.name)
        studien_id = "STUDY-UPLOAD-%s" % _sicherer_dateiname(datei.stem).upper()
        try:
            register_study(db, studien_id, design="randomized controlled trial")
            register_publication(db, "PUB-%s" % studien_id, title=titel,
                                 year=0, source_id=quelle_id)
            link_publication_to_study(db, "PUB-%s" % studien_id, studien_id,
                                      "Upload %s ist die einzige Publikation "
                                      "dieser Studie" % datei.name)
        except Exception as exc:        # Register sind Komfort, kein Gate
            _log(status, "Studienregister: %r" % (exc,))
        # Vergleichspruefung des Kerns liest Titel/Abstract der Quelle.
        quellen[quelle_id] = (titel + " " + " ".join(text.split()))[:4000]
        zeile, grund = _deterministische_zeile(text, begriffe, pico)
        if zeile is not None:
            effekt = StudyEffect(
                id="upload-%s" % _sicherer_dateiname(datei.stem),
                source_id=quelle_id, study_id=studien_id,
                outcome=str((pico or {}).get("outcome") or ""),
                comparison=str((pico or {}).get("comparison") or ""),
                effect_type="or", n=int(zeile["n1"]) + int(zeile["n2"]),
                n_treatment=int(zeile["n1"]), n_control=int(zeile["n2"]),
                events=int(zeile["e1"]), events_control=int(zeile["e2"]),
                raw_value="%d/%d vs. %d/%d" % (zeile["e1"], zeile["n1"],
                                               zeile["e2"], zeile["n2"]),
                raw_unit="events_per_arm",
                transformation="gedruckte 2x2-Zeile (Upload, deterministisch)",
                design="randomized controlled trial",
                quote=str(zeile["quote"]), quote_start=int(zeile["start"]),
                quote_end=int(zeile["start"]) + len(str(zeile["quote"])),
                source_text_id=text_id, section=str(zeile.get("kopf") or ""),
                extractor="studio-upload/1", extraction_kind="upload_2x2",
                confidence="exact", created_at=now_iso())
            db.save_study_effect(effekt.to_dict())
            _log(status, "%s: 2x2 gelesen %d/%d vs %d/%d"
                 % (datei.name, zeile["e1"], zeile["n1"], zeile["e2"],
                    zeile["n2"]))
        else:
            uebersprungen.append({"datei": datei.name, "grund": grund})
            _log(status, "%s: keine Zeile - %s" % (datei.name, grund))
        if llm is not None:
            try:
                from ..research.fulltext import split_sections

                abschnitte = split_sections(text)
            except Exception:
                abschnitte = []
            fenster = ergebnisfenster(text, abschnitte)
            lese = (fenster.get("text") or text)[:LESE_BUDGET]
            try:
                from .orchestrator import _extractor_klasse

                leser = _extractor_klasse()(llm, db, double_pass=True)
                await leser.extract(quelle_id, lese, topic=topic,
                                    sections=abschnitte,
                                    source_text_id=text_id)
                _log(status, "%s: Doppellektuere gelesen" % datei.name)
            except Exception as exc:
                _log(status, "%s: Doppellektuere fehlgeschlagen: %r"
                     % (datei.name, exc))
    return quellen, uebersprungen


async def _upload_lauf_async(projekt: dict, lauf_dir: Path,
                             status: dict) -> dict:
    """Upload-Lauf: deterministisch lesen, optional Modell, dann Review/Pool."""
    from ..database import Database
    from . import review, review_ui
    from .literature import pico_begriffe
    from .orchestrator import (_nach_freigabe, _quarantaene, _review_zustand,
                               finalisiere, pruefe_zeilen)
    from .studies import ensure_study_schema

    schritte = projekt["schritte"]
    mit_r = bool(schritte.get("r_metafor_abgleich"))
    provider = _konfiguriere(projekt, status)
    llm_lesen = (_llm_fuer(provider, "extraktion")
                 if schritte.get("doppellektuere_extraktion") else None)
    llm_gate = (_llm_fuer(provider, "komparator")
                if schritte.get("komparator_gate") else None)
    db = Database(str(Path(lauf_dir) / "lauf.db"))
    ensure_study_schema(db)
    topic = projekt.get("these") or "(ohne Forschungsfrage)"
    pico = dict(projekt.get("pico") or {})
    begriffe = pico_begriffe(pico)
    review.init(db)
    review.setze_status(db, topic, review.STATUS_LAEUFT,
                        "Upload-Lauf ohne Netzsche")
    status["schritt"] = "Volltexte lesen"
    _log(status, "Upload-Lauf: keine Suche, nur eigene Volltexte")

    quellen, uebersprungen = await _lese_uploads_zu_db(
        projekt, Path(lauf_dir), db, topic, pico, begriffe, schritte,
        llm_lesen, status)
    status["schritt"] = "Gate und Validierung"
    vorpruefung = await pruefe_zeilen(db, topic, begriffe, quellen,
                                     llm=llm_gate, pico=pico,
                                     log=lambda t: _log(status, t))
    quarantaene = _quarantaene(db)
    gemeinsam = {
        "topic": topic, "forschungsfrage": projekt.get("these") or "",
        "pico": pico, "query": "",
        "suchstring": {"query": "", "quelle": "keine Suche (nur Uploads)"},
        "suchergebnis": {}, "geprueft": [], "gewaehlt": [], "geeignet": [],
        "kandidaten": [], "begriffe": begriffe, "quellen": quellen,
        "stats": {}, "retries": [],
        "protokoll": "Upload-Lauf: keine Netzsche, nur eigene Volltexte.",
        "quarantaene": quarantaene,
    }
    berichte = Path(lauf_dir) / "berichte"
    gelesen = len({str(r.get("source_id") or "")
                   for r in db.get_study_effects() or []})

    if projekt.get("modus") == "autonom":
        status["schritt"] = "Pooling und Manuskript"
        ergebnis = await finalisiere(
            db, Path(lauf_dir), berichte, llm_lesen, mit_r,
            vorpruefung=vorpruefung, modus="autonom", entscheidungen=None,
            log=lambda t: _log(status, t), **gemeinsam)
        ergebnis["uebersprungen"] = uebersprungen
        ergebnis["studien_gelesen"] = gelesen
        return ergebnis

    zustand = _review_zustand(db, Path(lauf_dir), topic,
                              projekt.get("these") or "", pico, {}, [], [],
                              quellen, begriffe, vorpruefung, quarantaene)
    review.schreibe_review(Path(lauf_dir), zustand)
    review.setze_status(db, topic, review.STATUS_WARTET,
                        "%d Zeilen zur Pruefung" % len(zustand["zeilen"]))
    port = freier_port()
    status.update({"zustand": "wartet", "schritt": "Review",
                   "review_url": "http://127.0.0.1:%d/" % port})
    _log(status, "Review-Workbench: %s" % status["review_url"])

    loop = asyncio.get_running_loop()
    box: Dict[str, dict] = {}

    def bei_freigabe() -> dict:
        zukunft = asyncio.run_coroutine_threadsafe(
            _nach_freigabe(
                db, Path(lauf_dir), berichte, llm_lesen, mit_r, topic,
                projekt.get("these") or "", pico, "",
                gemeinsam["suchstring"], {}, [], [], [], [], begriffe,
                quellen, {}, [], gemeinsam["protokoll"], quarantaene,
                vorpruefung, lambda t: _log(status, t)), loop)
        ergebnis = zukunft.result(timeout=3600)
        box["ergebnis"] = ergebnis
        return {"status": review.STATUS_FERTIG,
                "gepoolt": ergebnis.get("gepoolt"), "g": ergebnis.get("g"),
                "blocker": ergebnis.get("blocker"),
                "manuskript": (ergebnis.get("dateien") or {}).get("manuskript")}

    info = review_ui.starte(Path(lauf_dir), bei_freigabe, lauf=topic,
                            db_pfad=str(Path(lauf_dir) / "lauf.db"),
                            host="127.0.0.1", port=port, blockierend=False,
                            log=lambda t: _log(status, t))
    status["review_url"] = info.get("url") or status["review_url"]
    await loop.run_in_executor(None, info["thread"].join)
    review_ui.stoppe(info.get("server"))
    ergebnis = box.get("ergebnis")
    status["review_url"] = ""
    if not ergebnis:
        review.setze_status(db, topic, review.STATUS_ABGEBROCHEN,
                            "ohne Freigabe beendet")
        zusammenfassung = {
            "verzeichnis": str(lauf_dir).replace("\\", "/"),
            "modus": "hybrid", "status": review.STATUS_ABGEBROCHEN,
            "hinweis": "Pruefung abgebrochen, kein Pooling, kein Manuskript",
            "uebersprungen": uebersprungen,
            "studien_gelesen": gelesen,
        }
        (berichte / "lauf_ergebnis.json").write_text(
            json.dumps(zusammenfassung, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return zusammenfassung
    ergebnis["uebersprungen"] = uebersprungen
    ergebnis["studien_gelesen"] = gelesen
    return ergebnis


def projekt_berichte(slug_oder_pfad, basis=None) -> List[dict]:
    """Berichte und Manuskripte des letzten Laufs (fuer die Ansicht)."""
    projekt = lade_projekt(slug_oder_pfad, basis)
    ordner = Path(projekt.get("pfad") or "") / "laeufe"
    if not ordner.is_dir():
        return []
    aus: List[dict] = []
    for lauf in sorted([p for p in ordner.iterdir() if p.is_dir()],
                       reverse=True)[:1]:
        for datei in sorted((lauf / "berichte").glob("*")):
            if not datei.is_file() or datei.name.startswith("."):
                continue
            aus.append({"lauf_id": lauf.name,
                        "name": datei.name,
                        "pfad": str(datei.relative_to(Path(projekt["pfad"])))
                        .replace("\\", "/"),
                        "bytes": datei.stat().st_size})
    return aus


def lies_bericht(slug_oder_pfad, relativ: str, basis=None,
                 max_zeichen: int = 200000) -> str:
    """Eine Datei aus dem Projektordner lesen - nur innerhalb des Ordners."""
    projekt = lade_projekt(slug_oder_pfad, basis)
    basis_ordner = Path(projekt["pfad"]).resolve()
    ziel = (basis_ordner / str(relativ or "")).resolve()
    if basis_ordner not in ziel.parents and ziel != basis_ordner:
        raise ValueError("Pfad liegt ausserhalb des Projekts")
    if not ziel.is_file():
        raise FileNotFoundError(str(relativ))
    return ziel.read_text(encoding="utf-8", errors="replace")[:max_zeichen]


__all__ = [
    "PROJEKTE_DIR", "NACHBAU_DIR", "SECRETS_DATEI", "PROJEKT_DATEI",
    "SCHRITTE", "SCHRITT_KEYS", "SCHRITT_STANDARD", "MODI", "MODUS_TEXTE",
    "HRZ_BASE", "HRZ_MODELLE", "slug", "neues_projekt", "lade_projekt",
    "speichere_projekt", "liste_projekte", "projekt_dateien",
    "entdeckte_laeufe", "konfiguriere", "speichere_upload",
    "importiere_uploads", "standard_einstellungen", "maskiere", "lade_secrets",
    "speichere_secrets", "aktiver_provider", "oeffentliche_einstellungen",
    "setze_einstellungen", "modell_fuer", "liste_modelle", "teste_verbindung",
    "wende_provider_an", "freier_port", "starte_lauf", "lauf_status",
    "projekt_berichte", "lies_bericht",
]
