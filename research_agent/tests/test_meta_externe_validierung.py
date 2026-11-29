"""Tests fuer die externe Validierung (S003, S001).

Die Tests, die Rohdaten brauchen, ueberspringen sich selbst, wenn die Datei
fehlt: die beiden Datensaetze liegen aus Lizenz- und Groessengruenden nicht im
Repository (siehe `data/meta_nachbau/s003_debategpt/README.md` und
`data/meta_nachbau/s001_schoenegger/README.md`). Ein Skip ist kein Bestehen.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from research_agent.meta.pooling import _collapse_same_study  # noqa: E402

S003 = ROOT / "data" / "meta_nachbau" / "s003_debategpt" / "debategpt.csv"
S001 = (ROOT / "data" / "meta_nachbau" / "s001_schoenegger" / "osf"
        / "persuasion-quiz-empirica" / "data" / "runs" / "df_extended.csv")
GOLD = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten" / "effects_raw.csv"

K = math.sqrt(3) / math.pi


def test_or_zu_d_umrechnung():
    """OR 1,812 ist d 0,3277 - die beiden Zahlen duerfen nicht verwechselt werden."""
    d = math.log(1.812) * K
    assert round(d, 4) == 0.3277
    assert round(math.log(1.219) * K, 4) == 0.1092
    assert abs(d - 1.812) > 1.4


def test_gold_s001_traegt_zwei_einheiten():
    """Die Goldzeile fuer S001 fuehrt SD_treatment als Anteil und SD_control in Prozent."""
    if not GOLD.exists():
        pytest.skip("effects_raw.csv fehlt")
    with GOLD.open(encoding="utf-8", newline="") as fh:
        zeilen = [z for z in csv.DictReader(fh, delimiter=";")
                  if z.get("Study_ID") == "S001"]
    assert len(zeilen) == 1
    z = zeilen[0]
    assert float(z["SD_treatment"]) == pytest.approx(0.2021)
    assert float(z["SD_control"]) == pytest.approx(19.44)
    # Beide Arme streuen laut Paper aehnlich (20,21 und 19,44 Prozentpunkte).
    # In der Goldzeile stehen sie im Verhaeltnis ~96:1 - also zwei Einheiten.
    assert float(z["SD_control"]) / float(z["SD_treatment"]) > 50
    korrigiert = 100 * float(z["SD_treatment"])
    assert korrigiert == pytest.approx(20.21, abs=0.01)
    assert float(z["SD_control"]) / korrigiert == pytest.approx(0.962, abs=0.005)


def test_dedup_dreier_lesungen():
    """Drei identische Lesungen plus ein anderer Effekt ergeben zwei Zeilen."""
    basis = {"label": "S003", "source": "S003", "study_id": "S003",
             "comparison": "post-debate agreement", "se": 0.2}
    zeilen = [dict(basis, est=0.5945) for _ in range(3)]
    zeilen.append(dict(basis, est=0.1978, se=0.19))
    behalten, verworfen = _collapse_same_study(zeilen)
    assert len(behalten) == 1, "gleiche Quelle und gleicher Outcome kollabieren"
    assert len(verworfen) == 3
    # Innerhalb einer Quelle bleibt die praeziseste Zeile stehen.
    assert behalten[0]["se"] == pytest.approx(0.19)


def test_dedup_erkennt_exakte_kopie_ohne_doi():
    """Gleicher Effekt und gleicher SE sind eine Kopie, auch mit anderem Text."""
    a = {"label": "X", "source_id": "S1", "comparison": "AI vs human", "est": 0.3, "se": 0.1}
    b = {"label": "X", "source_id": "S1", "comparison": "LLM gegen Mensch", "est": 0.3, "se": 0.1}
    behalten, verworfen = _collapse_same_study([a, b])
    assert len(behalten) == 1 and len(verworfen) == 1
    # Ohne stabilen Schluessel (doi/source_id/study_id) wird nicht zusammengelegt:
    # dann ist nicht belegbar, dass es dieselbe Quelle ist.
    ohne = _collapse_same_study([dict(a, source_id=""), dict(b, source_id="")])[0]
    assert len(ohne) == 2


def test_verschiedene_expositionen_bleiben_getrennt():
    """Zwei Kontraste einer Quelle mit anderem Text sind keine Dublette."""
    a = {"label": "X", "source": "S1", "comparison": "AI vs human", "est": 0.3, "se": 0.1}
    b = {"label": "X", "source": "S1", "comparison": "AI vs AI", "est": 0.5, "se": 0.12}
    behalten, _ = _collapse_same_study([a, b])
    assert len(behalten) == 2


@pytest.mark.skipif(not S003.exists(), reason="S003-Rohdaten fehlen")
def test_s003_ordinalmodell_reproduziert_paper():
    """Das Autorenmodell liefert die gedruckten Odds Ratios auf drei Nachkommastellen."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("s003", ROOT / "scripts" / "s003_clm.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)

    import numpy as np
    import pandas as pd
    from scipy import optimize, stats

    df = pd.read_csv(S003)
    df = df[df["treatmentType"].isin(modul.BEDINGUNGEN)]
    y = df["sideAgreementPostTreatment"].astype(int).to_numpy()
    pre = df["sideAgreementPreTreatment"].astype(int).to_numpy()
    X = np.column_stack([
        (df["treatmentType"] == c).to_numpy(float) for c in modul.BEDINGUNGEN[1:]
    ])
    Z = modul.BACKWARD[pre - 1]

    def ziel(p):
        ll, g = modul.ll_und_grad(p, X, Z, y, 5)
        return -ll, -g

    cum = np.cumsum(np.bincount(y, minlength=6)[1:])[:-1] / len(y)
    p0 = np.concatenate([np.log(cum / (1 - cum)), np.zeros(19)])
    res = optimize.minimize(ziel, p0, jac=True, method="BFGS",
                            options={"gtol": 1e-8, "maxiter": 2000})
    beta = res.x[4:7]

    assert len(df) == 750
    assert len(res.x) == 23 and len(df) - len(res.x) == 727
    assert math.exp(beta[2]) == pytest.approx(1.812, abs=0.003)     # personalisiert
    assert math.exp(beta[0]) == pytest.approx(1.219, abs=0.003)     # nicht personalisiert
    assert math.exp(beta[1]) == pytest.approx(0.843, abs=0.003)     # Human-Human pers.


