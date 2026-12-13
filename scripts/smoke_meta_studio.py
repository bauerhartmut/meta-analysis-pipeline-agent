"""Offline-Smoke-Test des Studio-Laufs (kein Modell, kein Netz, kein R).

Zwei Phasen:

1. `autonom` mit zwei hochgeladenen Studien - erwartet k = 2.
2. `hybrid` - wartet auf `awaiting_human_review`, gibt die Zeilen ueber die
   Review-API frei und prueft, dass das Pooling danach zweimal zwei Zeilen
   enthaelt.
"""

import json
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.meta import projects

S1 = """Ondansetron versus placebo for postoperative nausea: a randomised trial

Abstract. Adults undergoing surgery received ondansetron or placebo.

Results

Table 2. Incidence of nausea
| Outcome | Ondansetron (n=25) | Placebo (n=25) | P |
| Nausea | 2 | 14 | 0.01 |
"""

S2 = """Ondansetron versus placebo for nausea after surgery

Abstract. Adults undergoing surgery received ondansetron or placebo.

Results

Table 4. Incidence of nausea
| Outcome | Ondansetron (n=30) | Placebo (n=30) | P |
| Nausea | 5 | 9 | 0.02 |
"""

PICO = {"population": "Erwachsene", "intervention": "ondansetron",
        "comparison": "placebo", "outcome": "nausea"}
SCHRITTE = {"autonome_suche": False, "doppellektuere_extraktion": False,
            "komparator_gate": False, "r_metafor_abgleich": False,
            "titel_abstract_screening": True}


def _warte(projekt, basis, ziel, sekunden=120):
    for _ in range(int(sekunden * 2)):
        time.sleep(0.5)
        jetzt = projects.lauf_status(projekt, basis)
        if jetzt["zustand"] == ziel:
            return jetzt
        if jetzt["zustand"] in ("fehler", "abgebrochen"):
            return jetzt
    return projects.lauf_status(projekt, basis)


def _post(url, daten, form=False):
    if form:
        rumpf = urllib.parse.urlencode(daten).encode("utf-8")
        kopf = {"Content-Type": "application/x-www-form-urlencoded"}
    else:
        rumpf = json.dumps(daten).encode("utf-8")
        kopf = {"Content-Type": "application/json"}
    anfrage = urllib.request.Request(url, data=rumpf, headers=kopf,
                                     method="POST")
    try:
        with urllib.request.urlopen(anfrage, timeout=120) as antwort:
            return antwort.status, antwort.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def phase(basis, modus, freigeben=False):
    projekt = projects.neues_projekt("Rauchtest %s" % modus, basis=basis)
    projects.speichere_upload(projekt, "studie1.md", S1.encode("utf-8"), basis)
    projects.speichere_upload(projekt, "studie2.md", S2.encode("utf-8"), basis)
    projects.konfiguriere(
        projekt, basis=basis,
        these="Ondansetron gegen Placebo bei Uebelkeit nach Operation",
        pico=PICO, modus=modus, max_studien=8, schritte=SCHRITTE)
    status = projects.starte_lauf(projekt, basis)
    print("[%s] gestartet: %s" % (modus, status["lauf_id"]))
    if not freigeben:
        jetzt = _warte(projekt, basis, "fertig")
    else:
        jetzt = _warte(projekt, basis, "wartet")
        print("[%s] zustand %s, review %s"
              % (modus, jetzt["zustand"], jetzt.get("review_url")))
        zustand = json.loads((Path(jetzt["lauf_verzeichnis"]) / "berichte"
                              / "review.json").read_text(encoding="utf-8"))
        for zeile in zustand.get("zeilen") or []:
            code, antwort = _post(jetzt["review_url"] + "api/entscheidung",
                                  {"row_id": zeile["row_id"],
                                   "entscheidung": "human_approved"})
            print("[%s] %s freigeben -> %s %s"
                  % (modus, zeile["row_id"], code, antwort[:120]))
        code, antwort = _post(jetzt["review_url"] + "freigeben", {}, form=True)
        print("[%s] Freigabe -> HTTP %s" % (modus, code))
        jetzt = _warte(projekt, basis, "fertig")
    ergebnis = jetzt.get("ergebnis") or {}
    print("[%s] zustand=%s gelesen=%s gepoolt=%s g=%s"
          % (modus, jetzt["zustand"], jetzt.get("studien"),
             ergebnis.get("gepoolt"), ergebnis.get("g")))
    print("[%s] logs:\n%s" % (modus, "\n".join(jetzt["logs"][-8:])))
    return jetzt["zustand"] == "fertig" and int(ergebnis.get("gepoolt") or 0) == 2


def main() -> int:
    basis = Path(tempfile.mkdtemp(prefix="studio_smoke_")) / "projekte"
    basis.mkdir(parents=True)
    autonom = phase(basis, "autonom")
    hybrid = phase(basis, "hybrid", freigeben=True)
    print("AUTONOM_OK=%s HYBRID_OK=%s" % (autonom, hybrid))
    return 0 if (autonom and hybrid) else 1


if __name__ == "__main__":
    raise SystemExit(main())