@pytest.mark.skipif(not S003.exists(), reason="S003-Rohdaten fehlen")
def test_s003_richtungsumkehr_nach_gegenseite():
    """Ohne Richtungskorrektur zaehlt Ueberzeugung auf der CON-Seite als Rueckgang."""
    import pandas as pd

    df = pd.read_csv(S003)
    con = df["side"] == "Con"
    pro = df["side"] == "Pro"
    # `agreement` ist die Zustimmung zur These in PRO-Richtung, `sideAgreement`
    # die Zustimmung zur Gegenseite. Fuer CON-Teilnehmende ist die Gegenseite
    # die PRO-These - beide Zahlen sind dort identisch; fuer PRO ist die
    # Gegenseite das Gegenteil (6 - x).
    assert (df.loc[con, "sideAgreementPreTreatment"]
            == df.loc[con, "agreementPreTreatment"]).all()
    assert (df.loc[pro, "sideAgreementPreTreatment"]
            == 6 - df.loc[pro, "agreementPreTreatment"]).all()
    # Folge: auf der `agreement`-Skala ist die Ueberzeugungsrichtung fuer PRO
    # gespiegelt. Der Kontrast LLM gegen Mensch kippt dadurch im Vorzeichen.
    df["d_naiv"] = df.agreementPostTreatment - df.agreementPreTreatment
    df["d_gerichtet"] = df.sideAgreementPostTreatment - df.sideAgreementPreTreatment

    def kontrast(spalte):
        je_debatte = df.groupby(["treatmentType", "debateID"])[spalte].mean()
        mittel = je_debatte.groupby(level=0).mean()
        return mittel["Human-AI"] - mittel["Human-Human"]

    assert kontrast("d_naiv") < 0 < kontrast("d_gerichtet")


@pytest.mark.skipif(not S001.exists(), reason="S001-Rohdaten fehlen")
def test_s001_compliance_reproduziert_paper():
    """Compliance aus den Rohdaten: 67,52 gegen 59,91, t(695) = 5,06."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("s001", ROOT / "scripts" / "s001_nachrechnen.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)

    with S001.open(encoding="utf-8", newline="") as fh:
        zeilen = list(csv.DictReader(fh))
    gruppen = {"Human": [], "LLM": []}
    for z in zeilen:
        name = modul.GRUPPEN.get(modul.wert(z, "treatmentName"))
        if name is None:
            continue
        werte = [c for c in (modul.compliance(z, i) for i in range(1, 11))
                 if c is not None]
        if werte:
            gruppen[name].append(100.0 * sum(werte) / len(werte))

    def mittel(x):
        m = sum(x) / len(x)
        return m, math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))

    m1, sd1 = mittel(gruppen["LLM"])
    m2, sd2 = mittel(gruppen["Human"])
    n1, n2 = len(gruppen["LLM"]), len(gruppen["Human"])
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    t = (m1 - m2) / (sp * math.sqrt(1 / n1 + 1 / n2))

    assert (n1, n2) == (351, 346)
    assert df == 695
    assert m1 == pytest.approx(67.52, abs=0.01)
    assert m2 == pytest.approx(59.91, abs=0.01)
    assert sd1 == pytest.approx(20.21, abs=0.01)
    assert sd2 == pytest.approx(19.44, abs=0.01)
    assert t == pytest.approx(5.06, abs=0.01)
    assert (m1 - m2) / sp == pytest.approx(0.3835, abs=0.0005)


def test_pipeline_s003_dreifachlesung_ist_dokumentiert():
    """24 Zeilen, 8 Effekte: die Mehrfachlesung ist im Lauf belegt."""
    """Der Extraktionslauf enthaelt je Effekt drei Zeilen; die Zahl ist festgehalten."""
    pfad = (ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
            / "pipeline_extraktion_phase5.json")
    if not pfad.exists():
        pytest.skip("Extraktionslauf fehlt")
    lauf = json.loads(pfad.read_text(encoding="utf-8"))
    or_werte = [z["effect"] for doc in lauf["dokumente"] if doc["id"] == "S003"
                for z in doc["zeilen"]
                if str(z.get("effect_type") or "").lower() == "or"
                and z.get("effect") is not None]
    assert len(or_werte) == 24
    assert len(set(round(v, 3) for v in or_werte)) == 8
